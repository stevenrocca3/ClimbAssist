"""Deterministic planning of hand placements on a normalized still image.

This is a discrete reach model, not a prediction of a climber's biomechanics.
"""

from collections import deque
from dataclasses import dataclass
from math import hypot
from time import perf_counter
from typing import Literal

Limb = Literal["left_hand", "right_hand"]
State = tuple[str, str]
SearchNode = tuple[State, bool]  # Whether the first alternative move has been made.
SEARCH_SECONDS = 2.0
MAX_MOVES = 200
DEFAULT_MAX_REACH = 0.45
MODEL = "two-hand image-space reach model"


@dataclass(frozen=True)
class Hold:
    id: str
    x: float  # Center, in fractions of the image width.
    y: float  # Center, in fractions of the image height.


@dataclass(frozen=True)
class Problem:
    holds: tuple[Hold, ...]
    start_ids: tuple[str, ...]
    finish_id: str
    max_reach: float = DEFAULT_MAX_REACH


@dataclass(frozen=True)
class Move:
    limb: Limb
    from_hold_id: str
    to_hold_id: str
    description: str
    positioning_tip: str


@dataclass
class Result:
    status: Literal["solved", "no_solution", "no_alternative", "limit_reached"]
    message: str
    initial_hands: dict[str, str]
    moves: list[Move]
    elapsed_ms: float
    explored_states: int
    model: str = MODEL


def initial_state(problem: Problem) -> State:
    by_id = {hold.id: hold for hold in problem.holds}
    starts = sorted(problem.start_ids, key=lambda id: (by_id[id].x, id))
    return starts[0], starts[-1]


def neighbors(problem: Problem) -> dict[str, set[str]]:
    return {
        hold.id: {
            other.id
            for other in problem.holds
            if hypot(hold.x - other.x, hold.y - other.y) <= problem.max_reach + 1e-9
        }
        for hold in problem.holds
    }


def intermediate_holds(
    problem: Problem, nearby: dict[str, set[str]],
) -> dict[tuple[str, str], list[str]]:
    """Find selected holds in the middle of each reachable move's corridor."""
    blockers: dict[tuple[str, str], list[str]] = {}
    for source in problem.holds:
        for target in problem.holds:
            if target.id not in nearby[source.id]:
                continue
            dx, dy = target.x - source.x, target.y - source.y
            length = hypot(dx, dy)
            if length < 1e-9:
                continue
            width = min(0.12, length / 4)
            between = []
            for candidate in problem.holds:
                px, py = candidate.x - source.x, candidate.y - source.y
                progress = (px * dx + py * dy) / (length * length)
                if 0.1 <= progress <= 0.9 and abs(px * dy - py * dx) <= width * length:
                    between.append(candidate.id)
                    # A move can account for at most one blocker via its supporting hand.
                    if len(between) == 2:
                        break
            if between:
                blockers[source.id, target.id] = between
    return blockers


def advance(state: State, limb: Limb, target: str) -> State:
    return (target, state[1]) if limb == "left_hand" else (state[0], target)


def legal_move(
    state: State, limb: Limb, target: str,
    nearby: dict[str, set[str]], blockers: dict[tuple[str, str], list[str]],
    x: dict[str, float],
) -> bool:
    moving, supporting = state if limb == "left_hand" else state[::-1]
    if target == moving or target not in nearby[moving] or target not in nearby[supporting]:
        return False
    if any(hold != supporting for hold in blockers.get((moving, target), ())):
        return False
    left, right = advance(state, limb, target)
    return x[left] <= x[right] + 1e-9


def describe_move(state: State, limb: Limb, target: str) -> Move:
    moving, supporting = state if limb == "left_hand" else state[::-1]
    name = "Left hand" if limb == "left_hand" else "Right hand"
    other = "right" if limb == "left_hand" else "left"
    return Move(
        limb=limb,
        from_hold_id=moving,
        to_hold_id=target,
        description=f"{name} to {target}.",
        positioning_tip=f"Keep your body centered below the supporting {other} hand on {supporting}.",
    )


def replay(problem: Problem, moves: list[tuple[Limb, str]], *, complete: bool = True) -> State:
    """Validate a proposed sequence before using it as an alternative's prefix."""
    nearby = neighbors(problem)
    blockers = intermediate_holds(problem, nearby)
    x = {hold.id: hold.x for hold in problem.holds}
    state = initial_state(problem)
    if state[1] not in nearby[state[0]]:
        raise ValueError("The start holds exceed the image-space reach limit.")
    for limb, target in moves:
        if problem.finish_id in state:
            raise ValueError("The sequence must stop when a hand reaches the finish.")
        if not legal_move(state, limb, target, nearby, blockers, x):
            raise ValueError("The sequence contains an invalid hand placement.")
        state = advance(state, limb, target)
    if complete and problem.finish_id not in state:
        raise ValueError("The sequence does not reach the finish hold.")
    return state


def solve(
    problem: Problem,
    *,
    prefix: list[tuple[Limb, str]] | None = None,
    excluded_first: tuple[Limb, str] | None = None,
    time_limit: float = SEARCH_SECONDS,
) -> Result:
    """Breadth-first search over (planned left hold, planned right hold).

    Each move changes one hand. Both the moving-hand travel and the resulting
    gap between hands must fit max_reach. Matching hands on a hold is allowed;
    crossing the left hand past the right hand horizontally is not modeled.
    Alternatives forbid the original next placement only at the branch point.
    """
    started = perf_counter()
    initial = initial_state(problem)
    nearby = neighbors(problem)
    blockers = intermediate_holds(problem, nearby)
    x = {hold.id: hold.x for hold in problem.holds}
    ordered = sorted(problem.holds, key=lambda hold: (hold.y, hold.x, hold.id))
    prefix = prefix or []
    explored = 0

    def result(status, message, moves=None):
        return Result(
            status=status,
            message=message,
            initial_hands={"left_hand": initial[0], "right_hand": initial[1]},
            moves=moves or [],
            elapsed_ms=round((perf_counter() - started) * 1000, 3),
            explored_states=explored,
        )

    if initial[1] not in nearby[initial[0]]:
        return result("no_solution", "The start holds exceed the image-space reach limit.")
    start = replay(problem, prefix, complete=False) if prefix else initial
    start_node = (start, excluded_first is None)
    queue = deque([start_node])
    parents: dict[SearchNode, tuple[SearchNode, Limb] | None] = {start_node: None}

    while queue:
        if perf_counter() - started >= time_limit:
            return result("limit_reached", "The search time limit was reached. Try fewer selected holds.")
        node = queue.popleft()
        state, branched = node
        explored += 1
        if problem.finish_id in state:
            path = []
            current = node
            while parents[current] is not None:
                previous, limb = parents[current]
                path.append((limb, current[0][0] if limb == "left_hand" else current[0][1]))
                current = previous
            placements = prefix + list(reversed(path))
            if len(placements) > MAX_MOVES:
                return result("limit_reached", "The sequence exceeds the 200-move limit. Try fewer selected holds.")
            moves = []
            current = initial
            for limb, target in placements:
                moves.append(describe_move(current, limb, target))
                current = advance(current, limb, target)
            return result("solved", "A complete sequence was found within the image-space reach model.", moves)
        for limb in ("left_hand", "right_hand"):
            for hold in ordered:
                if not branched and (limb, hold.id) == excluded_first:
                    continue
                if not legal_move(state, limb, hold.id, nearby, blockers, x):
                    continue
                following = (advance(state, limb, hold.id), True)
                if following not in parents:
                    parents[following] = node, limb
                    queue.append(following)

    if excluded_first is not None:
        return result("no_alternative", "No complete alternative was found. The original sequence is unchanged.")
    return result("no_solution", "No complete sequence connects these markers within the image-space reach limit.")

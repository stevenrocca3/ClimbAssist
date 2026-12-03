"""Validation and HTTP integration for the route solution subsystem."""

from pathlib import Path
import sys
from typing import Annotated, Literal

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

solver_root = str(Path(__file__).resolve().parents[2] / "route-solution-engine")
if solver_root not in sys.path:
    sys.path.insert(0, solver_root)

from solver import DEFAULT_MAX_REACH, Hold, Problem, Result, replay, solve

router = APIRouter(prefix="/api/routes", tags=["routes"])
HoldId = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
Fraction = Annotated[float, Field(ge=0, le=1)]


class InputModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)


class SelectedHold(InputModel):
    id: HoldId
    color: Annotated[str, Field(min_length=1, max_length=40)]
    x: Fraction
    y: Fraction
    width: Annotated[float, Field(gt=0, le=1)]
    height: Annotated[float, Field(gt=0, le=1)]

    @model_validator(mode="after")
    def inside_image(self):
        if self.x + self.width > 1 or self.y + self.height > 1:
            raise ValueError("Hold boxes must stay inside the image.")
        return self


class RouteRequest(InputModel):
    holds: Annotated[list[SelectedHold], Field(min_length=2, max_length=80)]
    start_ids: Annotated[list[HoldId], Field(min_length=1, max_length=2)]
    finish_id: HoldId
    max_reach: Annotated[float, Field(ge=0.05, le=1.5)] = DEFAULT_MAX_REACH

    @model_validator(mode="after")
    def valid_markers(self):
        ids = {hold.id for hold in self.holds}
        if len(ids) != len(self.holds):
            raise ValueError("Selected hold IDs must be unique.")
        if len(set(self.start_ids)) != len(self.start_ids):
            raise ValueError("Start holds must be distinct.")
        if not set(self.start_ids).issubset(ids) or self.finish_id not in ids:
            raise ValueError("Every start and finish marker must belong to the selected route.")
        if self.finish_id in self.start_ids:
            raise ValueError("The finish hold must differ from the start holds.")
        return self

    def problem(self) -> Problem:
        return Problem(
            holds=tuple(Hold(hold.id, hold.x + hold.width / 2, hold.y + hold.height / 2) for hold in self.holds),
            start_ids=tuple(self.start_ids),
            finish_id=self.finish_id,
            max_reach=self.max_reach,
        )


class Placement(InputModel):
    limb: Literal["left_hand", "right_hand"]
    to_hold_id: HoldId


class AlternativeRequest(RouteRequest):
    moves: Annotated[list[Placement], Field(min_length=1, max_length=200)]
    step_index: Annotated[int, Field(ge=0)]

    @model_validator(mode="after")
    def valid_sequence(self):
        if self.step_index >= len(self.moves):
            raise ValueError("The requested step is outside the sequence.")
        replay(self.problem(), [(move.limb, move.to_hold_id) for move in self.moves])
        return self


@router.post("/solve")
def solve_route(request: RouteRequest) -> Result:
    return solve(request.problem())


@router.post("/alternative")
def alternative_route(request: AlternativeRequest) -> Result:
    moves = [(move.limb, move.to_hold_id) for move in request.moves]
    return solve(
        request.problem(),
        prefix=moves[:request.step_index],
        excluded_first=moves[request.step_index],
    )

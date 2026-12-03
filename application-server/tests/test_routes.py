import copy
import io
import json
from math import hypot
from pathlib import Path
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from PIL import Image

from app.main import app
from app.routes import RouteRequest
from solver import advance, initial_state, replay, solve

FIXTURES = Path(__file__).resolve().parents[2] / "route-solution-engine" / "fixtures"


def fixture(name):
    return json.loads((FIXTURES / f"{name}.json").read_text())


def placements(body):
    return [{"limb": move["limb"], "to_hold_id": move["to_hold_id"]} for move in body["moves"]]


class RouteTest(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.addCleanup(self.client.close)

    def assert_complete(self, payload, body):
        self.assertEqual(body["status"], "solved")
        problem = RouteRequest.model_validate(payload).problem()
        moves = [(move["limb"], move["to_hold_id"]) for move in body["moves"]]
        self.assertIn(problem.finish_id, replay(problem, moves))
        state = initial_state(problem)
        centers = {hold.id: hold for hold in problem.holds}
        for move in body["moves"]:
            before = state[0] if move["limb"] == "left_hand" else state[1]
            self.assertEqual(move["from_hold_id"], before)
            self.assertTrue(move["description"])
            self.assertTrue(move["positioning_tip"])
            target = centers[move["to_hold_id"]]
            for id in state:
                hold = centers[id]
                self.assertLessEqual(hypot(hold.x - target.x, hold.y - target.y), problem.max_reach + 1e-9)
            state = advance(state, move["limb"], move["to_hold_id"])
            self.assertLessEqual(centers[state[0]].x, centers[state[1]].x + 1e-9)

    def test_reachable_single_start_is_complete_and_deterministic(self):
        payload = fixture("reachable")
        first = self.client.post("/api/routes/solve", json=payload).json()
        self.assert_complete(payload, first)
        self.assertEqual(len(first["moves"]), 5)
        for _ in range(3):
            self.assertEqual(self.client.post("/api/routes/solve", json=payload).json()["moves"], first["moves"])
        self.assertEqual(first["initial_hands"], {"left_hand": "start", "right_hand": "start"})

    def test_two_start_assignment_uses_horizontal_order(self):
        payload = fixture("two-start")
        body = self.client.post("/api/routes/solve", json=payload).json()
        self.assert_complete(payload, body)
        self.assertEqual(body["initial_hands"], {"left_hand": "start-left", "right_hand": "start-right"})

    def test_longer_default_reach_still_uses_selected_intermediate_holds(self):
        def box(id, x, y):
            return {"id": id, "x": x, "y": y, "width": 0.02, "height": 0.02, "color": "yellow"}

        payload = {
            "holds": [box("start", 0.4, 0.8), box("middle", 0.4, 0.59),
                      box("finish", 0.4, 0.38), box("side", 0.7, 0.59)],
            "start_ids": ["start"],
            "finish_id": "finish",
        }
        response = self.client.post("/api/routes/solve", json=payload)
        self.assertEqual(response.status_code, 200)
        self.assert_complete(payload, response.json())
        self.assertEqual([move["to_hold_id"] for move in response.json()["moves"]], ["middle", "finish"])

        payload["holds"] = [hold for hold in payload["holds"] if hold["id"] != "middle"]
        response = self.client.post("/api/routes/solve", json=payload)
        self.assertEqual(response.status_code, 200)
        self.assert_complete(payload, response.json())
        self.assertEqual([move["to_hold_id"] for move in response.json()["moves"]], ["finish"])

    def test_unreachable_returns_no_partial_sequence(self):
        body = self.client.post("/api/routes/solve", json=fixture("unreachable")).json()
        self.assertEqual(body["status"], "no_solution")
        self.assertEqual(body["moves"], [])

    def test_disconnected_two_start_configuration_has_no_solution(self):
        payload = fixture("unreachable")
        payload["start_ids"] = ["start", "middle"]
        payload["max_reach"] = 0.1
        self.assertEqual(self.client.post("/api/routes/solve", json=payload).json()["status"], "no_solution")

    def test_timeout_is_distinct_from_exhaustive_no_solution(self):
        problem = RouteRequest.model_validate(fixture("reachable")).problem()
        result = solve(problem, time_limit=0)
        self.assertEqual(result.status, "limit_reached")
        self.assertEqual(result.moves, [])

    def test_invalid_inputs_return_422(self):
        base = fixture("reachable")
        invalid = [
            {"start_ids": []}, {"start_ids": ["missing"]},
            {"start_ids": ["start", "start"]},
            {"start_ids": ["start", "middle-1", "middle-2"]},
            {"finish_id": "missing"}, {"finish_id": "start"},
            {"max_reach": 0}, {"max_reach": "0.25"}, {"max_reach": True},
            {"holds": []}, {"holds": base["holds"] * 2},
            {"holds": [{**base["holds"][0], "x": 0.99}, *base["holds"][1:]]},
            {"holds": [{**base["holds"][0], "width": 0}, *base["holds"][1:]]},
            {"unexpected": True},
        ]
        for change in invalid:
            with self.subTest(change=change):
                response = self.client.post("/api/routes/solve", json={**base, **change})
                self.assertEqual(response.status_code, 422, response.text)

    def test_alternative_changes_requested_move_and_reaches_finish(self):
        payload = fixture("alternative")
        original = self.client.post("/api/routes/solve", json=payload).json()
        self.assert_complete(payload, original)
        for index in range(len(original["moves"])):
            with self.subTest(index=index):
                response = self.client.post("/api/routes/alternative", json={
                    **payload, "moves": placements(original), "step_index": index,
                })
                self.assertEqual(response.status_code, 200, response.text)
                alternative = response.json()
                if alternative["status"] == "no_alternative":
                    self.assertEqual(alternative["moves"], [])
                    continue
                self.assert_complete(payload, alternative)
                self.assertEqual(alternative["moves"][:index], original["moves"][:index])
                self.assertNotEqual(placements(alternative)[index], placements(original)[index])

    def test_first_move_has_a_complete_alternative(self):
        payload = fixture("alternative")
        original = self.client.post("/api/routes/solve", json=payload).json()
        response = self.client.post("/api/routes/alternative", json={
            **payload, "moves": placements(original), "step_index": 0,
        })
        self.assert_complete(payload, response.json())
        self.assertNotEqual(placements(response.json())[0], placements(original)[0])

    def test_no_alternative_is_explicit(self):
        payload = fixture("no-alternative")
        original = self.client.post("/api/routes/solve", json=payload).json()
        self.assert_complete(payload, original)
        body = self.client.post("/api/routes/alternative", json={
            **payload, "moves": placements(original), "step_index": 0,
        }).json()
        self.assertEqual(body["status"], "no_alternative")
        self.assertEqual(body["moves"], [])

    def test_alternative_can_return_to_branch_configuration_after_a_different_move(self):
        payload = fixture("reachable")
        original = self.client.post("/api/routes/solve", json=payload).json()
        # At step 2 the planned hands are on start and middle-1. An alternative
        # backs up before returning here and continuing through middle-1.
        alternative = self.client.post("/api/routes/alternative", json={
            **payload, "moves": placements(original), "step_index": 1,
        }).json()
        self.assert_complete(payload, alternative)
        self.assertEqual(alternative["moves"][:1], original["moves"][:1])
        self.assertNotEqual(placements(alternative)[1], placements(original)[1])

    def test_alternative_rejects_tampered_or_incomplete_sequences(self):
        payload = fixture("reachable")
        original = self.client.post("/api/routes/solve", json=payload).json()
        request = {**payload, "moves": placements(original), "step_index": 0}
        invalid = [
            {"step_index": -1}, {"step_index": len(original["moves"])},
            {"moves": request["moves"][:-1]},
            {"moves": [{"limb": "left_hand", "to_hold_id": "missing"}]},
            {"moves": [{"limb": "left_foot", "to_hold_id": "middle-1"}]},
            {"moves": [{"limb": "right_hand", "to_hold_id": "finish"}]},
            {"moves": request["moves"] + request["moves"]},
        ]
        for change in invalid:
            with self.subTest(change=change):
                response = self.client.post("/api/routes/alternative", json={**request, **change})
                self.assertEqual(response.status_code, 422, response.text)

    def test_off_route_hold_cannot_bridge_a_gap(self):
        payload = fixture("reachable")
        payload["holds"] = [hold for hold in payload["holds"] if hold["id"] != "middle-2"]
        self.assertEqual(self.client.post("/api/routes/solve", json=payload).json()["status"], "no_solution")

    def test_reordering_input_holds_does_not_change_the_solution(self):
        payload = fixture("reachable")
        first = self.client.post("/api/routes/solve", json=payload).json()["moves"]
        reordered = copy.deepcopy(payload)
        reordered["holds"].reverse()
        self.assertEqual(self.client.post("/api/routes/solve", json=reordered).json()["moves"], first)

    def test_roboflow_adapter_output_can_be_used_as_route_input(self):
        # Control model predictions, while exercising the actual adapter's box
        # conversion/color estimation and the detection -> route API contract.
        image = Path(__file__).resolve().parents[2] / "image-analysis/fixtures/presentation-wall.png"
        with Image.open(image) as photo:
            width, height = photo.size
        payload = fixture("reachable")
        predictions = [{
            "class_id": 0, "confidence": 0.99,
            "x": (hold["x"] + hold["width"] / 2) * width,
            "y": (hold["y"] + hold["height"] / 2) * height,
            "width": hold["width"] * width, "height": hold["height"] * height,
        } for hold in payload["holds"]]
        with patch("roboflow_hold_detector.build_opener") as opener:
            opener.return_value.open.return_value = io.BytesIO(json.dumps({"predictions": predictions}).encode())
            detection = self.client.post("/api/holds/detect", files={
                "file": ("wall.png", image.read_bytes(), "image/png"),
            })
        self.assertEqual(detection.status_code, 200, detection.text)
        holds = detection.json()["holds"]
        self.assertEqual(len(holds), 4)
        route = {"holds": holds, "start_ids": [holds[-1]["id"]],
                 "finish_id": holds[0]["id"], "max_reach": 0.25}
        response = self.client.post("/api/routes/solve", json=route)
        self.assertEqual(response.status_code, 200, response.text)
        self.assert_complete(route, response.json())

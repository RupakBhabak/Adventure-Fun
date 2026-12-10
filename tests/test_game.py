import json
import os
import random
import tempfile
import unittest

from engine import add_item, apply_choice, available_choices, new_game_state, stat_check, play
from scenes import SCENES, validate_scenes
from storage import load_game, save_game, validate_state
from utils import clamp, clear_screen, get_choice, get_yes_no, summarize_run
from unittest.mock import patch


class GameTests(unittest.TestCase):
    def test_clear_screen_uses_platform_command(self):
        with patch("builtins.input", return_value=""), patch("utils.os.system") as system:
            clear_screen(first_run=False)
        command = "cls" if os.name == "nt" else "clear"
        system.assert_called_once_with(command)

    def test_validate_scenes_passes(self):
        validate_scenes(SCENES)

    def test_add_item_refuses_duplicate_and_fourth_item(self):
        state = new_game_state()
        self.assertTrue(add_item(state, "torch"))
        self.assertFalse(add_item(state, "torch"))
        self.assertTrue(add_item(state, "key"))
        self.assertTrue(add_item(state, "rations"))
        self.assertFalse(add_item(state, "extra"))

    def test_clamp(self):
        self.assertEqual(clamp(-5, 0, 100), 0)
        self.assertEqual(clamp(5000, 0, 100), 100)
        self.assertEqual(clamp(50, 0, 100), 50)

    def test_save_then_load_is_identical(self):
        state = new_game_state()
        state["scene"] = "tunnel"
        state["hp"] = 90
        state["inventory"] = ["torch"]
        state["moves"] = 1
        state["rolls"] = [(5, True)]

        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "savegame.json")
            self.assertTrue(save_game(state, path))
            loaded = load_game(path)

        self.assertEqual(loaded["scene"], state["scene"])
        self.assertEqual(loaded["hp"], state["hp"])
        self.assertEqual(loaded["inventory"], state["inventory"])
        self.assertEqual(loaded["moves"], state["moves"])
        self.assertEqual(loaded["rolls"], state["rolls"])

    def test_validate_state_rejects_missing_field(self):
        with self.assertRaises(ValueError):
            validate_state({"scene": "start"})

    def test_validate_state_rejects_unknown_scene(self):
        data = {
            "version": 1,
            "scene": "missing",
            "hp": 100,
            "strength": 3,
            "inventory": [],
            "moves": 0,
            "rolls": [],
        }
        with self.assertRaises(ValueError):
            validate_state(data)

    def test_validate_state_rejects_unhashable_inventory_value(self):
        data = {
            "version": 1,
            "scene": "start",
            "hp": 100,
            "strength": 3,
            "inventory": [[]],
            "moves": 0,
            "rolls": [],
        }
        cleaned = validate_state(data)
        self.assertEqual(cleaned["inventory"], [])

    def test_validate_state_rejects_invalid_roll_result(self):
        data = {
            "version": 1,
            "scene": "start",
            "hp": 100,
            "strength": 3,
            "inventory": [],
            "moves": 0,
            "rolls": [(7, True)],
        }
        with self.assertRaises(ValueError):
            validate_state(data)

    def test_validate_state_clamps_hp_and_cleans_inventory(self):
        data = {
            "version": 1,
            "scene": "start",
            "hp": 5000,
            "strength": 3,
            "inventory": ["torch", "torch", "unknown", "key", "rations", "rations"],
            "moves": 0,
            "rolls": [],
        }
        cleaned = validate_state(data)
        self.assertEqual(cleaned["hp"], 100)
        self.assertEqual(cleaned["inventory"], ["torch", "key", "rations"])

    def test_stat_check_is_repeatable_with_seed(self):
        state = new_game_state()
        random.seed(42)
        first = stat_check(state, 8)
        first_roll = list(state["rolls"])

        state = new_game_state()
        random.seed(42)
        second = stat_check(state, 8)

        self.assertEqual(first, second)
        self.assertEqual(first_roll, state["rolls"])

    def test_available_choices_hides_locked_choice(self):
        state = new_game_state()
        choices = available_choices(state, SCENES["treasure_room"])
        self.assertEqual([choice["label"] for choice in choices],
                         ["Take the idol"])

    def test_corrupt_json_load_is_reported(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "savegame.json")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write("{bad json")
            with self.assertRaises(ValueError):
                load_game(path)

    def test_loaded_save_with_zero_hp_routes_to_death(self):
        data = {
            "version": 1,
            "scene": "tunnel",
            "hp": 0,
            "strength": 3,
            "inventory": [],
            "moves": 3,
            "rolls": [],
        }
        cleaned = validate_state(data)
        self.assertEqual(cleaned["scene"], "end_death")

    def test_scene_validator_rejects_destinationless_choice(self):
        scenes = {
            "start": {"text": "Start", "choices": [{"label": "Wait"}]},
            "end": {"text": "End", "ending": True},
            "end_death": {"text": "Death", "ending": True},
        }
        with self.assertRaises(ValueError):
            validate_scenes(scenes)

    def test_scene_validator_rejects_choice_with_both_destinations(self):
        scenes = {
            "start": {
                "text": "Start",
                "choices": [{
                    "label": "Ambiguous",
                    "next": "end",
                    "check": {
                        "difficulty": 8,
                        "on_success": "end",
                        "on_fail": "end",
                    },
                }],
            },
            "end": {"text": "End", "ending": True},
            "end_death": {"text": "Death", "ending": True},
        }
        with self.assertRaises(ValueError):
            validate_scenes(scenes)

    def test_scene_validator_requires_death_ending(self):
        scenes = {
            "start": {"text": "Start", "choices": [{"label": "Leave", "next": "end"}]},
            "end": {"text": "End", "ending": True},
        }
        with self.assertRaises(ValueError):
            validate_scenes(scenes)

    def test_strength_is_clamped_after_choice(self):
        state = new_game_state()
        state["strength"] = 9
        apply_choice(state, {"next": "start", "strength": 5})
        self.assertEqual(state["strength"], 10)

    def test_collected_items_are_reported_in_summary(self):
        state = new_game_state()
        state["inventory"] = []
        state["collected_items"] = ["torch", "key"]
        summary = summarize_run(state)
        self.assertIn("Items: torch, key", summary)

    def test_get_choice_reprompts_for_invalid_input(self):
        with patch("builtins.input", side_effect=["bad", "2"]):
            choice = get_choice(">", ["1", "2", "3", "s", "i", "q"])
        self.assertEqual(choice, "2")

    def test_get_yes_no_reprompts_for_invalid_input(self):
        with patch("builtins.input", side_effect=["maybe", "yes"]):
            answer = get_yes_no("Continue?")
        self.assertTrue(answer)

    def test_save_mutation_does_not_change_live_state(self):
        state = new_game_state()
        state["inventory"] = ["torch"]
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "savegame.json")
            def mutate_payload(payload, *args, **kwargs):
                payload["inventory"].append("key")
            with patch("storage.json.dump", side_effect=mutate_payload):
                self.assertTrue(save_game(state, path))
        self.assertEqual(state["inventory"], ["torch"])

    def test_play_can_use_rations_and_return_to_menu(self):
        state = new_game_state()
        state["scene"] = "rest_ledge"
        state["hp"] = 50
        state["inventory"] = ["rations"]
        with patch("builtins.input", side_effect=["i", "yes", "q", "no"]):
            play(state)
        self.assertEqual(state["hp"], 70)
        self.assertNotIn("rations", state["inventory"])


if __name__ == "__main__":
    unittest.main()

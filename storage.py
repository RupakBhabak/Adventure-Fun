"""JSON save/load operations and save-data validation."""

import json
import os
from copy import deepcopy

from scenes import SCENES
from utils import MAX_ITEMS, MAX_HP, MAX_STRENGTH, VALID_ITEMS, clamp


def validate_state(data: dict) -> dict:
    """Validate, normalize, and return a loaded game-state dictionary."""
    if not isinstance(data, dict):
        raise ValueError("Save data must be a JSON object")

    required = ("version", "scene", "hp", "strength", "inventory", "moves", "rolls")
    missing = [key for key in required if key not in data]
    if missing:
        raise ValueError("Missing field(s): " + ", ".join(missing))

    if not isinstance(data["version"], int) or isinstance(data["version"], bool):
        raise ValueError("Save version must be an integer")
    if data["version"] != 1:
        raise ValueError("Unsupported save version")
    if not isinstance(data["scene"], str) or data["scene"] not in SCENES:
        raise ValueError("Unknown scene ID")
    if not isinstance(data["hp"], int) or isinstance(data["hp"], bool):
        raise ValueError("HP must be an integer")
    if not isinstance(data["strength"], int) or isinstance(data["strength"], bool):
        raise ValueError("Strength must be an integer")
    if not isinstance(data["inventory"], list):
        raise ValueError("Inventory must be a list")
    if not isinstance(data["moves"], int) or isinstance(data["moves"], bool) or data["moves"] < 0:
        raise ValueError("Moves must be a non-negative integer")
    if not isinstance(data["rolls"], list):
        raise ValueError("Rolls must be a list")

    cleaned_inventory = []
    for item in data["inventory"]:
        if isinstance(item, str) and item in VALID_ITEMS and item not in cleaned_inventory:
            cleaned_inventory.append(item)
            if len(cleaned_inventory) == MAX_ITEMS:
                break

    cleaned_rolls = []
    for roll in data["rolls"]:
        if (
            not isinstance(roll, (list, tuple))
            or len(roll) != 2
            or not isinstance(roll[0], int)
            or isinstance(roll[0], bool)
            or roll[0] < 1
            or roll[0] > 6
            or not isinstance(roll[1], bool)
        ):
            raise ValueError("Roll records must contain a die result and boolean success")
        cleaned_rolls.append((roll[0], roll[1]))

    cleaned_hp = clamp(data["hp"], 0, MAX_HP)
    scene = data["scene"]
    if "end_death" not in SCENES or not SCENES["end_death"].get("ending", False):
        raise ValueError("Save data references a missing or invalid death ending")
    if cleaned_hp == 0 and not SCENES[scene].get("ending", False):
        scene = "end_death"

    collected_items = data.get("collected_items")
    if collected_items is None:
        collected_items = cleaned_inventory
    elif not isinstance(collected_items, list):
        raise ValueError("Collected items must be a list")
    else:
        cleaned_collected = []
        for item in collected_items:
            if isinstance(item, str) and item in VALID_ITEMS and item not in cleaned_collected:
                cleaned_collected.append(item)
        collected_items = cleaned_collected

    return {
        "scene": scene,
        "hp": cleaned_hp,
        "strength": clamp(data["strength"], 0, MAX_STRENGTH),
        "inventory": cleaned_inventory,
        "collected_items": collected_items,
        "moves": data["moves"],
        "rolls": cleaned_rolls,
        "version": 1,
    }


def save_game(state: dict, path: str = "saves/savegame.json") -> bool:
    """Atomically save game state, returning True on success."""
    payload = deepcopy(state)
    payload["version"] = 1
    temporary = path + ".tmp"
    try:
        directory = os.path.dirname(path)
        if directory:
            os.makedirs(directory, exist_ok=True)
        with open(temporary, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2)
        os.replace(temporary, path)
        print("Game saved.")
        return True
    except OSError as exc:
        try:
            if os.path.exists(temporary):
                os.remove(temporary)
        except OSError:
            pass
        print(f"Could not save: {exc}. Your progress is NOT saved.")
        return False


def load_game(path: str = "saves/savegame.json") -> dict:
    """Load and validate a save file."""
    if not os.path.exists(path):
        raise FileNotFoundError(path)
    try:
        with open(path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except json.JSONDecodeError as exc:
        raise ValueError("Save file is damaged and cannot be read") from exc
    except OSError as exc:
        raise ValueError("Save file could not be read") from exc
    return validate_state(data)

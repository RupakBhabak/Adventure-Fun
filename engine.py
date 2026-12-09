"""Game loop, scene traversal, encounters, and inventory logic."""

import random

from scenes import SCENES
from storage import VALID_ITEMS, save_game
from utils import MAX_ITEMS, MAX_HP, clamp, get_choice, get_yes_no, print_status, summarize_run


def new_game_state() -> dict:
    """Return the initial player state."""
    return {
        "scene": "start",
        "hp": 100,
        "strength": 3,
        "inventory": [],
        "moves": 0,
        "rolls": [],
    }


def add_item(state: dict, item: str) -> bool:
    """Add an item if the bag has space and does not already contain it."""
    if item not in VALID_ITEMS:
        print(f"You cannot pick up unknown item: {item}")
        return False
    if item in state["inventory"]:
        print(f"You already have {item}.")
        return False
    if len(state["inventory"]) >= MAX_ITEMS:
        print("Your bag is full (3/3). You leave the item behind.")
        return False
    state["inventory"].append(item)
    print(f"You obtained: {item}")
    return True


def available_choices(state: dict, scene: dict) -> list[dict]:
    """Return choices whose item requirements are currently satisfied."""
    return [
        choice
        for choice in scene.get("choices", [])
        if "requires_item" not in choice
        or choice["requires_item"] in state["inventory"]
    ]


def stat_check(state: dict, difficulty: int) -> bool:
    """Roll d6 plus strength and record the result."""
    roll = random.randint(1, 6)
    success = roll + state["strength"] >= difficulty
    state["rolls"].append((roll, success))
    print(f"You roll {roll} + Strength {state['strength']} = {roll + state['strength']} "
          f"(need {difficulty}). {'Success!' if success else 'Failure.'}")
    return success


def apply_choice(state: dict, choice: dict) -> str:
    """Apply a selected choice and return the next scene ID."""
    if "hp" in choice:
        state["hp"] = clamp(state["hp"] + choice["hp"], 0, MAX_HP)
        print(f"HP change: {choice['hp']:+d}")
    if "strength" in choice:
        state["strength"] += choice["strength"]
        print(f"Strength change: {choice['strength']:+d}")
    if "gives_item" in choice:
        add_item(state, choice["gives_item"])

    check = choice.get("check")
    if check is not None:
        if stat_check(state, check["difficulty"]):
            return check["on_success"]
        fail_hp = check.get("fail_hp", 0)
        state["hp"] = clamp(state["hp"] + fail_hp, 0, MAX_HP)
        if fail_hp:
            print(f"HP change: {fail_hp:+d}")
        return check["on_fail"]

    return choice["next"]


def play(state: dict, save_path: str = "saves/savegame.json") -> None:
    """Run a game from the current state until an ending or menu return."""
    while not SCENES[state["scene"]].get("ending", False):
        scene = SCENES[state["scene"]]
        print(f"\n{scene['text']}")
        print_status(state)

        choices = available_choices(state, scene)
        print("\nChoose an action:")
        for index, choice in enumerate(choices, start=1):
            print(f"{index}. {choice['label']}")
        print("s. Save")
        print("i. Inventory")
        print("q. Back to main menu")

        valid = [str(index) for index in range(1, len(choices) + 1)]
        valid.extend(["s", "i", "q"])
        while True:
            action = get_choice(">", valid)
            if action == "i":
                bag = ", ".join(state["inventory"]) if state["inventory"] else "empty"
                print(f"Inventory: {bag}")
                continue
            if action == "s":
                save_game(state, save_path)
                continue
            if action == "q":
                if get_yes_no("Save before returning to the main menu?"):
                    save_game(state, save_path)
                print("Returning to main menu.")
                return
            break

        choice = choices[int(action) - 1]
        next_scene = apply_choice(state, choice)
        state["moves"] += 1
        if state["hp"] <= 0:
            state["hp"] = 0
            state["scene"] = "end_death"
        else:
            state["scene"] = next_scene

    ending = SCENES[state["scene"]]
    print(f"\n{ending['text']}")
    print(summarize_run(state))

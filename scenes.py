"""Story data and scene-data validation."""

from utils import VALID_ITEMS

SCENES = {
    "start": {
        "text": "You stand at the dark entrance of Hollow Cave. A torch hangs on the wall.",
        "choices": [
            {"label": "Take the torch and enter", "next": "tunnel", "gives_item": "torch"},
            {"label": "Enter without light", "next": "dark_path", "hp": -10},
            {"label": "Walk away", "next": "end_coward"},
        ],
    },
    "tunnel": {
        "text": "A goblin guard blocks the tunnel with a crooked spear.",
        "choices": [
            {
                "label": "Fight the goblin",
                "check": {
                    "difficulty": 8,
                    "on_success": "guard_down",
                    "on_fail": "guard_down_hurt",
                    "fail_hp": -30,
                },
            },
            {"label": "Sneak past (needs torch)", "requires_item": "torch", "next": "treasure_room"},
            {"label": "Flee", "next": "start", "hp": -5},
        ],
    },
    "dark_path": {
        "text": "Without a torch, you stumble through total darkness and cut yourself on the rocks.",
        "choices": [
            {"label": "Follow the faint red glow", "next": "rest_ledge"},
            {"label": "Return to the entrance", "next": "start"},
        ],
    },
    "rest_ledge": {
        "text": "A dry ledge lets you catch your breath above a rushing underground river.",
        "choices": [
            {"label": "Climb toward the tunnel", "next": "tunnel"},
            {"label": "Cross the river", "next": "trap", "hp": -10},
        ],
    },
    "guard_down": {
        "text": "The guard drops. You find a brass key in his belt pouch.",
        "choices": [
            {"label": "Take the key and enter the treasure room", "next": "treasure_room", "gives_item": "key"},
            {"label": "Search the side passage", "next": "rest_ledge", "gives_item": "rations"},
        ],
    },
    "guard_down_hurt": {
        "text": "The guard wounds you before you escape to a narrow junction.",
        "choices": [
            {"label": "Use the hidden passage", "next": "treasure_room"},
            {"label": "Go back toward the entrance", "next": "start"},
        ],
    },
    "treasure_room": {
        "text": "Gold glitters around a huge stone chest. On the altar stands a jeweled idol.",
        "choices": [
            {"label": "Open the chest (needs key)", "requires_item": "key", "next": "end_treasure"},
            {"label": "Take the idol", "next": "trap", "hp": -50},
        ],
    },
    "trap": {
        "text": "The floor groans beneath you.",
        "choices": [
            {"label": "Leap toward the exit", "next": "end_escape", "hp": -10},
            {"label": "Wait for help", "next": "end_coward"},
        ],
    },
    "end_coward": {
        "text": "You give up and admit defeat. Nothing was won. THE END.",
        "ending": True,
    },
    "end_treasure": {
        "text": "The key turns. You claim the treasure and escape rich. THE END.",
        "ending": True,
    },
    "end_escape": {
        "text": "You escape with minor wounds and a single gold coin. THE END.",
        "ending": True,
    },
    "end_death": {
        "text": "Your strength fades, and the cave claims another adventurer. THE END.",
        "ending": True,
    },
}


def validate_scenes(scenes: dict) -> None:
    """Validate the story graph and raise ValueError for broken scenes."""
    if not isinstance(scenes, dict) or not scenes:
        raise ValueError("SCENES is empty or is not a dictionary")
    if "start" not in scenes:
        raise ValueError("SCENES is missing the 'start' scene")
    if "end_death" not in scenes:
        raise ValueError("SCENES is missing the 'end_death' scene")
    if not scenes["end_death"].get("ending", False):
        raise ValueError("The 'end_death' scene must be an ending")

    for scene_id, scene in scenes.items():
        if not isinstance(scene_id, str) or not isinstance(scene, dict):
            raise ValueError("Scene IDs and scene definitions must be dictionaries")
        if not isinstance(scene.get("text"), str):
            raise ValueError(f"Scene '{scene_id}' has no valid text")

        ending = scene.get("ending", False)
        if not isinstance(ending, bool):
            raise ValueError(f"Scene '{scene_id}' has an invalid ending flag")
        choices = scene.get("choices", [])
        if not ending and (not isinstance(choices, list) or not choices):
            raise ValueError(f"Non-ending scene '{scene_id}' must have at least one choice")

        if not isinstance(choices, list):
            raise ValueError(f"Scene '{scene_id}' choices must be a list")
        for choice in choices:
            if not isinstance(choice, dict) or not isinstance(choice.get("label"), str):
                raise ValueError(f"Scene '{scene_id}' has a choice without a valid label")

            if "next" in choice and "check" in choice:
                raise ValueError(f"Scene '{scene_id}' choice cannot have both 'next' and 'check'")
            if "next" not in choice and "check" not in choice:
                raise ValueError(f"Scene '{scene_id}' choice has no destination")

            for key in ("hp", "strength"):
                if key in choice and (
                    not isinstance(choice[key], int) or isinstance(choice[key], bool)
                ):
                    raise ValueError(f"Scene '{scene_id}' choice has invalid '{key}'")
            if "gives_item" in choice:
                if not isinstance(choice["gives_item"], str) or choice["gives_item"] not in VALID_ITEMS:
                    raise ValueError(f"Scene '{scene_id}' gives an unknown item")
            if "requires_item" in choice:
                if not isinstance(choice["requires_item"], str) or choice["requires_item"] not in VALID_ITEMS:
                    raise ValueError(f"Scene '{scene_id}' requires an unknown item")

            targets = []
            if "next" in choice:
                if not isinstance(choice["next"], str):
                    raise ValueError(f"Scene '{scene_id}' has an invalid next scene")
                targets.append(choice["next"])
            check = choice.get("check")
            if check is not None:
                if not isinstance(check, dict):
                    raise ValueError(f"Scene '{scene_id}' has an invalid stat check")
                for key in ("on_success", "on_fail"):
                    if key not in check:
                        raise ValueError(f"Scene '{scene_id}' check is missing '{key}'")
                    if not isinstance(check[key], str):
                        raise ValueError(f"Scene '{scene_id}' check has an invalid '{key}'")
                    targets.append(check[key])
                difficulty = check.get("difficulty")
                if not isinstance(difficulty, int) or isinstance(difficulty, bool):
                    raise ValueError(f"Scene '{scene_id}' has an invalid difficulty")
                fail_hp = check.get("fail_hp", 0)
                if not isinstance(fail_hp, int) or isinstance(fail_hp, bool):
                    raise ValueError(f"Scene '{scene_id}' check has invalid 'fail_hp'")

            for target in targets:
                if target not in scenes:
                    raise ValueError(f"Scene '{scene_id}' points to missing scene '{target}'")
        if not ending and not any("requires_item" not in choice for choice in choices):
            raise ValueError(f"Scene '{scene_id}' has no ungated choice")

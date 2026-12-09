# SPECS.md — Text-Based Adventure Game with Saved Progress

**Course:** Programming Lab Demonstration Project
**Language:** Python 3.10+ (standard library only)
**Project type:** Console application, linear/lightly-branching choice tree
**Estimated build time:** 1–2 days (about 300–400 lines of code)

---

## 1. Overview

A console story game in which the player reads a scene, picks a numbered option, and moves through a small story graph to one of several endings. The player has health, one strength stat, and a small inventory. Risky choices are resolved by a dice-based stat check. Progress can be saved to a JSON file and resumed later.

### Final Project Idea

**Concept:** A linear, lightly branching choice-tree adventure. The player explores a cave through numbered menus and reaches one of several endings. The game can be saved and resumed.

- **Story structure:** A single main path with a few small branches, about 12 scenes and 4 endings (best, escape, death, coward). The path depends on the player's choices, items, and dice results.
- **Navigation:** Numbered choices (`1`, `2`, `3`) and simple `yes`/`no` prompts. There is no free-roaming map. Extra keys: `s` (save), `i` (inventory), `q` (back to main menu).
- **State:** Current scene ID, health points (0–100), a `strength` stat (starts at 3), a move counter, and a log of dice rolls.
- **Inventory:** A fixed-size list holding at most 3 items, with basic add and check logic. Some choices require a specific item (for example a torch or a key).
- **Combat / Encounters:** Three kinds:
  - fixed-outcome choices (always the same result),
  - one dice-based stat check (`d6 + strength >= difficulty`) that leads to a win or a loss branch,
  - fleeing, which goes to a safe scene and may cost HP.
- **Persistence:** The player can save progress to a JSON file and load it from the main menu. Saves are validated on load, and damaged saves are handled with clear messages. Starting a new game resets the run.
- **Data structure:** The story is a dictionary of scenes (scene ID → text, choices, effects), kept separate from the game logic.
- **End-of-run summary:** After an ending, the game shows moves made, final HP, items collected, average dice roll, and dice success rate.
- **Reproducibility:** An optional `--seed N` command-line argument makes dice rolls repeat, which is useful for demos and testing.
- **Dependencies:** None. Python 3.10+ and the standard library only.

---

## 2. Goals and Non-Goals

**Goals**
- Run end to end from a terminal with `python main.py`.
- Never crash on bad input or a bad save file.
- Cover all 12 mandatory requirements, each one visibly in the code.
- Be demonstrable in 5 minutes.

**Non-Goals**
- No GUI, graphics, sound, or networking.
- No free-roaming map or real-time play.
- No third-party packages.

---

## 3. Gameplay Specification

### 3.1 Core loop

```
Main menu → (New Game | Load Game | Quit)
   ↓
Loop until the scene is an ending:
   show scene text + status line
   show numbered choices (filtered by inventory requirements)
   read and validate input
   apply the choice: effects, items, stat check
   if HP <= 0 → go to the "death" ending
   move to the next scene
   ↓
Show ending + run summary → back to main menu
```

### 3.2 Player state

| Variable | Type | Initial | Notes |
|---|---|---|---|
| `scene` | `str` | `"start"` | Current scene ID |
| `hp` | `int` | 100 | Clamped to 0–100 |
| `strength` | `int` | 3 | Added to dice rolls |
| `inventory` | `list[str]` | `[]` | Maximum 3 items |
| `moves` | `int` | 0 | Number of choices made |
| `rolls` | `list[tuple[int, bool]]` | `[]` | Each entry is (roll value, success?) |

### 3.3 Controls

- `1`, `2`, `3`, … select a choice.
- `s` saves the game and `q` returns to the main menu (offering to save first).
- `i` shows the inventory.
- Input is trimmed and lower-cased before it is checked.

### 3.4 Inventory

A fixed-size list (capacity `MAX_ITEMS = 3`).
- **Add:** refused with a message if the list is full or the item is already held.
- **Check:** a choice can require an item (for example `"torch"`). If the item is missing, the choice is hidden or shown as locked.

### 3.5 Encounters

1. **Fixed outcome:** the choice always gives the same result (for example, "take the shortcut → lose 20 HP").
2. **Stat check:** `roll = random.randint(1, 6)`. The check succeeds if `roll + strength >= difficulty`. A success leads to `on_success` and a failure leads to `on_fail`.
3. **Flee:** a plain choice that goes to a safe scene and may cost HP.

### 3.6 Story outline (about 12 scenes, 4 endings)

```
start (cave entrance)
├─ 1 Take torch (+item) ───────────→ tunnel
├─ 2 Enter in the dark ────────────→ dark_path (-10 HP)
└─ 3 Walk away ───────────────────→ end_coward   [ENDING]

tunnel
├─ 1 Fight goblin guard (check, DC 8) → success: guard_down | fail: -30 HP → guard_down_hurt
├─ 2 Sneak (needs torch) ──────────→ treasure_room
└─ 3 Flee ─────────────────────────→ start

treasure_room
├─ 1 Open chest (needs key) ───────→ end_treasure [ENDING - best]
└─ 2 Take idol ────────────────────→ trap (-50 HP) → end_death or end_escape
```

Endings: `end_coward`, `end_treasure`, `end_escape`, `end_death`. The final story text can be changed freely as long as it follows the scene schema in section 5.

---

## 4. Architecture

### 4.1 File layout

```
adventure/
├── main.py          # entry point: main menu and top-level loop
├── engine.py        # game loop, applying choices, stat checks
├── scenes.py        # SCENES dictionary (story data only)
├── storage.py       # save / load / validate save files
├── utils.py         # input helpers, display helpers, statistics
├── saves/           # created at runtime; holds savegame.json
├── tests/
│   └── test_game.py # a few unittest cases
├── requirements.txt # "# No third-party dependencies (Python 3.10+)"
├── README.md        # how to run (short)
└── SPECS.md         # this file
```

### 4.2 Module responsibilities

| Module | Key functions |
|---|---|
| `main.py` | `main()`, `show_main_menu()` |
| `engine.py` | `new_game_state()`, `play(state)`, `available_choices(state, scene)`, `apply_choice(state, choice)`, `stat_check(state, difficulty)`, `add_item(state, item)` |
| `scenes.py` | `SCENES` (dict) and `validate_scenes(scenes)` |
| `storage.py` | `save_game(state, path)`, `load_game(path)`, `validate_state(data)` |
| `utils.py` | `get_choice(prompt, valid)`, `get_yes_no(prompt)`, `clamp(v, lo, hi)`, `summarize_run(state)`, `print_status(state)` |

---

## 5. Data Design

### 5.1 Scene schema

```python
SCENES = {
    "start": {
        "text": "You stand at a dark cave entrance. A torch hangs on the wall.",
        "choices": [
            {"label": "Take the torch and enter",
             "next": "tunnel", "gives_item": "torch"},
            {"label": "Enter without light",
             "next": "dark_path", "hp": -10},
            {"label": "Walk away",
             "next": "end_coward"},
        ],
    },
    "tunnel": {
        "text": "A goblin guard blocks the tunnel.",
        "choices": [
            {"label": "Fight the goblin",
             "check": {"difficulty": 8,
                       "on_success": "guard_down",
                       "on_fail": "guard_down_hurt",
                       "fail_hp": -30}},
            {"label": "Sneak past (needs torch)",
             "requires_item": "torch", "next": "treasure_room"},
            {"label": "Flee", "next": "start"},
        ],
    },
    "end_coward": {
        "text": "You go home. Nothing happened. THE END.",
        "ending": True,
    },
}
```

**Choice keys** (all optional except `label`):
`next`, `hp` (delta), `strength` (delta), `gives_item`, `requires_item`, `check`.
**Scene keys:** `text`, `choices`, `ending` (boolean, default `False`).

### 5.2 Save file (`saves/savegame.json`)

```json
{
  "version": 1,
  "scene": "tunnel",
  "hp": 90,
  "strength": 3,
  "inventory": ["torch"],
  "moves": 1,
  "rolls": [[5, true]]
}
```

JSON tuples become lists on load, so `load_game` converts each roll back to a tuple.

### 5.3 Data structures used

| Structure | Where |
|---|---|
| `dict` | `SCENES`, game state, save file |
| `list` | inventory, choices, rolls |
| `tuple` | roll record `(value, success)` |
| `set` | `VALID_ITEMS` for item validation |

---

## 6. Algorithms and Logic

**Scene traversal (graph walk)**
```
while not SCENES[state["scene"]].get("ending"):
    choices = available_choices(state, scene)
    pick = get_choice(...)
    apply_choice(state, choices[pick])
```

**Stat check**
```
roll = random.randint(1, 6)
success = (roll + state["strength"]) >= difficulty
state["rolls"].append((roll, success))
return success
```

**Save validation (data cleaning)**
```
load JSON → check required keys → check types →
clamp hp to 0–100 → trim inventory to MAX_ITEMS →
remove unknown or duplicate items → check scene ID exists in SCENES
```

**Scene-data validation (run at startup)**
Every `next`, `on_success`, and `on_fail` target must exist in `SCENES`. Every non-ending scene must have at least one choice. If this fails, the program prints which scene is broken and exits.

**Run summary**
```
moves, final HP, items collected,
average roll  = statistics.mean(roll values)
success rate  = successes / total checks * 100
```

---

## 7. Input Validation and Error Handling

| Situation | Handling |
|---|---|
| Non-numeric or out-of-range choice | Re-prompt: `"Please enter a number between 1 and 3 (or s/i/q)."` |
| Empty input | Re-prompt |
| `Ctrl+C` / `Ctrl+D` (`KeyboardInterrupt`, `EOFError`) | Catch, print `"Goodbye!"`, exit cleanly |
| Save folder missing | Create it with `os.makedirs(..., exist_ok=True)` |
| Save write fails (`OSError`) | `"Could not save: <reason>. Your progress is NOT saved."` and the game continues |
| No save file on Load | `"No saved game found. Start a new game instead."` |
| Corrupt JSON (`json.JSONDecodeError`) | `"Save file is damaged and cannot be read."` and return to the menu |
| Valid JSON but wrong or missing fields | `validate_state` raises `ValueError` with the reason, handled the same way |
| Inventory full | `"Your bag is full (3/3). You leave the item behind."` |

Saving writes to a temporary file first and then calls `os.replace()`, so a crash during saving cannot destroy an existing save.

---

## 8. Requirement Coverage Map

| # | Requirement | Where it is demonstrated |
|---|---|---|
| 1 | Variables, data types, operators | State fields (`int`, `str`, `list`, `bool`, `tuple`); arithmetic in HP changes and `roll + strength >= difficulty`; comparison and logical operators |
| 2 | Conditionals and loops | Main-menu loop, game loop, input-retry loop, `if/elif` for special keys, `for` over choices |
| 3 | Functions and modular organization | Five modules with single-purpose functions (section 4.2) |
| 4 | Data structures | Scene dictionary, inventory list, roll tuples, item set |
| 5 | Input collection and validation | `get_choice`, `get_yes_no`; trimming, lower-casing, range checks |
| 6 | File reading and writing | `save_game` / `load_game` using the `json` module |
| 7 | Data cleaning and preprocessing | `validate_state` normalizes loaded data; input normalization |
| 8 | Numerical / statistical operations | Dice rolls, clamping, `statistics.mean`, success-rate percentage |
| 9 | Algorithms | Graph traversal over scenes, scene-data validation, stat-check logic |
| 10 | Error handling | `try/except` for I/O, JSON, keyboard interrupts; clear messages (section 7) |
| 11 | Reusable code and comments | Docstrings on every function, constants at the top (`MAX_ITEMS`, `MAX_HP`), no repeated logic |
| 12 | Reproducible execution | `requirements.txt` (no dependencies), pinned Python version, optional `random.seed()` via `--seed N` |

---

## 9. Reproducibility and Setup

**Requirements:** Python 3.10 or newer. No `pip install` is needed.

```bash
python --version          # must be 3.10+
python main.py            # normal play
python main.py --seed 42  # same dice rolls every run (useful for demos and tests)
python -m unittest discover tests   # run tests
```

`--seed` is parsed with `sys.argv` (or `argparse`) and calls `random.seed(N)`.

---

## 10. Testing Plan

**Automated (`unittest`)**
1. `validate_scenes(SCENES)` passes on the shipped story.
2. `add_item` refuses a fourth item and refuses duplicates.
3. `clamp` keeps HP within 0–100.
4. A save followed by a load returns an identical state.
5. `validate_state` rejects a dictionary with a missing key or an unknown scene.
6. `stat_check` with a seeded RNG gives a repeatable result.

**Manual**

| Test | Expected |
|---|---|
| Type `abc`, `0`, `99`, empty input | Re-prompted each time, no crash |
| Save, quit, load | Same scene, HP, and inventory |
| Delete the save file, then Load | Friendly message |
| Edit the save file to invalid JSON, then Load | "Damaged save" message |
| Set `"hp": 5000` in the save file | HP is clamped to 100 on load |
| Reach every ending | Summary is shown each time |
| `Ctrl+C` mid-game | Clean exit |

---

## 11. Demo Script (about 5 minutes)

1. Show the file layout and explain the modules (30 s).
2. Open `scenes.py` and show how the story is stored as data (30 s).
3. Start a new game with `--seed 42`, make two choices, trigger a stat check (1 min).
4. Enter bad input on purpose to show validation (30 s).
5. Press `s`, quit, then Load and show that progress is restored (1 min).
6. Corrupt the save file and show the error message (30 s).
7. Finish an ending and show the run summary (30 s).
8. Run the unit tests (30 s).

---

## 12. Suggested Implementation Order

1. `scenes.py` with 4–5 scenes, then `utils.py` input helpers.
2. `engine.py` loop with plain navigation.
3. HP, inventory, and requirements.
4. Stat check and endings.
5. `storage.py` save/load with validation.
6. Run summary and the `--seed` option.
7. Add the remaining scenes, write tests, and add comments/docstrings.
8. Write `README.md` and `requirements.txt`.

---

## 13. Acceptance Checklist

- [ ] `python main.py` runs with no errors on a clean machine
- [ ] At least 10 scenes and 3 endings are reachable
- [ ] Inventory has a fixed size with add and check logic
- [ ] At least one stat check and one fixed-outcome choice
- [ ] Save and load work, and a corrupt save is handled gracefully
- [ ] No input can crash the program
- [ ] Every function has a docstring; constants are named
- [ ] Tests pass
- [ ] All 12 requirements can be pointed to in the code

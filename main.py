"""Entry point for the Text-Based Adventure Game."""

import argparse
import random

from engine import new_game_state, play
from scenes import SCENES, validate_scenes
from storage import load_game
from utils import clear_screen, get_choice


SAVE_PATH = "saves/savegame.json"

def show_main_menu(first_run: bool) -> str:
    """Show the main menu and return the selected action."""
    clear_screen(first_run=first_run)
    print("\n=== Echoes of Hollow Cave ===")
    print("1. New Game")
    print("2. Load Game")
    print("3. Quit")
    return get_choice("Choose:", ["1", "2", "3"])


def main() -> None:
    """Run the main-menu loop and start or load games."""
    first_run = True
    parser = argparse.ArgumentParser(description="A text-based cave adventure")
    parser.add_argument("--seed", type=int, help="Seed the random number generator")
    args = parser.parse_args()
    if args.seed is not None:
        random.seed(args.seed)

    try:
        validate_scenes(SCENES)
        while True:
            action = show_main_menu(first_run)
            if action == "1":
                state = new_game_state()
                play(state, SAVE_PATH)
            elif action == "2":
                try:
                    state = load_game(SAVE_PATH)
                except FileNotFoundError:
                    print("No saved game found. Start a new game instead.")
                except ValueError:
                    print("Save file is damaged and cannot be read.")
                else:
                    print("Saved game loaded.")
                    play(state, SAVE_PATH)
            else:
                print("Goodbye!")
                return
            if first_run:
                first_run = False
    except KeyboardInterrupt:
        print("\nGoodbye!")
    except EOFError:
        print("\nGoodbye!")
    except ValueError as exc:
        print(f"Story data error: {exc}")


if __name__ == "__main__":
    main()

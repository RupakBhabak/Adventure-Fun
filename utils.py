"""Input helpers and display/statistics utilities."""

import statistics
import os

MAX_ITEMS = 3
MAX_HP = 100
MAX_STRENGTH = 10
VALID_ITEMS = {"torch", "key", "rations"}


def clamp(value: int, low: int, high: int) -> int:
    """Clamp value between low and high, inclusive."""
    return max(low, min(high, value))


def clear_screen(first_run: bool) -> None:
    """Prompt the user, then clear the terminal screen."""
    if not first_run:
        input("Press Any Key to Continue....")
    os.system("cls" if os.name == "nt" else "clear")


def get_choice(prompt: str, valid: list[str]) -> str:
    """Prompt until input exactly matches one of the valid normalized values."""
    while True:
        raw = input(f"{prompt} ").strip().lower()
        if raw in valid:
            return raw
        number_choices = [value for value in valid if value.isdigit()]
        if "s" in valid and "i" in valid and "q" in valid:
            numbers = [int(value) for value in number_choices]
            if numbers == list(range(1, len(numbers) + 1)):
                print(f"Please enter a number between 1 and {len(numbers)} (or s/i/q).")
            else:
                print(f"Please enter one of: {', '.join(number_choices)} (or s/i/q).")
            continue
        print("Please enter a valid choice.")


def get_yes_no(prompt: str) -> bool:
    """Prompt until the user enters yes or no."""
    while True:
        answer = input(f"{prompt} (yes/no): ").strip().lower()
        if answer in ("y", "yes"):
            return True
        if answer in ("n", "no"):
            return False
        print("Please enter yes or no.")


def print_status(state: dict) -> None:
    """Print the player's current status line."""
    bag = ", ".join(state["inventory"]) if state["inventory"] else "empty"
    print(f"\nHP: {state['hp']}/{MAX_HP} | Strength: {state['strength']} | Bag: {bag}")
    print(f"Moves: {state['moves']}")


def summarize_run(state: dict) -> str:
    """Create a run-summary string for an ending."""
    roll_values = [roll[0] for roll in state["rolls"]]
    average = statistics.mean(roll_values) if roll_values else 0.0
    successes = sum(1 for _, success in state["rolls"] if success)
    success_rate = (successes / len(state["rolls"]) * 100) if state["rolls"] else 0.0
    collected = state.get("collected_items", state["inventory"])
    items = ", ".join(collected) if collected else "none"
    return (
        f"\n=== Run Summary ===\n"
        f"Moves made: {state['moves']}\n"
        f"Final HP: {state['hp']}\n"
        f"Items: {items}\n"
        f"Average dice roll: {average:.2f}\n"
        f"Dice success rate: {success_rate:.1f}%"
    )

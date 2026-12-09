# Echoes of Hollow Cave

A terminal text adventure built with Python 3.10+ and the standard library. The game has 12
scenes, a three-slot inventory, dice checks, four endings, and JSON save/load.

## Dependencies

- Python 3.10 or newer
- No third-party Python packages are required. `requirements.txt` documents this; there is
  nothing to install with pip to run the game.

Check your Python version:

```bash
python --version
```

## Setup

Run commands from the project root. A virtual environment is optional. To create and activate
one on Windows:

```powershell
py -3 -m venv .env
.\.env\Scripts\Activate.ps1
```

On macOS or Linux:

```bash
python3 -m venv .env
source .env/bin/activate
```

No package-install step is needed.

## Execution

Start a normal game:

```bash
python main.py
```

Seed the dice generator for repeatable rolls (useful for demos and tests):

```bash
python main.py --seed 42
```

The game saves to `saves/savegame.json` when you choose to save. The save directory is created
automatically if needed.

## Tests

Run the unit tests from the project root:

```bash
python -m unittest discover tests
```

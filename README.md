# Echoes of Hollow Cave

A terminal text adventure built with Python 3.10+ and the standard library.

## Run

```bash
python main.py
python main.py --seed 42
```

## Test

```bash
python -m unittest discover tests
```

The game has 12 scenes, a three-slot inventory, dice checks, four endings, JSON save/load,
and deterministic dice rolls when `--seed` is supplied.

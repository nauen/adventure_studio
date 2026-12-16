"""One shared visible value/caption contract for the two v6 RNG opcodes."""
import os


def random_fixture():
    variant = os.environ.get("ADVENTURE_STUDIO_RANDOM_FIXTURE", "signed")
    if variant == "signed":
        return ((-2, "DRAW MINUS TWO", 28), (-1, "DRAW MINUS ONE", 54), (0, "DRAW ZERO", 76))
    if variant == "zero-based":
        return ((0, "DRAW ZERO", 28), (1, "DRAW ONE", 54), (2, "DRAW TWO", 76))
    raise ValueError(f"Unknown random-value acceptance fixture: {variant}")

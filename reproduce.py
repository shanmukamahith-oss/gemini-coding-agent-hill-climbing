"""An independent, synthetic regression case for upstream precision loss."""
from math import isclose


def check():
    rows = ["12.99", "2.50", "-0.20"]
    truncated = sum(int(float(s)) for s in rows)
    corrected = sum(float(s) for s in rows)
    if isclose(truncated, 15.29) or not isclose(corrected, 15.29):
        raise AssertionError("This example must distinguish the two input paths")
    return truncated, corrected


if __name__ == "__main__":
    before, after = check()
    print(f"Truncating loader {before:.2f} | preserving loader {after:.2f}")

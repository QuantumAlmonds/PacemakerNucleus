"""Compatibility entry point for the analytic grid example."""
from pathlib import Path
import sys

# Slurm launches historical scripts by path, sometimes from a scratch directory.
if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from interval_grid.circle_example import main, run as run


if __name__ == "__main__":
    main()

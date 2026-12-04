"""Legacy import path for scripts and pickles created before the grid package move."""
from pathlib import Path
import sys

# Slurm launches historical scripts by path, sometimes from a scratch directory.
if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from interval_grid import (
    Bounds as Bounds,
    Coordinates as Coordinates,
    Cube as Cube,
    Cubes as Cubes,
    FollowResult as FollowResult,
    Refinement as Refinement,
    Surface as Surface,
    Values as Values,
    Vertex as Vertex,
    Vertices as Vertices,
    initialize as initialize,
    initialize_follow as initialize_follow,
    new_follow_step as new_follow_step,
    new_iteration as new_iteration,
    ordered_measurements as ordered_measurements,
)
from interval_grid.grid import (
    _Lattice as _Lattice,
    _Patch as _Patch,
)

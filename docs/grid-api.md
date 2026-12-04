# Sampling a scalar field

The `interval_grid` package depends only on NumPy. Run the example from the repository root with `python -m interval_grid.circle_example`.

Start a `Refinement` with one physical interval and one coarse division count per axis.
Its `coordinates` array has one row per requested point, in the units of the bounds.
Return an array with those exact coordinates followed by the measured scalar.
Delivering rows out of order is supported. Duplicate, missing, unknown, or nonfinite
measurements raise `ValueError`. Preserve the coordinates supplied by the grid;
rounding them can identify a different point.

```python
import numpy as np
from interval_grid import Refinement

grid = Refinement.start(bounds=((-1.5, 1.5),) * 2, divisions=(4, 4))
points = grid.coordinates
values = (points ** 2).sum(axis=1) - 1
finer = grid.refine(np.column_stack((points, values)))
```

A vertex is an integer tuple. At level zero, vertex zero lies at the lower bound.
Each refinement doubles the integer coordinates of existing vertices and halves
the physical spacing. A cube contains its corner vertices in binary offset order;
its first corner is its lower origin. `prior_values` holds samples at the previous
level. `refine` handles their conversion internally.

At the desired resolution, choose a measured crossing cube. Pass its corners
and their values to `Surface.from_seed`. Evaluate `surface.coordinates`, call
`surface.advance(rows)`, and repeat until there are no requested vertices.
The public follower traverses face-connected crossing cells, including cells with
already measured corners. Other disconnected components require their own seeds.
The [circle example](../interval_grid/circle_example.py) runs this loop.

Historical checkpoints retain their original class names and tuple interfaces.
The historical frontier kernel used for benchmark comparisons schedules neighbors
with missing samples. The public surface interface also visits fully sampled
neighbors when fronts meet; the circle's exhaustive oracle checks that distinction.

"""Recover the unit circle using sampled field values, then check every crossing cell."""
from __future__ import annotations

from numpy.typing import NDArray

import argparse
from itertools import product
from pathlib import Path

import numpy as np

from . import Refinement, Surface


def field(points: NDArray[np.float64]) -> NDArray[np.float64]:
    return (points ** 2).sum(axis=1) - 1


def measurements(points: NDArray[np.float64]) -> NDArray[np.float64]:
    return np.column_stack((points, field(points)))


def run(output: Path) -> None:
    bounds = ((-1.5, 1.5),) * 2
    grid = Refinement.start(bounds=bounds, divisions=(4, 4))
    count = 0
    for _ in range(3):
        count += len(grid.coordinates)
        grid = grid.refine(measurements(grid.coordinates))
    size = grid.divisions[0] * 2 ** grid.level
    spacing = 3 / size
    for cube in grid.cubes:
        vals = field(np.array(cube) * spacing - 1.5)
        if min(vals) < 0 < max(vals):
            break
    surface = Surface.from_seed(bounds=bounds, divisions=grid.divisions, level=grid.level,
                                cube=cube, values=dict(zip(cube, vals)))
    while surface.vertices:
        surface = surface.advance(measurements(surface.coordinates))

    # Independent exhaustive oracle on the same lattice.
    axis = np.linspace(-1.5, 1.5, size + 1)
    negative = axis[:, None]**2 + axis**2 < 1
    corners = np.stack([negative[i:i+size, j:j+size] for i,j in product(range(2), repeat=2)])
    expected = set(zip(*np.where(corners.any(axis=0) & ~corners.all(axis=0))))
    found = {c[0] for c in surface.boundary}
    if found != expected:
        raise ValueError(f"Surface differs from exhaustive scan by {len(found ^ expected)} cells")
    rects = [f'<rect x="{x}" y="{y}" width="1" height="1"/>' for x,y in sorted(found)]
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}" width="320" height="320">'
                      '<title>Crossing cells and analytic unit circle</title><g fill="#94cbdc">' +
                      ''.join(rects) + f'</g><circle cx="{size/2}" cy="{size/2}" r="{1/spacing}" '
                      'fill="none" stroke="#923609" stroke-width=".18"/></svg>\n')
    print(f"Bisection: {count} samples. Following: {len(surface.values)} samples, "
          f"{len(found)} crossing cells. Exhaustive check passed. SVG: {output}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("build/circle.svg"))
    run(parser.parse_args().output)


if __name__ == "__main__":
    main()

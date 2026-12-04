"""Compare dense-index cutoffs at two spatial densities in independent processes."""
from __future__ import annotations

import argparse
from itertools import product
import json
from pathlib import Path
import resource
import subprocess
import sys
from time import perf_counter

import numpy as np
from adaptive_grid import _Lattice, _Patch


def measure(layout: str, factor: int) -> dict[str, str | float | int]:
    lattice = _Lattice([(0, 450), (0, 32), (0, 32)], [450, 32, 32], 0)
    x = {"compact": range(16), "separated": [*range(4), *range(222, 226)],
         "distant": [*range(4), *range(440, 444)]}[layout]
    ids = lattice.ids(np.array(list(product(x, range(32), range(32)))))
    span = int(ids.max() - ids.min() + lattice.offsets[-1] + 1)
    ratio = span / (len(ids) * len(lattice.offsets))
    start = perf_counter()
    patch = _Patch(lattice, ids, dense_factor=factor)
    seconds = perf_counter() - start
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return dict(layout=layout, factor=factor, ratio=ratio, dense=ratio <= factor,
                vertices=len(patch.nodes), seconds=seconds,
                peak_rss_bytes=peak if sys.platform == "darwin" else peak * 1024)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--worker", nargs=2)
    parser.add_argument("--output", type=Path, default=Path("build/index.json"))
    args = parser.parse_args()
    if args.worker:
        print(json.dumps(measure(args.worker[0], int(args.worker[1]))))
    else:
        rows: list[dict[str, str | float | int]] = []
        for layout, factor in product(["compact", "separated", "distant"], [0, 2, 4, 8]):
            cmd = [sys.executable, __file__, "--worker", layout, str(factor)]
            rows.extend(json.loads(subprocess.check_output(cmd)) for _ in range(5))
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(rows, indent=2) + "\n")

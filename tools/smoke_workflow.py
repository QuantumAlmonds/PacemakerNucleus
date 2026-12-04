"""Exercise cluster Python entry points locally on one rank and check receipts' artifacts."""
import os
from pathlib import Path
import pickle
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np

MODEL = Path(__file__).resolve().parents[1] / "pacemakernucleus_3D_code"
sys.path.insert(0, str(MODEL))
from Iteration import Iteration
from Iteration_Follow import Iteration as Follow
from adaptive_grid import initialize


def main():
    with TemporaryDirectory() as root:
        env = dict(os.environ, PACEMAKER_ROOT=root)
        os.environ["PACEMAKER_ROOT"] = root

        def run(script, *args):
            return subprocess.check_output([sys.executable, str(MODEL/script), *args], env=env,
                                           cwd=root, text=True)

        for iteration, count in ((2, 4), (7, 2)):
            output = run("workflow.py", "work", "--dry-run", "--batch", "test",
                         "--iteration", str(iteration), "--splits", str(count))
            assert f"--array 0-{count-1}" in output and f"iteration_{iteration}" in output

        level = 2
        bounds, divisions = [(-100, -90), (0, .1), (0, .1)], [1, 1, 1]
        point = np.array([[-90, .1, .1]])
        checkpoint = Iteration("smoke", bounds, divisions, level, point, ((4,4,4),), (), {})
        checkpoint.save()
        directory = Path(checkpoint.file_tree.get_its_num_dir(0, level))
        first = next(directory.glob("*pre*"))
        output = run("Split_iteration.py", first.name, str(level), "1")
        batch = output.split("Split batch ID: ")[1].splitlines()[0]
        split = next(p for p in directory.glob("*pre*") if p != first)
        run("sim_network_split.py", "0", str(level), "local", batch)
        run("aggregate_results.py", split.name, str(level), "1")
        complete = next(directory.glob("*post*"))
        with complete.open("rb") as stream:
            rows = pickle.load(stream).results
        np.testing.assert_array_equal(rows[:, :-1], point)
        run("generate_new_it.py", complete.name, str(level))

        # A measured last vertex makes a boundary cell at level zero.
        scaled, vertices, cubes = initialize(bounds, divisions)
        follow = Follow("smoke", bounds, divisions, 0, scaled[-1:], vertices[-1:], (), cubes,
                        {p: 80. for p in vertices[:-1]})
        follow.save()
        folder = Path(follow.file_tree.get_its_num_dir(0, 0))
        run("run_follow.py", "0", next(folder.glob("*pre*")).name)
        with (folder / "finalized_surface.pkl").open("rb") as stream:
            final = pickle.load(stream)
        assert len(final.No) == 8 and not len(final.nodes_scaled)
        print("Verified split, worker, aggregate, refine, and finish on one rank")


if __name__ == "__main__":
    main()

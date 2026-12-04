"""Run ten paired wiring realizations and replay the first saved edge list."""
from __future__ import annotations

from collections.abc import Sequence

import argparse
import hashlib
import json
import platform
import random
import subprocess
import sys
from pathlib import Path

import neuron
import numpy as np

from network import network_func, sample_topology

ROOT = Path(__file__).resolve().parents[1]


def run(output: Path) -> None:
    source = json.loads((ROOT / "examples/fixtures/coarse-grid.json").read_text())
    a, b = source["edge"]
    points = [a, np.mean([a, b], axis=0).tolist(), b]
    output.mkdir(parents=True, exist_ok=True)
    report = dict(commit=subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
                  python=platform.python_version(), numpy=np.__version__, neuron=neuron.__version__,
                  platform=platform.platform(), edge_rule=source["rule"], source_sha256=source["source_sha256"],
                  coordinates=points, detector=dict(stop_ms=100, relative_tolerance=0.5,
                  last_spike_after_ms=100-(100/3+7), sentinel=-1e-15), trials=[])
    def simulate(path: Path, point: Sequence[float]) -> float:
        command = [sys.executable, __file__, "--edges", str(path.resolve()), "--point", *map(str, point)]
        return float(subprocess.check_output(command, cwd=output, text=True).splitlines()[-1])
    for seed in range(10):
        edges = sample_topology(random.Random(seed))
        path = output / f"edges-{seed}.json"
        path.write_text(json.dumps(edges, separators=(",", ":")) + "\n")
        frequencies = [simulate(path, point) for point in points]
        report["trials"].append(dict(seed=seed, edges=path.name, sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                                     hz=frequencies))
        (output / "trials.json").write_text(json.dumps(report, indent=2) + "\n")
        print(seed, frequencies, flush=True)
    replay = simulate(output / "edges-0.json", points[0])
    if replay != report["trials"][0]["hz"][0]:
        raise ValueError("Saved edge replay diverged")
    labels = np.array([trial["hz"] for trial in report["trials"]]) > 0
    report.update(replay_hz=replay, positive_counts=labels.sum(axis=0).tolist(),
                  paired_endpoint_changes=int(np.sum(labels[:, 0] != labels[:, 2])))
    (output / "trials.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "build/wiring")
    parser.add_argument("--edges", type=Path)
    parser.add_argument("--point", nargs=3, type=float)
    args = parser.parse_args()
    if args.edges:
        print(network_func((args.point, 0), json.loads(args.edges.read_text()))[0])
    else:
        run(args.output)

"""Submit one Discovery workflow stage from an activated MPI-enabled environment."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shlex
import subprocess


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices="init split work aggregate refine seed follow finish".split())
    parser.add_argument("--iteration", type=int)
    parser.add_argument("--input-receipt", type=Path)
    parser.add_argument("--receipt", type=Path)
    parser.add_argument("--checkpoint")
    parser.add_argument("--refined-checkpoint")
    parser.add_argument("--batch")
    parser.add_argument("--splits", type=int)
    parser.add_argument("--task", type=int, help="rerun one worker split")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    if args.input_receipt:
        receipt = json.loads(args.input_receipt.read_text())
        for key in ("iteration", "checkpoint", "batch", "splits"):
            if getattr(args, key) is None:
                setattr(args, key, receipt.get(key))
    if args.iteration is None:
        args.iteration = 0
    if args.iteration < 0 or (args.splits is not None and args.splits < 1):
        parser.error("iteration must be nonnegative and splits positive")
    if args.stage == "init" and args.iteration:
        parser.error("the coarse initial grid is level 0")
    if not os.environ.get("PACEMAKER_ROOT"):
        parser.error("set PACEMAKER_ROOT to your run directory")
    scripts = {"init":"step1", "split":"step2", "work":"step3", "aggregate":"step4",
               "refine":"step5", "seed":"f_step1", "follow":"f_step5", "finish":"step_follow"}
    fields = {"init":(), "split":("checkpoint","iteration","splits"), "work":("iteration","batch"),
              "aggregate":("checkpoint","iteration","splits"), "refine":("checkpoint","iteration"),
              "seed":("checkpoint","refined_checkpoint","iteration"), "follow":("checkpoint","iteration"),
              "finish":("iteration","checkpoint")}
    root = Path(os.environ["PACEMAKER_ROOT"]).expanduser().resolve()
    os.environ["PACEMAKER_ROOT"] = str(root)
    model = Path(__file__).resolve().parent
    os.environ["PACEMAKER_MODEL_DIR"] = str(model)
    logs = root / "logs"
    log_pattern = "%A_%a.out" if args.stage == "work" else "%j.out"
    cmd = ["sbatch", "--wait", "--parsable", "--chdir", str(root),
           "--output", str(logs / log_pattern)]
    if args.stage == "work":
        if not args.splits or (args.task is not None and not 0 <= args.task < args.splits):
            parser.error("work requires --splits and a valid optional --task")
        cmd += ["--array", str(args.task) if args.task is not None else f"0-{args.splits - 1}"]
    elif args.task is not None:
        parser.error("--task applies only to work")
    cmd.append(str(Path(__file__).with_name(scripts[args.stage]+".bash").resolve()))
    for field in fields[args.stage]:
        value = getattr(args, field)
        if value is None:
            parser.error(f"{args.stage} requires --{field.replace('_','-')}")
        cmd.append(str(value))
    folder = Path(os.environ["PACEMAKER_ROOT"]) / "iterations" / f"iteration_{args.iteration}"
    print(f"Checkpoint directory: {folder}\n{shlex.join(cmd)}", flush=True)
    if not args.dry_run:
        logs.mkdir(parents=True, exist_ok=True)
        job = subprocess.check_output(cmd, text=True).strip().split(";")[0]
        metadata = dict(job=job, stage=args.stage, iteration=args.iteration, splits=args.splits)
        if args.stage == "finish":
            metadata["checkpoint"] = "finalized_surface.pkl"
        elif args.stage != "work":
            for line in (logs / f"{job}.out").read_text().splitlines():
                if line.startswith("Iteration saved as "):
                    metadata["checkpoint"] = line[len("Iteration saved as "):] + ".pkl"
                if line.startswith("Split batch ID: "):
                    metadata["batch"] = line.split()[-1]
            if "checkpoint" not in metadata or (args.stage == "split" and "batch" not in metadata):
                raise RuntimeError(f"Job {job} completed without expected checkpoint identifiers")
        if args.stage == "refine":
            metadata["iteration"] += 1
        if args.receipt:
            args.receipt.parent.mkdir(parents=True, exist_ok=True)
            args.receipt.write_text(json.dumps(metadata, indent=2) + "\n")
        print(json.dumps(metadata))


if __name__ == "__main__":
    main()

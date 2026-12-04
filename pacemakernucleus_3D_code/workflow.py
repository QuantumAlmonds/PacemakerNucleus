"""Submit one Discovery workflow stage from an activated MPI-enabled environment."""
import argparse
import os
from pathlib import Path
import shlex
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices="init split work aggregate refine seed follow finish".split())
    parser.add_argument("--iteration", type=int, default=0)
    parser.add_argument("--checkpoint")
    parser.add_argument("--refined-checkpoint")
    parser.add_argument("--batch")
    parser.add_argument("--splits", type=int)
    parser.add_argument("--task", type=int, help="rerun one worker split")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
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
    cmd = ["sbatch", "--wait", "--chdir", str(Path(__file__).resolve().parent)]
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
        subprocess.run(cmd, check=True)


if __name__ == "__main__":
    main()

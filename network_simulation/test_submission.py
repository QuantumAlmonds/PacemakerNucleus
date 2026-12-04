"""Check receipt propagation through the real CLI with a stand-in for sbatch."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).with_name("workflow.py")


class SubmissionTests(unittest.TestCase):
    def test_split_receipt_pins_workers_and_selects_aggregation(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            fake = root / "sbatch"
            fake.write_text(
                "#!/bin/sh\n"
                "printf '%s\\n' 'Iteration saved as seed_pre_sim_iteration_4' "
                "'Split batch ID: batch4' > \"$PACEMAKER_ROOT/logs/123.out\"\n"
                "echo 123\n"
            )
            fake.chmod(0o755)
            env = dict(os.environ, PATH=temp + os.pathsep + os.environ["PATH"],
                       PACEMAKER_ROOT=str(root / "scratch"))
            receipt = root / "split.json"

            def submit(*args):
                return subprocess.run([sys.executable, str(SCRIPT), *args],
                                      env=env, text=True, capture_output=True)

            result = submit("split", "--iteration", "4", "--checkpoint", "seed.pkl",
                            "--splits", "3", "--receipt", str(receipt))
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(receipt.read_text())["batch"], "batch4")
            work = submit("work", "--input-receipt", str(receipt), "--dry-run")
            self.assertEqual(work.returncode, 0, work.stderr)
            self.assertIn("--array 0-2", work.stdout)
            self.assertIn("step3.bash 4 batch4", work.stdout)
            aggregate = submit("aggregate", "--input-receipt", str(receipt), "--dry-run")
            self.assertIn("step4.bash seed_pre_sim_iteration_4.pkl 4 3", aggregate.stdout)
            retry = submit("work", "--input-receipt", str(receipt), "--task", "2", "--dry-run")
            self.assertIn("--array 2 ", retry.stdout)
            self.assertNotEqual(submit("work", "--input-receipt", str(receipt),
                                       "--task", "3", "--dry-run").returncode, 0)

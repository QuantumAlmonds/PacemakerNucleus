#!/bin/bash
#SBATCH -p long
#SBATCH -n 128
#SBATCH -t 24:00:00
#SBATCH -J SimulateSplits

set -eu
mpirun -n "$SLURM_NTASKS" python "${PACEMAKER_MODEL_DIR:-.}/sim_network_split.py" "$SLURM_ARRAY_TASK_ID" "$1" "$SLURM_ARRAY_JOB_ID" "$2"

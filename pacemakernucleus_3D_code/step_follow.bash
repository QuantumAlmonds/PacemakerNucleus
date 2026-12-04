#!/bin/bash
#SBATCH -p long
#SBATCH -n 300
#SBATCH -t 25:00:00
#SBATCH --mem=200Gb
#SBATCH -J New_Follow_Step

set -eu
mpirun -n "$SLURM_NTASKS" python "${PACEMAKER_MODEL_DIR:-.}/run_follow.py" "$1" "$2"

#!/bin/bash
#SBATCH -p long
#SBATCH -n 1
#SBATCH -t 01:00:00
#SBATCH --mem=10Gb
#SBATCH -J Split_Iteration

set -eu
python "${PACEMAKER_MODEL_DIR:-.}/Split_iteration.py" "$1" "$2" "$3"

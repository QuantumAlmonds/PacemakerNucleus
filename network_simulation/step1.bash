#!/bin/bash
#SBATCH -p short
#SBATCH -n 1
#SBATCH -t 01:00:00
#SBATCH -J Initialize_grid

set -eu
python "${PACEMAKER_MODEL_DIR:-.}/Initialize_grid.py"

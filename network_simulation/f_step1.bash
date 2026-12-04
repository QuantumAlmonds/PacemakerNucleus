#!/bin/bash
#SBATCH -p long
#SBATCH -n 1
#SBATCH --mem=20Gb
#SBATCH -t 01:00:00
#SBATCH -J Initialize_grid

set -eu
python "${PACEMAKER_MODEL_DIR:-.}/Initialize_Follow_Grid.py" "$1" "$2" "$3"

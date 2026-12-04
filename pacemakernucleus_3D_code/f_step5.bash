#!/bin/bash
#SBATCH -p long
#SBATCH -n 1
#SBATCH -t 24:00:00
#SBATCH --mem=200Gb
#SBATCH -J New_Follow_Step

set -eu
python "${PACEMAKER_MODEL_DIR:-.}/gen_follow_step.py" "$1" "$2"

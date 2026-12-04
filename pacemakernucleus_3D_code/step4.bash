#!/bin/bash
#SBATCH -p long
#SBATCH -n 1
#SBATCH --mem=15Gb
#SBATCH -t 01:00:00
#SBATCH -J Aggregate_Results

set -eu
python "${PACEMAKER_MODEL_DIR:-.}/aggregate_results.py" "$1" "$2" "$3"

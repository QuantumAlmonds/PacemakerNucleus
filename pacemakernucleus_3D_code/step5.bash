#!/bin/bash
#SBATCH -p long
#SBATCH -n 1
#SBATCH -t 24:00:00
#SBATCH --mem=200Gb
#SBATCH -J New_Iteration

set -eu
python generate_new_it.py "$1" "$2"

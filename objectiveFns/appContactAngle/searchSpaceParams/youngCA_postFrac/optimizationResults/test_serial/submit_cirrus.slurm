#!/bin/bash
#SBATCH --job-name=np   # Job name
#SBATCH --output=np.log # Standard output log file
#SBATCH --error=error_np.log   # Standard error log file
#SBATCH --time=48:00:00           # Time limit hrs:min:sec
#SBATCH --partition=standard      # Partition name
#SBATCH --account=sc139-wetting
#SBATCH --qos=lowpriority
#SBATCH --ntasks=1                # Number of tasks (processes)
#SBATCH --cpus-per-task=32         # Number of CPU cores per task

# Run the executable
srun ./run.exe
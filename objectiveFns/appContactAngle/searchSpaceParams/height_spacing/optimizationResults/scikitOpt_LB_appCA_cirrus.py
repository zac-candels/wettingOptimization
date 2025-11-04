"""
What happens in each iteration of optimization procedure:
 1. Write `input.txt` with current parameters.
 2. Run C++ simulation (e.g. `./run.exe`).
 3. Read in value output by the c++ function
 4. Parse and return objective.
"""
import subprocess
import numpy as np
import os
import re
import time

min_or_max = "max"

# --- Utility: run one simulation & analysis ---

def run_simulation(height: float, spacing: float, min_or_max: str) -> float:
    """
    Run one simulation via SLURM, wait until it finishes, then run analysis.
    Returns: negative velocity (for minimization in gp_minimize).
    """
    full_path = "./LB_sim"

    # --- Step 1: Write input.txt ---
    with open(os.path.join(full_path, 'input.txt'), 'r') as f:
        lines = f.readlines()

    new_lines = []
    for line in lines:
        if line.strip().startswith("postheight="):
            new_lines.append(f"postheight={height:.2f} #post height\n")
        elif line.strip().startswith("postSeparation="):
            new_lines.append(f"postSeparation={spacing:.2f} # distance between posts\n")
        else:
            new_lines.append(line)

    with open(os.path.join(full_path, 'input.txt'), 'w') as f:
        f.writelines(new_lines)

    # --- Step 2: Submit job with sbatch ---
    submit = subprocess.run(
        ["sbatch", "submit_cirrus.slurm"],
        cwd=full_path,
        capture_output=True,
        text=True
    )
    submit.check_returncode()

    # Example output: "Submitted batch job 12345"
    m = re.search(r"Submitted batch job (\d+)", submit.stdout)
    if not m:
        raise RuntimeError(f"Couldn't parse job ID from sbatch output: {submit.stdout}")
    job_id = m.group(1)
    print(f"[run_simulation] Submitted job {job_id} for height={height:.2f}, spacing={spacing:.2f}")

    # --- Step 3: Wait until job completes ---
    while True:
        check = subprocess.run(
            ["squeue", "-j", job_id],
            capture_output=True,
            text=True
        )
        if job_id not in check.stdout:
            break  # job finished
        time.sleep(5)  # wait 5 seconds before checking again

    print(f"[run_simulation] Job {job_id} finished. Running analysis...")

    # --- Step 4: Run analysis script ---
    analysis = subprocess.run(
        ["python", "measure_CA.py"],
        cwd=full_path,
        capture_output=True,
        text=True,
        timeout=300
    )
    analysis.check_returncode()

    lines = analysis.stdout.strip().splitlines()
    if not lines:
        raise RuntimeError("measure_CA.py produced no output")
    print("Number of lines in cmeasure_CA is", len(lines))
    last = lines[-1]
    m = re.search(r"theta\s*=\s*:? *([+-]?[0-9]*\.?[0-9]+(?:[eE][+-]?[0-9]+)?)", last)
    if not m:
        raise RuntimeError(f"Couldn't parse a number from measure_CA.py output: {last!r}")

    val = float(m.group(1))
    print(f"[run_simulation] Parsed angle = {val:.6f}")

    if min_or_max == "min":
        return val
    else:
        return -val  # minus sign because gp_minimize minimizes



from skopt import gp_minimize
from skopt.space import Real
from skopt.space import Integer
from skopt.callbacks import VerboseCallback

def print_best_so_far(res, min_or_max):
        
    if min_or_max == "min":
        current_iteration = len(res.func_vals)
        current_fn_val = res.func_vals[-1]
        current_params = res.x_iters[-1]
        height, spacing = current_params
        
        print(f"[Iter {len(res.func_vals)}] Current fn. value: {current_fn_val:.4f} at (height={height:.2f}, spacing={spacing:.2f})")
        
        current_best_idx = int(np.argmin(res.func_vals))
        current_best_val = res.func_vals[current_best_idx]
        current_best_params = res.x_iters[current_best_idx]
        height, spacing = current_best_params
        print(f"[Iter {len(res.func_vals)}] Best objective so far: {current_best_val:.4f} at (height={height:.2f}, spacing={spacing:.2f})\n\n")
        
    else:
        current_iteration = len(res.func_vals)
        current_fn_val = -res.func_vals[-1]
        current_params = res.x_iters[-1]
        height, spacing = current_params
        
        print(f"[Iter {len(res.func_vals)}] Current fn. value: {current_fn_val:.4f} at (height={height:.2f}, spacing={spacing:.2f})")
        
        current_best_idx = int(np.argmin(res.func_vals))
        current_best_val = -res.func_vals[current_best_idx]
        current_best_params = res.x_iters[current_best_idx]
        height, spacing = current_best_params
        print(f"[Iter {len(res.func_vals)}] Best objective so far: {current_best_val:.4f} at (height={height:.2f}, spacing={spacing:.2f})\n\n")




def objective_sk(params):
    height, spacing = params
    try:
        val = run_simulation(height, spacing, min_or_max)
    except Exception as e:
        print(f"Error at {params}: {e}")
        return 1e6
    return val  



def run_skopt():

    # Search space

    diameter = 5
    
    search_space = [
    Integer(diameter, 5*diameter, name='height'),
    Integer(diameter, 10*diameter, name='spacing')
    ]

    xi = 0.01 # Exploration parameter
    result = gp_minimize(
        func=objective_sk,
        dimensions=search_space,
        acq_func='EI',
        n_initial_points=10,
        n_calls=100,
        random_state=42,
        callback=[lambda res: print_best_so_far(res, min_or_max)],
        xi = xi 
    )
    height, spacing = result.x
    print("== skopt best ==")
    print(f"height={height:.2e}, spacing={spacing:.2e}")
    print(f"Max value={-result.fun:.6f}")


run_skopt()

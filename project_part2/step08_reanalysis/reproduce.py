"""Rebuild the Step 8 tables and figures from canonical local inputs."""
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
SCRIPTS = (
    "step8_models.py",
    "review_terms.py",
    "profiles/run_profiles.py",
    "boxcox/boxcox_sensitivity.py",
    "boxcox/check_sensitivity.py",
    "boxcox/plot_boxcox.py",
    "influence/run_influence.py",
    "diagnostics/plot_diagnostics.py",
    "plot_contrasts.py",
)


if __name__ == "__main__":
    for script in SCRIPTS:
        print(f"Running {script}", flush=True)
        subprocess.run([sys.executable, str(HERE / script)], cwd=HERE, check=True)

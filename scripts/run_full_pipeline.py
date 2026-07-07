"""
Full end-to-end pipeline runner.
Runs all phases sequentially from data prep through carbon estimation.

Usage:
    python scripts/run_full_pipeline.py --use_synthetic
    python scripts/run_full_pipeline.py --data_root data/raw/refores_tree
"""
import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.utils.logging_utils import get_logger
from src.utils.io_utils import save_json, ensure_dir

logger = get_logger(__name__, "experiments/logs/full_pipeline.log")

PHASES = [
    {
        "name": "Generate Synthetic Data",
        "script": "scripts/generate_synthetic_data.py",
        "args": ["--n_images", "50", "--n_trees", "500"],
        "required_for_synthetic": True,
    },
    {
        "name": "Phase 3: Vegetation Segmentation (U-Net)",
        "script": "scripts/train_vegetation_seg.py",
        # This full-pipeline run is a smoke test of orchestration, not a
        # model-quality benchmark (that evidence lives entirely in the
        # separate GKVK/ISPRS real-data pipeline). Use a small resolution so
        # it completes in reasonable time on CPU-only machines; the full
        # 512x512/200-sample config remains the script's own default for
        # standalone use.
        "args": ["--model", "unet", "--epochs", "3", "--use_synthetic",
                  "--synthetic_n_samples", "40", "--synthetic_image_size", "128"],
        "timeout": 600,
    },
    {
        "name": "Phase 6: Biomass Regression",
        "script": "scripts/train_biomass_regressor.py",
        "args": ["--use_synthetic"],
    },
    {
        "name": "Phase 7: Carbon Estimation",
        "script": "scripts/estimate_carbon.py",
        "args": ["--use_synthetic", "--n_mc_samples", "1000"],
    },
    {
        "name": "Phase 8: Validation",
        "script": "scripts/run_validation.py",
        "args": ["--use_synthetic", "--cv", "3"],
    },
]


def run_script(script: str, extra_args: list = None, timeout: int = 600) -> tuple:
    cmd = [sys.executable, script] + (extra_args or [])
    logger.info(f"Running: {' '.join(cmd)}")
    t0 = time.time()
    # Force UTF-8 for the child's own stdio: several scripts print Unicode
    # symbols (R², Δ, ±). When stdout is piped (as capture_output
    # does here), Python falls back to the OS ANSI codepage (cp1252 on
    # Windows), which cannot encode those characters and crashes the child
    # with UnicodeEncodeError. PYTHONIOENCODING forces UTF-8 regardless of the
    # console's active codepage.
    child_env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            cwd=str(Path(__file__).parent.parent),
            env=child_env,
        )
        elapsed = time.time() - t0
        if result.returncode == 0:
            return True, elapsed, result.stdout
        else:
            return False, elapsed, result.stderr
    except subprocess.TimeoutExpired:
        return False, timeout, f"Timed out after {timeout}s"
    except Exception as e:
        return False, 0, str(e)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--use_synthetic", action="store_true",
                        help="Use synthetic data (no real data required)")
    parser.add_argument("--data_root", default=None)
    parser.add_argument("--skip_detection", action="store_true",
                        help="Skip crown detection (requires GPU for reasonable speed)")
    parser.add_argument("--skip_classification", action="store_true")
    args = parser.parse_args()

    ensure_dir("experiments/logs")
    ensure_dir("outputs/reports")
    ensure_dir("outputs/models")

    pipeline_results = {}
    print("\n" + "=" * 60)
    print("  BIOMASS & CARBON ESTIMATION PIPELINE")
    print("=" * 60 + "\n")

    for phase in PHASES:
        name = phase["name"]
        script = phase["script"]
        phase_args = list(phase.get("args", []))

        if args.use_synthetic and "--use_synthetic" not in phase_args:
            if "generate" not in script:
                phase_args.append("--use_synthetic")

        print(f"> {name}")
        success, elapsed, output = run_script(script, phase_args, timeout=phase.get("timeout", 600))

        status = "[OK]" if success else "[FAIL]"
        print(f"  {status} {elapsed:.1f}s")
        if not success:
            print(f"  Error: {output[:500]}")
            logger.error(f"{name} FAILED:\n{output}")

        pipeline_results[name] = {
            "success": success,
            "elapsed_s": round(elapsed, 2),
            "output": output[:1000] if not success else "OK",
        }

    # Summary
    n_success = sum(1 for r in pipeline_results.values() if r["success"])
    n_total = len(pipeline_results)
    print("\n" + "=" * 60)
    print(f"  Pipeline complete: {n_success}/{n_total} phases succeeded")
    print("=" * 60)
    print("\nKey outputs:")
    print("  outputs/models/           — trained model weights")
    print("  outputs/maps/             — carbon density maps")
    print("  outputs/reports/          — JSON metric reports")
    print("  outputs/figures/          — plots and visualizations")
    print("\nTo launch the dashboard:")
    print("  streamlit run src/visualization/dashboard.py")

    save_json(pipeline_results, "outputs/reports/pipeline_run_summary.json")


if __name__ == "__main__":
    main()


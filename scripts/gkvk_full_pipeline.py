"""
One-shot orchestrator for the full GKVK real-data pipeline.

Stages:
  1. acquire  — Download sub-1m ESRI imagery (or Sentinel-2/Bhuvan)
  2. prepare  — Compute vegetation indices, tile for inference
  3. infer    — Segment crowns, classify species, estimate carbon
  4. report   — Print final summary, list all outputs

Usage:
  python scripts/gkvk_full_pipeline.py --area demo --source esri
  python scripts/gkvk_full_pipeline.py --area full --source esri --zoom 19
  python scripts/gkvk_full_pipeline.py --area demo --source sentinel2 --s2_user EMAIL --s2_pass PASS
"""

import argparse
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.utils.logging_utils import get_logger
from src.utils.io_utils import load_json

logger = get_logger(__name__)


def run(cmd: list, desc: str) -> int:
    logger.info(f"\n{'='*60}\n  {desc}\n{'='*60}")
    t0 = time.time()
    result = subprocess.run([sys.executable] + cmd, cwd=str(ROOT))
    elapsed = time.time() - t0
    if result.returncode != 0:
        logger.error(f"FAILED: {desc} (exit {result.returncode})")
        return result.returncode
    logger.info(f"  OK [{elapsed:.0f}s]: {desc}")
    return 0


def main():
    ap = argparse.ArgumentParser(description="GKVK full pipeline")
    ap.add_argument("--area",    choices=["demo", "full"], default="demo")
    ap.add_argument("--source",  choices=["esri", "sentinel2", "bhuvan"], default="esri")
    ap.add_argument("--zoom",    type=int, default=19, help="Tile zoom level (ESRI only)")
    ap.add_argument("--s2_user", default="")
    ap.add_argument("--s2_pass", default="")
    ap.add_argument("--bhuvan_key", default="")
    ap.add_argument("--skip_acquire", action="store_true", help="Skip download (tif already exists)")
    ap.add_argument("--config", default="configs/gkvk_config.yaml")
    args = ap.parse_args()

    t_start = time.time()
    print(f"""
╔══════════════════════════════════════════════════════════════╗
║   GKVK Bengaluru — Real-Data Biomass & Carbon Pipeline       ║
║   Source : {args.source:<10}  Area : {args.area:<6}  Zoom : {args.zoom:<4}              ║
╚══════════════════════════════════════════════════════════════╝
""")

    # Stage 1 – Acquire
    if not args.skip_acquire:
        acquire_cmd = [
            "scripts/acquire_gkvk_data.py",
            "--source", args.source,
            "--area",   args.area,
            "--zoom",   str(args.zoom),
            "--config", args.config,
        ]
        if args.s2_user:
            acquire_cmd += ["--s2_user", args.s2_user, "--s2_pass", args.s2_pass]
        if args.bhuvan_key:
            acquire_cmd += ["--bhuvan_key", args.bhuvan_key]
        rc = run(acquire_cmd, "Stage 1 — Acquire imagery")
        if rc != 0:
            sys.exit(rc)
    else:
        logger.info("Skipping acquisition (--skip_acquire)")

    # Stage 2 – Prepare
    rc = run(["scripts/prepare_gkvk_data.py", "--config", args.config], "Stage 2 — Preprocessing")
    if rc != 0:
        sys.exit(rc)

    # Stage 3 – Inference
    rc = run(["scripts/run_gkvk_inference.py", "--config", args.config], "Stage 3 — Inference")
    if rc != 0:
        sys.exit(rc)

    # Stage 4 – Final summary
    elapsed = time.time() - t_start
    rep_path = ROOT / "outputs" / "gkvk" / "reports" / "gkvk_carbon_report.json"
    if rep_path.exists():
        rep = load_json(rep_path)
        print(f"""
╔══════════════════════════════════════════════════════════════╗
║   GKVK BENGALURU — FINAL RESULTS                            ║
╠══════════════════════════════════════════════════════════════╣
║  Trees detected   : {rep.get('total_trees', 0):>8,}                              ║
║  Total AGB        : {rep.get('total_agb_Mg', 0):>8.1f}  Mg dry weight              ║
║  Total carbon     : {rep.get('total_carbon_MgC', 0):>8.2f}  MgC                        ║
║  CO2 equivalent   : {rep.get('total_co2e_Mg', 0):>8.2f}  Mg CO2e                    ║
║  Carbon density   : {rep.get('carbon_density_mean_MgC_ha', 0):>8.1f}  MgC/ha (mean)              ║
╠══════════════════════════════════════════════════════════════╣
║  Outputs:                                                    ║
║   outputs/gkvk/reports/gkvk_carbon_report.json              ║
║   outputs/gkvk/reports/gkvk_crowns.json                     ║
║   outputs/gkvk/maps/carbon_density_gkvk.npy                 ║
║   outputs/gkvk/figures/gkvk_results.png                     ║
║   outputs/gkvk/figures/gkvk_preprocessing_qa.png            ║
╠══════════════════════════════════════════════════════════════╣
║  Total time       : {int(elapsed):>8}  seconds                          ║
╚══════════════════════════════════════════════════════════════╝
""")
    else:
        logger.warning("Report not found; check inference logs for errors.")

    print("Pipeline complete.")


if __name__ == "__main__":
    main()

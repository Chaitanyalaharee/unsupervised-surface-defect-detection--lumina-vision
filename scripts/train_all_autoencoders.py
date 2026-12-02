"""Train Convolutional Autoencoder for all MVTec AD categories and run evaluation."""

from __future__ import annotations

import functools
import os
import sys
import time
from pathlib import Path

# Speed & cache optimization
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
os.environ["MPLCONFIGDIR"] = str(PROJECT_ROOT / ".cache" / "matplotlib")
os.environ["OMP_NUM_THREADS"] = "2"
os.environ["MKL_NUM_THREADS"] = "2"

print = functools.partial(print, flush=True)

import pandas as pd
import torch
torch.set_num_threads(2)

from src.evaluation.comparison import run_category_evaluation
from src.training.train_autoencoder import train_autoencoder
from src.utils.config import ALL_CATEGORIES, AUTOENCODER_ARTIFACTS_DIR, EXPERIMENT_RESULTS_DIR


def regenerate_summary():
    dfs = []
    for p in Path(EXPERIMENT_RESULTS_DIR).rglob("comparison_table.csv"):
        try:
            dfs.append(pd.read_csv(p))
        except Exception:
            pass
    if dfs:
        all_df = pd.concat(dfs, ignore_index=True)
        out_csv = Path(EXPERIMENT_RESULTS_DIR) / "all_categories_summary.csv"
        all_df.to_csv(out_csv, index=False)


def main():
    print("=" * 65)
    print(" INDUSTRIAL AI VISION 2.1 — CONVOLUTIONAL AUTOENCODER TRAINING ")
    print("=" * 65)
    
    categories = list(ALL_CATEGORIES)
    total_start = time.time()
    
    for idx, cat in enumerate(categories, 1):
        cat_dir = AUTOENCODER_ARTIFACTS_DIR / cat
        model_file = cat_dir / "best_model.pt"
        meta_file = cat_dir / "metadata.json"
        
        print(f"\n[{idx}/{len(categories)}] >>> Category: {cat.upper()} <<<")
        
        needs_eval = True
        comp_csv = EXPERIMENT_RESULTS_DIR / cat / "comparison_table.csv"
        if model_file.is_file() and meta_file.is_file():
            print(f"  [Already trained] Found existing weights in {cat_dir}")
            if comp_csv.is_file():
                try:
                    df = pd.read_csv(comp_csv)
                    if "Autoencoder" in df["Model"].values:
                        needs_eval = False
                        print(f"  [Already evaluated] Autoencoder metrics present in {comp_csv}")
                except Exception:
                    pass
        else:
            cat_start = time.time()
            print(f"  Starting Autoencoder training (epochs=10, patience=3, batch_size=32)...")
            res = train_autoencoder(
                category=cat,
                epochs=10,
                patience=3,
                batch_size=32,
                learning_rate=1e-3,
                base_channels=32,
                latent_channels=128,
            )
            print(f"  [Trained in {time.time() - cat_start:.1f}s] Best Val Loss: {res.get('training_params', {}).get('best_val_loss', 'N/A')}, Threshold: {res.get('threshold', 0.0):.6f}")

        if needs_eval:
            print(f"  Evaluating {cat} on official test set...")
            eval_start = time.time()
            try:
                run_category_evaluation(category=cat)
                print(f"  [Evaluation complete in {time.time() - eval_start:.1f}s]")
            except Exception as e:
                print(f"  [Evaluation warning for {cat}]: {e}")
            
        regenerate_summary()
        
    print("\n" + "=" * 65)
    print(f" ALL AUTOENCODER MODELS TRAINED & EVALUATED IN {time.time() - total_start:.1f}s ")
    print("=" * 65)


if __name__ == "__main__":
    main()

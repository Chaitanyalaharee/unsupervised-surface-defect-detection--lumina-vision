"""Train and evaluate PatchCore for remaining MVTec AD categories."""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path

os.environ["MPLCONFIGDIR"] = str(Path.cwd() / ".cache" / "matplotlib")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.evaluation.comparison import run_category_evaluation
from src.training.train_patchcore import train_patchcore

REMAINING_CATEGORIES = ["tile", "toothbrush", "transistor", "wood", "zipper"]


def main():
    print(f"Starting PatchCore training and evaluation for {len(REMAINING_CATEGORIES)} categories...")
    t0 = time.time()
    
    for i, cat in enumerate(REMAINING_CATEGORIES, 1):
        print(f"\n[{i}/{len(REMAINING_CATEGORIES)}] >>> Processing {cat.upper()} <<<")
        cat_start = time.time()
        
        mb_file = Path("artifacts/patchcore") / cat / "memory_bank.npy"
        meta_file = Path("artifacts/patchcore") / cat / "metadata.json"
        if mb_file.is_file() and meta_file.is_file():
            print(f"  [Found existing memory bank for {cat}]")
            import json
            train_res = json.loads(meta_file.read_text(encoding="utf-8"))
        else:
            print(f"  Building PatchCore memory bank for {cat}...")
            train_res = train_patchcore(
                category=cat,
                coreset_sampling_ratio=0.15,
                max_memory_patches=4000,
            )
        print(f"  [OK] Bank shape: {train_res.get('memory_bank_shape')}, Threshold: {train_res.get('threshold', 0.0):.6f}")
        
        print(f"  Running official test set evaluation for {cat}...")
        eval_res = run_category_evaluation(category=cat)
        print(f"  [OK] Evaluation finished in {time.time() - cat_start:.1f}s")
        
    print(f"\nAll remaining categories completed in {time.time() - t0:.1f}s!")


if __name__ == "__main__":
    main()

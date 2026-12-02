"""Generate the 5 reproducible Jupyter/Colab notebooks for INDUSTRIAL AI VISION."""

from __future__ import annotations

from pathlib import Path
import sys
from typing import List, Tuple

PROJECT_ROOT_PATH = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT_PATH) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT_PATH))

import nbformat as nbf

from src.utils.config import PROJECT_ROOT


def _make_nb(cells: List[Tuple[str, str]]) -> nbf.NotebookNode:
    nb = nbf.v4.new_notebook()
    nb["cells"] = [
        nbf.v4.new_markdown_cell(text) if kind == "md" else nbf.v4.new_code_cell(text)
        for kind, text in cells
    ]
    return nb


_COLAB_ROOT_FIX = (
    "import sys\nfrom pathlib import Path\n"
    "_cwd = Path.cwd()\n"
    "PROJECT_ROOT = _cwd if (_cwd / 'src').is_dir() else _cwd.parent\n"
    "if str(PROJECT_ROOT) not in sys.path:\n"
    "    sys.path.insert(0, str(PROJECT_ROOT))\n\n"
)


def build_all_notebooks(out_dir: Path | None = None) -> List[Path]:
    nb_dir = out_dir or (PROJECT_ROOT / "notebooks")
    nb_dir.mkdir(parents=True, exist_ok=True)

    notebooks = {
        "01_dataset_exploration.ipynb": [
            ("md", "# 01 — MVTec AD Dataset Exploration\nExplore category counts, defect subclasses, ground-truth masks, and integrity checks."),
            ("code", _COLAB_ROOT_FIX + "from src.data.dataset_loader import MVTecDatasetManager, create_category_sample_grid\nfrom src.utils.config import DATASET_ROOT, REPORTS_DIR\n\nmgr = MVTecDatasetManager(DATASET_ROOT)\ndf = mgr.get_all_statistics(verify_images=True)\ndf"),
            ("code", "available = mgr.discover_available_categories()\nprint('Available categories:', available)\nif available:\n    out_img = create_category_sample_grid(mgr, available[0], REPORTS_DIR / f'{available[0]}_samples.png')\n    print('Saved sample grid to:', out_img)"),
        ],
        "02_preprocessing.ipynb": [
            ("md", "# 02 — Image Preprocessing & Category-Aware Augmentation\nInspect deterministic resizing, tensor normalization, and geometry-safe training augmentations."),
            ("code", _COLAB_ROOT_FIX + "from src.data.dataset_loader import MVTecDatasetManager\nfrom src.data.preprocessing import ImagePreprocessor\nfrom src.data.augmentation import save_augmentation_comparison\nfrom src.utils.config import DATASET_ROOT, REPORTS_DIR\n\nmgr = MVTecDatasetManager(DATASET_ROOT)\navail = mgr.discover_available_categories()\nif avail:\n    cat = avail[0]\n    train_recs, val_recs = mgr.get_train_val_split(cat, val_ratio=0.15, seed=42)\n    out = save_augmentation_comparison(train_recs[0].image_path, cat, REPORTS_DIR / f'{cat}_aug_comparison.png')\n    print('Saved augmentation comparison:', out)"),
        ],
        "03_autoencoder_training.ipynb": [
            ("md", "# 03 — Convolutional Autoencoder Training (Local CPU or Google Colab GPU)\nTrains strictly on normal images and calibrates threshold on normal validation samples."),
            ("code", "# Optional Google Colab setup:\n# !pip install -r requirements.txt\n" + _COLAB_ROOT_FIX + "import torch\nfrom src.training.train_autoencoder import train_autoencoder\n\nprint('CUDA available:', torch.cuda.is_available())\nCATEGORY = 'bottle'\nEPOCHS = 30 if torch.cuda.is_available() else 12\nmeta = train_autoencoder(category=CATEGORY, epochs=EPOCHS, batch_size=16, image_size=256 if torch.cuda.is_available() else 128)\nmeta"),
        ],
        "04_patchcore_training.ipynb": [
            ("md", "# 04 — PatchCore Memory-Bank Construction (ResNet18 + Coreset)\nBuilds normal patch memory bank and calibrates validation threshold."),
            ("code", _COLAB_ROOT_FIX + "from src.training.train_patchcore import train_patchcore\n\nCATEGORY = 'bottle'\nmeta = train_patchcore(category=CATEGORY, backbone_name='resnet18', image_size=256, coreset_sampling_ratio=0.15)\nmeta"),
        ],
        "05_model_evaluation.ipynb": [
            ("md", "# 05 — Quantitative Evaluation & Model Comparison\nEvaluates Autoencoder and PatchCore on the identical MVTec AD test split."),
            ("code", _COLAB_ROOT_FIX + "import pandas as pd\nfrom src.evaluation.comparison import run_category_evaluation\n\nCATEGORY = 'bottle'\nsummary = run_category_evaluation(category=CATEGORY)\npd.read_csv(summary['comparison_csv'])"),
        ],
    }

    written: List[Path] = []
    for filename, cells in notebooks.items():
        path = nb_dir / filename
        nbf.write(_make_nb(cells), path)
        written.append(path)
    return written


if __name__ == "__main__":
    paths = build_all_notebooks()
    for p in paths:
        print("Created:", p)

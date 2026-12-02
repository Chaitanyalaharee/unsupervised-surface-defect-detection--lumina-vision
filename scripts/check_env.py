"""Environment inspection script for INDUSTRIAL AI VISION."""

from __future__ import annotations

import importlib
import platform
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.utils.config import ensure_project_dirs


def check_package(name: str) -> str:
    """Return package version or MISSING."""
    try:
        mod = importlib.import_module(name)
        return getattr(mod, "__version__", "installed")
    except ImportError:
        return "MISSING"


def main() -> int:
    ensure_project_dirs()
    print(f"Python: {sys.version.split()[0]} ({platform.platform()})")
    packages = [
        "torch",
        "torchvision",
        "numpy",
        "cv2",
        "PIL",
        "pandas",
        "sklearn",
        "scipy",
        "matplotlib",
        "plotly",
        "streamlit",
        "fpdf",
        "pptx",
        "pytest",
        "faiss",
    ]
    for pkg in packages:
        print(f"  {pkg:14s}: {check_package(pkg)}")

    try:
        import torch

        print(f"CUDA available: {torch.cuda.is_available()}")
        if torch.cuda.is_available():
            print(f"CUDA device: {torch.cuda.get_device_name(0)}")
        else:
            print("Execution mode: CPU (local inference & CPU-compatible training)")
    except ImportError:
        print("PyTorch is not installed yet.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

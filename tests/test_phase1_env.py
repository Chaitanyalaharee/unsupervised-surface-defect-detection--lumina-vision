"""Phase 1 tests: environment configuration, directory initialization, and seeding."""

from pathlib import Path

from src.utils.config import (
    ALL_CATEGORIES,
    OBJECT_CATEGORIES,
    TEXTURE_CATEGORIES,
    CATEGORY_AUGMENTATION_POLICY,
    ensure_project_dirs,
    DATASET_ROOT,
    ARTIFACTS_DIR,
    REPORTS_DIR,
)
from src.utils.logger import get_logger
from src.utils.seed import set_global_seed


def test_mvtec_categories_complete() -> None:
    assert len(OBJECT_CATEGORIES) == 10
    assert len(TEXTURE_CATEGORIES) == 5
    assert len(ALL_CATEGORIES) == 15
    assert set(ALL_CATEGORIES) == set(CATEGORY_AUGMENTATION_POLICY.keys())


def test_ensure_project_dirs() -> None:
    ensure_project_dirs()
    assert Path(DATASET_ROOT).exists()
    assert Path(ARTIFACTS_DIR).exists()
    assert Path(REPORTS_DIR).exists()


def test_seed_and_logger() -> None:
    set_global_seed(42)
    logger = get_logger("test_phase1")
    assert logger.name == "test_phase1"

"""Deterministic image loading, validation, resizing, normalization, and PyTorch Dataset."""

from __future__ import annotations

import io
from pathlib import Path
from typing import Any, BinaryIO, Dict, List, Optional, Sequence, Tuple, Union

import numpy as np
import torch
from PIL import Image, ImageOps
from torch.utils.data import Dataset
from torchvision import transforms

from src.data.dataset_loader import SampleRecord
from src.utils.config import (
    DEFAULT_IMAGE_SIZE,
    IMAGENET_MEAN,
    IMAGENET_STD,
    MAX_UPLOAD_SIZE_BYTES,
    SUPPORTED_IMAGE_EXTENSIONS,
)


from src.data.image_validation import ImageValidationError, validate_and_load_image


class ImagePreprocessor:
    """Reusable deterministic preprocessing pipeline for model training and inference."""

    def __init__(self, image_size: int = DEFAULT_IMAGE_SIZE, normalization: str = "unit") -> None:
        if image_size < 32:
            raise ValueError("image_size must be at least 32.")
        if normalization not in {"unit", "imagenet"}:
            raise ValueError("normalization must be 'unit' or 'imagenet'.")

        self.image_size = image_size
        self.normalization = normalization

        steps: List[Any] = [
            transforms.Resize((image_size, image_size), interpolation=transforms.InterpolationMode.BILINEAR),
            transforms.ToTensor(),
        ]
        if normalization == "imagenet":
            steps.append(transforms.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD))
        self.transform = transforms.Compose(steps)

    def preprocess_pil(self, img: Image.Image) -> torch.Tensor:
        """Convert a PIL image into a normalized (3, H, W) float32 tensor."""
        rgb = img.convert("RGB")
        return self.transform(rgb)

    def preprocess_path(self, path: Path | str) -> torch.Tensor:
        """Load, validate, and preprocess an image path."""
        img = validate_and_load_image(path)
        return self.preprocess_pil(img)

    def prepare_batch(self, images: Sequence[Image.Image]) -> torch.Tensor:
        """Preprocess and stack a sequence of PIL images into (B, 3, H, W)."""
        if not images:
            raise ValueError("Cannot prepare a batch from an empty image sequence.")
        return torch.stack([self.preprocess_pil(img) for img in images], dim=0)

    def preprocess_mask(self, mask_path: Optional[Path]) -> np.ndarray:
        """Load and resize a ground-truth mask to binary (H, W) uint8 array."""
        if mask_path is None or not mask_path.is_file():
            return np.zeros((self.image_size, self.image_size), dtype=np.uint8)
        with Image.open(mask_path) as mask_img:
            resized = mask_img.convert("L").resize(
                (self.image_size, self.image_size),
                resample=Image.Resampling.NEAREST,
            )
            arr = np.asarray(resized, dtype=np.uint8)
        return (arr > 127).astype(np.uint8)

    def tensor_to_uint8(self, tensor: torch.Tensor) -> np.ndarray:
        """Convert a (3, H, W) or (1, 3, H, W) tensor back to an RGB uint8 (H, W, 3) array."""
        t = tensor.detach().cpu()
        if t.ndim == 4:
            t = t[0]
        if t.ndim != 3 or t.shape[0] != 3:
            raise ValueError(f"Expected tensor shape (3, H, W), got {tuple(t.shape)}")

        if self.normalization == "imagenet":
            mean = torch.tensor(IMAGENET_MEAN, dtype=t.dtype).view(3, 1, 1)
            std = torch.tensor(IMAGENET_STD, dtype=t.dtype).view(3, 1, 1)
            t = t * std + mean

        t = torch.clamp(t, 0.0, 1.0)
        arr = (t.permute(1, 2, 0).numpy() * 255.0).round().astype(np.uint8)
        return arr


class MVTecTorchDataset(Dataset):
    """PyTorch Dataset wrapping MVTec AD SampleRecord entries."""

    def __init__(
        self,
        records: Sequence[SampleRecord],
        preprocessor: ImagePreprocessor,
        augmentor: Optional[Any] = None,
        cache_images: bool = False,
    ) -> None:
        self.records = list(records)
        self.preprocessor = preprocessor
        self.augmentor = augmentor
        self.cache_images = cache_images
        self._image_cache: Dict[int, Image.Image] = {}

    def __len__(self) -> int:
        return len(self.records)

    def __getitem__(self, index: int) -> Dict[str, Any]:
        rec = self.records[index]
        if self.cache_images and index in self._image_cache:
            img = self._image_cache[index].copy()
        else:
            img = validate_and_load_image(rec.image_path)
            if self.cache_images:
                # Pre-resize down to max(preprocessor.image_size * 2, 256) in cache to save RAM & I/O
                max_side = max(self.preprocessor.image_size * 2, 256)
                if max(img.size) > max_side:
                    img = img.resize((max_side, max_side), resample=Image.Resampling.BILINEAR)
                self._image_cache[index] = img.copy()

        # Apply augmentation strictly when an augmentor is supplied (training only).
        if self.augmentor is not None:
            img = self.augmentor(img)

        tensor = self.preprocessor.preprocess_pil(img)
        mask = self.preprocessor.preprocess_mask(rec.mask_path)
        return {
            "image": tensor,
            "label": int(rec.label),
            "mask": torch.from_numpy(mask).to(torch.uint8),
            "defect_type": rec.defect_type,
            "image_path": str(rec.image_path),
            "category": rec.category,
        }

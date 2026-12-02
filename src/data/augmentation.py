"""Category-aware data augmentation that preserves industrial defect semantics."""

from __future__ import annotations

from pathlib import Path
from typing import List, Optional, Tuple

import numpy as np
from PIL import Image
from torchvision import transforms
from torchvision.transforms import functional as TF

from src.data.preprocessing import validate_and_load_image
from src.utils.config import AugmentationPolicy, CATEGORY_AUGMENTATION_POLICY


def _estimate_border_fill(image: Image.Image) -> Tuple[int, int, int]:
    """Estimate background fill color from image border pixels to avoid black rotation corners."""
    arr = np.asarray(image)
    top = arr[0, :, :]
    bottom = arr[-1, :, :]
    left = arr[:, 0, :]
    right = arr[:, -1, :]
    border = np.concatenate([top, bottom, left, right], axis=0)
    med = np.median(border, axis=0).astype(int)
    return (int(med[0]), int(med[1]), int(med[2]))


class CategoryAwareAugmentor:
    """Applies geometry- and texture-safe augmentations for training images only."""

    def __init__(self, category: str, enabled: bool = True) -> None:
        self.category = category
        self.enabled = enabled
        self.policy: AugmentationPolicy = CATEGORY_AUGMENTATION_POLICY.get(
            category,
            AugmentationPolicy(
                allow_horizontal_flip=False,
                allow_vertical_flip=False,
                max_rotation_degrees=3.0,
                allow_translation=False,
                max_translate_fraction=0.0,
                allow_zoom=False,
                zoom_range=(1.0, 1.0),
                brightness_jitter=0.05,
                contrast_jitter=0.05,
                rationale="Default conservative policy for custom categories.",
            ),
        )

    def __call__(self, image: Image.Image) -> Image.Image:
        if not self.enabled:
            return image

        img = image
        if self.policy.allow_horizontal_flip and float(np.random.random()) < 0.5:
            img = TF.hflip(img)
        if self.policy.allow_vertical_flip and float(np.random.random()) < 0.5:
            img = TF.vflip(img)

        translate = (
            (self.policy.max_translate_fraction, self.policy.max_translate_fraction)
            if self.policy.allow_translation and self.policy.max_translate_fraction > 0
            else None
        )
        scale = self.policy.zoom_range if self.policy.allow_zoom else None
        if self.policy.max_rotation_degrees > 0 or translate is not None or scale is not None:
            angle, translations, scale_val, shear = transforms.RandomAffine.get_params(
                degrees=(-self.policy.max_rotation_degrees, self.policy.max_rotation_degrees),
                translate=translate,
                scale_ranges=scale,
                shears=None,
                img_size=(img.width, img.height),
            )
            fill_rgb = _estimate_border_fill(img)
            img = TF.affine(
                img,
                angle=angle,
                translate=translations,
                scale=scale_val,
                shear=shear,
                interpolation=transforms.InterpolationMode.BILINEAR,
                fill=fill_rgb,
            )

        if self.policy.brightness_jitter > 0 or self.policy.contrast_jitter > 0:
            jitter = transforms.ColorJitter(
                brightness=self.policy.brightness_jitter,
                contrast=self.policy.contrast_jitter,
            )
            img = jitter(img)

        return img


def save_augmentation_comparison(
    image_path: Path | str,
    category: str,
    output_path: Path | str,
    num_variants: int = 4,
    seed: Optional[int] = 42,
) -> Path:
    """Save side-by-side visualization of an original image and augmented training variants."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import torch

    if seed is not None:
        torch.manual_seed(seed)
        np.random.seed(seed)

    original = validate_and_load_image(image_path)
    augmentor = CategoryAwareAugmentor(category=category, enabled=True)

    cols = 1 + num_variants
    fig, axes = plt.subplots(1, cols, figsize=(3.4 * cols, 3.8))
    axes[0].imshow(np.asarray(original))
    axes[0].set_title("Original (Untouched)", fontsize=10, fontweight="bold")
    axes[0].axis("off")

    for i in range(num_variants):
        aug_img = augmentor(original)
        axes[i + 1].imshow(np.asarray(aug_img))
        axes[i + 1].set_title(f"Augmented #{i + 1}", fontsize=10)
        axes[i + 1].axis("off")

    fig.suptitle(
        f"Category '{category}' Augmentation Policy\n{augmentor.policy.rationale}",
        fontsize=10,
    )
    fig.tight_layout()
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return out

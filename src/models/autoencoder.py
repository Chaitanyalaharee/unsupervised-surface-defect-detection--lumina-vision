"""PyTorch Convolutional Autoencoder for unsupervised industrial anomaly detection."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Dict, Tuple

import torch
import torch.nn as nn
import torch.nn.functional as F


@dataclass
class AutoencoderConfig:
    """Serializable configuration for ConvolutionalAutoencoder."""

    category: str = "bottle"
    image_size: int = 256
    in_channels: int = 3
    base_channels: int = 32
    latent_channels: int = 128
    loss_type: str = "mse_l1"  # "mse" | "mse_l1"
    score_top_k_fraction: float = 0.01  # Top 1% pixel error for image-level score

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AutoencoderConfig":
        valid_fields = {f for f in cls.__dataclass_fields__}
        filtered = {k: v for k, v in data.items() if k in valid_fields}
        return cls(**filtered)


class _EncoderBlock(nn.Module):
    def __init__(self, in_ch: int, out_ch: int) -> None:
        super().__init__()
        self.block = nn.Sequential(
            nn.Conv2d(in_ch, out_ch, kernel_size=4, stride=2, padding=1, bias=False),
            nn.BatchNorm2d(out_ch),
            nn.LeakyReLU(0.2, inplace=True),
            nn.Conv2d(out_ch, out_ch, kernel_size=3, stride=1, padding=1, bias=False),
            nn.BatchNorm2d(out_ch),
            nn.LeakyReLU(0.2, inplace=True),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.block(x)


class _DecoderBlock(nn.Module):
    """Bilinear upsampling + 3x3 convolutions to avoid transposed-conv checkerboard artifacts."""

    def __init__(self, in_ch: int, out_ch: int) -> None:
        super().__init__()
        self.block = nn.Sequential(
            nn.Upsample(scale_factor=2, mode="bilinear", align_corners=False),
            nn.Conv2d(in_ch, out_ch, kernel_size=3, stride=1, padding=1, bias=False),
            nn.BatchNorm2d(out_ch),
            nn.LeakyReLU(0.2, inplace=True),
            nn.Conv2d(out_ch, out_ch, kernel_size=3, stride=1, padding=1, bias=False),
            nn.BatchNorm2d(out_ch),
            nn.LeakyReLU(0.2, inplace=True),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.block(x)


class ConvolutionalAutoencoder(nn.Module):
    """Symmetric 5-stage Convolutional Autoencoder with spatial latent bottleneck."""

    def __init__(self, config: AutoencoderConfig | None = None) -> None:
        super().__init__()
        self.config = config or AutoencoderConfig()
        c = self.config.base_channels
        z = self.config.latent_channels

        # 256 -> 128 -> 64 -> 32 -> 16 -> 8
        self.encoder = nn.Sequential(
            _EncoderBlock(self.config.in_channels, c),
            _EncoderBlock(c, c * 2),
            _EncoderBlock(c * 2, c * 4),
            _EncoderBlock(c * 4, c * 8),
            _EncoderBlock(c * 8, z),
        )

        # Bottleneck refinement
        self.bottleneck = nn.Sequential(
            nn.Conv2d(z, z, kernel_size=3, stride=1, padding=1, bias=False),
            nn.BatchNorm2d(z),
            nn.LeakyReLU(0.2, inplace=True),
        )

        # 8 -> 16 -> 32 -> 64 -> 128 -> 256
        self.decoder = nn.Sequential(
            _DecoderBlock(z, c * 8),
            _DecoderBlock(c * 8, c * 4),
            _DecoderBlock(c * 4, c * 2),
            _DecoderBlock(c * 2, c),
            nn.Upsample(scale_factor=2, mode="bilinear", align_corners=False),
            nn.Conv2d(c, c, kernel_size=3, stride=1, padding=1, bias=False),
            nn.BatchNorm2d(c),
            nn.LeakyReLU(0.2, inplace=True),
            nn.Conv2d(c, self.config.in_channels, kernel_size=3, stride=1, padding=1),
            nn.Sigmoid(),
        )

    def encode(self, x: torch.Tensor) -> torch.Tensor:
        return self.bottleneck(self.encoder(x))

    def decode(self, z: torch.Tensor) -> torch.Tensor:
        return self.decoder(z)

    def forward(self, x: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor]:
        latent = self.encode(x)
        recon = self.decode(latent)
        if recon.shape[-2:] != x.shape[-2:]:
            recon = F.interpolate(recon, size=x.shape[-2:], mode="bilinear", align_corners=False)
        return recon, latent


def compute_reconstruction_loss(
    inputs: torch.Tensor,
    reconstructions: torch.Tensor,
    loss_type: str = "mse_l1",
) -> torch.Tensor:
    """Compute reconstruction loss between original and reconstructed tensors in [0, 1]."""
    mse = F.mse_loss(reconstructions, inputs)
    if loss_type == "mse":
        return mse
    if loss_type == "mse_l1":
        l1 = F.l1_loss(reconstructions, inputs)
        return 0.7 * mse + 0.3 * l1
    raise ValueError(f"Unsupported loss_type: {loss_type}")


def compute_pixel_error_map(
    inputs: torch.Tensor,
    reconstructions: torch.Tensor,
) -> torch.Tensor:
    """Return raw per-pixel reconstruction error map of shape (B, H, W)."""
    sq_err = (inputs - reconstructions).pow(2).mean(dim=1)
    abs_err = (inputs - reconstructions).abs().mean(dim=1)
    return 0.7 * sq_err + 0.3 * abs_err

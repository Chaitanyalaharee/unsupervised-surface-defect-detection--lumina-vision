"""Multi-scale pretrained CNN feature extraction for PatchCore-style anomaly detection."""

from __future__ import annotations

from typing import Dict, List, Sequence, Tuple

import torch
import torch.nn as nn
import torch.nn.functional as F
from torchvision import models


class MultiScaleFeatureExtractor(nn.Module):
    """Extract locally aware multi-scale patch embeddings from a frozen pretrained CNN backbone."""

    def __init__(
        self,
        backbone_name: str = "resnet18",
        layers: Sequence[str] = ("layer2", "layer3"),
        pretrained: bool = True,
        patch_pool_size: int = 3,
    ) -> None:
        super().__init__()
        self.backbone_name = backbone_name
        self.layers = tuple(layers)
        self.patch_pool_size = patch_pool_size
        self._features: Dict[str, torch.Tensor] = {}

        if backbone_name == "resnet18":
            weights = models.ResNet18_Weights.DEFAULT if pretrained else None
            self.backbone = models.resnet18(weights=weights)
        elif backbone_name == "resnet34":
            weights = models.ResNet34_Weights.DEFAULT if pretrained else None
            self.backbone = models.resnet34(weights=weights)
        elif backbone_name == "wide_resnet50_2":
            weights = models.Wide_ResNet50_2_Weights.DEFAULT if pretrained else None
            self.backbone = models.wide_resnet50_2(weights=weights)
        else:
            raise ValueError(f"Unsupported backbone '{backbone_name}'. Choose resnet18, resnet34, or wide_resnet50_2.")

        self.backbone.eval()
        for param in self.backbone.parameters():
            param.requires_grad = False

        self._hooks = []
        modules_dict = dict(self.backbone.named_modules())
        for layer_name in self.layers:
            if layer_name not in modules_dict:
                raise ValueError(f"Layer '{layer_name}' not found in backbone '{backbone_name}'.")
            hook = modules_dict[layer_name].register_forward_hook(self._make_hook(layer_name))
            self._hooks.append(hook)

        if patch_pool_size > 1:
            pad = patch_pool_size // 2
            self.local_pool = nn.AvgPool2d(kernel_size=patch_pool_size, stride=1, padding=pad)
        else:
            self.local_pool = nn.Identity()

    def _make_hook(self, name: str):
        def _hook(_module: nn.Module, _inputs: Tuple[torch.Tensor, ...], output: torch.Tensor) -> None:
            self._features[name] = output

        return _hook

    @torch.no_grad()
    def forward(self, x: torch.Tensor) -> Tuple[torch.Tensor, Tuple[int, int]]:
        """Return patch embeddings (B, N_patches, C_total) and spatial feature grid (H_f, W_f)."""
        self.backbone.eval()
        self._features.clear()
        _ = self.backbone(x)

        collected: List[torch.Tensor] = [self._features[name] for name in self.layers]
        # Align all feature maps to the highest spatial resolution among selected layers
        target_h, target_w = collected[0].shape[-2:]
        aligned: List[torch.Tensor] = []
        for feat in collected:
            pooled = self.local_pool(feat)
            if pooled.shape[-2:] != (target_h, target_w):
                pooled = F.interpolate(pooled, size=(target_h, target_w), mode="bilinear", align_corners=False)
            aligned.append(pooled)

        merged = torch.cat(aligned, dim=1)  # (B, C_total, H_f, W_f)
        b, c, h, w = merged.shape
        patches = merged.permute(0, 2, 3, 1).reshape(b, h * w, c)
        patches = F.normalize(patches, p=2, dim=-1)
        return patches, (h, w)

    def remove_hooks(self) -> None:
        for h in self._hooks:
            h.remove()
        self._hooks.clear()

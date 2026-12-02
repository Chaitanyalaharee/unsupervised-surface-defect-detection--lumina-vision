"""PatchCore-style memory-bank anomaly detector with FAISS / PyTorch nearest-neighbor search."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import torch
import torch.nn.functional as F

from src.models.feature_extractor import MultiScaleFeatureExtractor

try:
    import faiss  # type: ignore

    HAS_FAISS = True
except ImportError:
    faiss = None
    HAS_FAISS = False


@dataclass
class PatchCoreConfig:
    """Configuration for PatchCore-style feature memory bank."""

    category: str = "bottle"
    backbone_name: str = "resnet18"
    pretrained_backbone: bool = True
    layers: Tuple[str, ...] = ("layer2", "layer3")
    image_size: int = 256
    coreset_sampling_ratio: float = 0.15
    max_memory_patches: int = 4000
    coreset_proj_dim: int = 128
    num_neighbors: int = 3
    score_top_k_fraction: float = 0.01

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        data["layers"] = list(self.layers)
        return data

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PatchCoreConfig":
        valid_fields = {f for f in cls.__dataclass_fields__}
        filtered = {k: v for k, v in data.items() if k in valid_fields}
        if "layers" in filtered:
            filtered["layers"] = tuple(filtered["layers"])
        return cls(**filtered)


def greedy_coreset_subsampling(
    features: np.ndarray,
    target_count: int,
    proj_dim: int = 128,
    seed: int = 42,
) -> np.ndarray:
    """Select a diverse coreset using greedy k-center approximation on random-projected features."""
    n_total, dim = features.shape
    if target_count >= n_total or target_count <= 0:
        return np.arange(n_total, dtype=np.int64)

    rng = np.random.default_rng(seed)
    if dim > proj_dim:
        proj = rng.normal(0.0, 1.0 / np.sqrt(proj_dim), size=(dim, proj_dim)).astype(np.float32)
        projected = features @ proj
    else:
        projected = features.astype(np.float32)

    # Pre-cap candidate pool so greedy k-center runs quickly on CPU
    max_pool = max(target_count * 3, 15000)
    if n_total > max_pool:
        pool_indices = rng.choice(n_total, size=max_pool, replace=False)
        projected_pool = projected[pool_indices]
    else:
        pool_indices = np.arange(n_total, dtype=np.int64)
        projected_pool = projected

    n_pool = projected_pool.shape[0]
    pool_sq_norms = np.sum(projected_pool ** 2, axis=1)
    first_idx = int(rng.integers(0, n_pool))
    selected_local: List[int] = [first_idx]
    min_dists = np.maximum(
        pool_sq_norms + pool_sq_norms[first_idx] - 2.0 * (projected_pool @ projected_pool[first_idx]),
        0.0,
    )

    for _ in range(1, min(target_count, n_pool)):
        next_idx = int(np.argmax(min_dists))
        selected_local.append(next_idx)
        dist_to_new = np.maximum(
            pool_sq_norms + pool_sq_norms[next_idx] - 2.0 * (projected_pool @ projected_pool[next_idx]),
            0.0,
        )
        min_dists = np.minimum(min_dists, dist_to_new)

    return pool_indices[np.array(selected_local, dtype=np.int64)]


class PatchCoreDetector:
    """Genuine PatchCore-style normal feature memory bank and nearest-neighbor detector."""

    def __init__(
        self,
        config: PatchCoreConfig | None = None,
        pretrained: bool = True,
        device: Optional[torch.device] = None,
        extractor: Optional[MultiScaleFeatureExtractor] = None,
    ) -> None:
        self.config = config or PatchCoreConfig()
        self.device = device or torch.device("cuda" if torch.cuda.is_available() else "cpu")
        if extractor is not None:
            self.extractor = extractor
        else:
            self.extractor = MultiScaleFeatureExtractor(
                backbone_name=self.config.backbone_name,
                layers=self.config.layers,
                pretrained=pretrained,
            ).to(self.device)
        self.memory_bank: Optional[np.ndarray] = None  # (M, C) float32
        self._memory_tensor: Optional[torch.Tensor] = None
        self._faiss_index: Any = None
        self.threshold: Optional[float] = None
        self.val_score_stats: Dict[str, float] = {}
        self.search_backend: str = "faiss" if HAS_FAISS else "torch_cdist"

    def _build_search_index(self) -> None:
        if self.memory_bank is None or len(self.memory_bank) == 0:
            raise ValueError("Memory bank is empty.")
        bank = np.ascontiguousarray(self.memory_bank.astype(np.float32))
        self.memory_bank = bank
        if HAS_FAISS:
            index = faiss.IndexFlatL2(bank.shape[1])
            index.add(bank)
            self._faiss_index = index
            self._memory_tensor = None
            self.search_backend = "faiss"
        else:
            self._faiss_index = None
            self._memory_tensor = torch.from_numpy(bank).to(self.device)
            self.search_backend = "torch_cdist"

    @torch.no_grad()
    def fit(self, dataloader: torch.utils.data.DataLoader, seed: int = 42) -> Dict[str, Any]:
        """Extract patch features from normal training images only and build coreset memory bank."""
        all_patches: List[np.ndarray] = []
        total_images = 0

        for batch in dataloader:
            images = batch["image"].to(self.device)
            labels = batch.get("label")
            if labels is not None and torch.any(labels != 0):
                raise ValueError("PatchCore memory bank must be built from normal images only (label == 0).")
            patches, _ = self.extractor(images)
            all_patches.append(patches.reshape(-1, patches.shape[-1]).cpu().numpy().astype(np.float32))
            total_images += images.shape[0]

        if not all_patches:
            raise ValueError("No training images provided to PatchCoreDetector.fit().")

        full_bank = np.concatenate(all_patches, axis=0)
        n_total = full_bank.shape[0]
        target_count = min(
            self.config.max_memory_patches,
            max(64, int(round(n_total * self.config.coreset_sampling_ratio))),
        )
        if target_count < n_total:
            selected_idx = greedy_coreset_subsampling(
                full_bank,
                target_count=target_count,
                proj_dim=self.config.coreset_proj_dim,
                seed=seed,
            )
            self.memory_bank = full_bank[selected_idx]
        else:
            self.memory_bank = full_bank

        self._build_search_index()
        return {
            "total_images": total_images,
            "raw_patches": int(n_total),
            "memory_bank_patches": int(self.memory_bank.shape[0]),
            "feature_dim": int(self.memory_bank.shape[1]),
            "search_backend": self.search_backend,
        }

    def _nearest_neighbor_distances(self, query_patches: np.ndarray, k: int = 1) -> np.ndarray:
        """Return sorted L2 distances (N, k) between query patches and memory bank."""
        if self.memory_bank is None:
            raise RuntimeError("Memory bank has not been fitted or loaded.")

        q = np.ascontiguousarray(query_patches.astype(np.float32))
        k_eff = min(max(1, k), self.memory_bank.shape[0])

        if self._faiss_index is not None:
            sq_dists, _ = self._faiss_index.search(q, k_eff)
            return np.sqrt(np.maximum(sq_dists, 0.0))

        assert self._memory_tensor is not None
        q_t = torch.from_numpy(q).to(self.device)
        # Process in chunks to keep memory bounded
        dists_chunks: List[torch.Tensor] = []
        chunk_size = 2048
        for start in range(0, q_t.shape[0], chunk_size):
            end = min(start + chunk_size, q_t.shape[0])
            d = torch.cdist(q_t[start:end], self._memory_tensor, p=2.0)
            topk_d, _ = torch.topk(d, k=k_eff, dim=1, largest=False)
            dists_chunks.append(topk_d.cpu())
        return torch.cat(dists_chunks, dim=0).numpy()

    @torch.no_grad()
    def predict_batch(self, images: torch.Tensor) -> Tuple[np.ndarray, np.ndarray]:
        """Predict raw spatial anomaly maps (B, H, W) and image-level anomaly scores (B,)."""
        if self.memory_bank is None:
            raise RuntimeError("PatchCore memory bank is not loaded.")

        images = images.to(self.device)
        batch_size, _, img_h, img_w = images.shape
        patches, (h_f, w_f) = self.extractor(images)  # (B, H_f*W_f, C)

        flat_patches = patches.reshape(-1, patches.shape[-1]).cpu().numpy()
        nn_dists = self._nearest_neighbor_distances(flat_patches, k=self.config.num_neighbors)

        # Primary anomaly score per patch is distance to 1st nearest neighbor;
        # smooth slightly across k neighbors if k > 1 for noise robustness.
        patch_scores = nn_dists[:, 0] if nn_dists.shape[1] == 1 else (0.7 * nn_dists[:, 0] + 0.3 * nn_dists.mean(axis=1))
        patch_grid = torch.from_numpy(patch_scores.reshape(batch_size, 1, h_f, w_f)).float()
        upsampled = F.interpolate(patch_grid, size=(img_h, img_w), mode="bilinear", align_corners=False)
        raw_maps = upsampled.squeeze(1).numpy()  # (B, H, W)

        # Image score: top-k% mean of patch grid distances (robust to single noisy patch while sensitive to small defects)
        patch_reshaped = patch_scores.reshape(batch_size, h_f * w_f)
        k_top = max(1, int(round(h_f * w_f * self.config.score_top_k_fraction)))
        sorted_scores = np.sort(patch_reshaped, axis=1)[:, -k_top:]
        image_scores = sorted_scores.mean(axis=1).astype(np.float64)
        return raw_maps, image_scores

    def save(self, output_dir: Path | str, metadata: Optional[Dict[str, Any]] = None) -> Path:
        """Persist memory bank, config, calibrated threshold, and optional FAISS index."""
        if self.memory_bank is None:
            raise RuntimeError("Cannot save empty memory bank.")

        out = Path(output_dir)
        out.mkdir(parents=True, exist_ok=True)
        np.save(out / "memory_bank.npy", self.memory_bank.astype(np.float32))

        if self._faiss_index is not None and HAS_FAISS:
            faiss.write_index(self._faiss_index, str(out / "memory_bank.faiss"))

        payload = {
            "config": self.config.to_dict(),
            "threshold": self.threshold,
            "val_score_stats": self.val_score_stats,
            "memory_bank_shape": list(self.memory_bank.shape),
            "search_backend": self.search_backend,
            "metadata": metadata or {},
        }
        (out / "metadata.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
        return out

    @classmethod
    def load(
        cls,
        artifact_dir: Path | str,
        pretrained_backbone: Optional[bool] = None,
        device: Optional[torch.device] = None,
        extractor: Optional[MultiScaleFeatureExtractor] = None,
    ) -> "PatchCoreDetector":
        """Load saved memory bank and metadata for local inference."""
        art = Path(artifact_dir)
        meta_path = art / "metadata.json"
        bank_path = art / "memory_bank.npy"
        if not meta_path.is_file() or not bank_path.is_file():
            raise FileNotFoundError(f"PatchCore artifacts missing in '{art}'.")

        payload = json.loads(meta_path.read_text(encoding="utf-8"))
        config = PatchCoreConfig.from_dict(payload.get("config", {}))
        use_pretrained = config.pretrained_backbone if pretrained_backbone is None else pretrained_backbone
        detector = cls(config=config, pretrained=use_pretrained, device=device, extractor=extractor)
        detector.memory_bank = np.load(bank_path).astype(np.float32)
        detector.threshold = payload.get("threshold")
        detector.val_score_stats = payload.get("val_score_stats", {})
        detector._build_search_index()
        return detector

"""Fast, zero-PyTorch image validation and decoding utility for UI and inference."""

from __future__ import annotations

import io
from pathlib import Path
from typing import BinaryIO, Optional, Union

import cv2
import numpy as np
from PIL import Image, ImageFile, ImageOps

from src.utils.config import MAX_UPLOAD_SIZE_BYTES, SUPPORTED_IMAGE_EXTENSIONS

# Enable reading of truncated/partially downloaded images without throwing OSError
ImageFile.LOAD_TRUNCATED_IMAGES = True


class ImageValidationError(ValueError):
    """Raised when an uploaded or local image fails validation."""


def _decode_bytes_robustly(raw_bytes: bytes, identifier: str = "image") -> Image.Image:
    """Decode raw image bytes using multi-stage Pillow + OpenCV fallbacks.

    Handles:
    - Standard PNG / JPEG / BMP / TIFF
    - WebP, JFIF, AVIF, GIF, ICO
    - RGBA, Grayscale, 16-bit formats
    - Mismatched file extensions (e.g. WebP/JPEG saved with .png extension)
    - Truncated or slightly corrupt chunks
    - Clear diagnostics for HTML/PDF/corrupted files
    """
    if len(raw_bytes) == 0:
        raise ImageValidationError("The provided image file is completely empty (0 bytes).")

    # Diagnostic checks for common non-image web downloads
    header = raw_bytes[:512].lower()
    if b"<!doctype" in header or b"<html" in header or b"<!xml" in header:
        raise ImageValidationError(
            "The file contains HTML/web code instead of image data. If you downloaded this image from a website, "
            "make sure to right-click the actual image and select 'Save image as...', or use the verified demo images in 'demo_upload_samples/'."
        )
    if raw_bytes.startswith(b"%PDF"):
        raise ImageValidationError(
            "The uploaded file is a PDF document. Please upload an image file (PNG, JPG, WEBP, BMP, or TIFF)."
        )
    if raw_bytes.startswith(b"PK\x03\x04"):
        raise ImageValidationError(
            "The uploaded file is a ZIP or compressed archive. Please extract and upload an image file."
        )

    pil_err: Optional[Exception] = None

    # Stage 1: Standard Pillow decoding with EXIF orientation correction
    try:
        with Image.open(io.BytesIO(raw_bytes)) as raw:
            img = ImageOps.exif_transpose(raw).convert("RGB")
            img.load()
            if img.width < 16 or img.height < 16:
                raise ImageValidationError(
                    f"Image dimensions ({img.width}×{img.height} px) are too small. Minimum required: 16×16 px."
                )
            return img
    except ImageValidationError:
        raise
    except Exception as exc:
        pil_err = exc

    # Stage 2: OpenCV decoding with IMREAD_UNCHANGED (handles RGBA, alpha channels, 16-bit, paletted)
    try:
        nparr = np.frombuffer(raw_bytes, dtype=np.uint8)
        if nparr.size > 0:
            cv_img = cv2.imdecode(nparr, cv2.IMREAD_UNCHANGED)
            if cv_img is not None and cv_img.size > 0:
                # Handle varying channels
                if len(cv_img.shape) == 2:  # Grayscale
                    cv_rgb = cv2.cvtColor(cv_img, cv2.COLOR_GRAY2RGB)
                elif len(cv_img.shape) == 3:
                    channels = cv_img.shape[2]
                    if channels == 4:  # BGRA
                        cv_rgb = cv2.cvtColor(cv_img, cv2.COLOR_BGRA2RGB)
                    elif channels == 3:  # BGR
                        cv_rgb = cv2.cvtColor(cv_img, cv2.COLOR_BGR2RGB)
                    else:
                        cv_rgb = cv_img[:, :, :3]
                else:
                    cv_rgb = None

                if cv_rgb is not None:
                    h, w = cv_rgb.shape[:2]
                    if h < 16 or w < 16:
                        raise ImageValidationError(
                            f"Image dimensions ({w}×{h} px) are too small. Minimum required: 16×16 px."
                        )
                    # Normalize depth if 16-bit
                    if cv_rgb.dtype != np.uint8:
                        cv_rgb = np.clip(cv_rgb / 256.0, 0, 255).astype(np.uint8)
                    return Image.fromarray(cv_rgb)
    except ImageValidationError:
        raise
    except Exception:
        pass

    # Stage 3: OpenCV fallback with forced IMREAD_COLOR
    try:
        nparr = np.frombuffer(raw_bytes, dtype=np.uint8)
        if nparr.size > 0:
            cv_img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            if cv_img is not None and cv_img.size > 0:
                h, w = cv_img.shape[:2]
                if h >= 16 and w >= 16:
                    return Image.fromarray(cv2.cvtColor(cv_img, cv2.COLOR_BGR2RGB))
    except Exception:
        pass

    # Stage 4: Try imageio if installed
    try:
        import imageio.v3 as iio

        arr = iio.imread(io.BytesIO(raw_bytes))
        if arr is not None and arr.size > 0:
            img = Image.fromarray(arr).convert("RGB")
            if img.width >= 16 and img.height >= 16:
                return img
    except Exception:
        pass

    # Stage 5: All decoders failed
    raise ImageValidationError(
        f"Unable to decode image bytes into valid pixels ({pil_err if pil_err else 'unknown format'}). "
        "The file may be corrupted, an incomplete web download, or saved in an unsupported format. "
        "Please use a standard PNG, JPG, or WEBP image, or pick a verified sample from the 'demo_upload_samples' folder."
    )


def validate_and_load_image(
    source: Union[Path, str, bytes, bytearray, BinaryIO, Image.Image],
    filename: Optional[str] = None,
    max_size_bytes: int = MAX_UPLOAD_SIZE_BYTES,
) -> Image.Image:
    """Validate file type/size and decode into an RGB PIL Image without PyTorch overhead."""
    if isinstance(source, Image.Image):
        return ImageOps.exif_transpose(source).convert("RGB")

    if isinstance(source, (str, Path)):
        path = Path(source)
        if not path.is_file():
            raise ImageValidationError(f"File does not exist: {path}")
        ext = path.suffix.lower()
        if ext not in SUPPORTED_IMAGE_EXTENSIONS:
            raise ImageValidationError(
                f"Unsupported extension '{ext}'. Expected one of: {sorted(SUPPORTED_IMAGE_EXTENSIONS)}"
            )
        size_bytes = path.stat().st_size
        if size_bytes == 0:
            raise ImageValidationError("Image file is empty (0 bytes).")
        if size_bytes > max_size_bytes:
            raise ImageValidationError(
                f"File size ({size_bytes / (1024*1024):.1f} MB) exceeds limit ({max_size_bytes / (1024*1024):.0f} MB)."
            )
        raw_bytes = path.read_bytes()
        return _decode_bytes_robustly(raw_bytes, identifier=str(path))

    raw_bytes: bytes
    if isinstance(source, (bytes, bytearray)):
        raw_bytes = bytes(source)
    elif hasattr(source, "read"):
        if hasattr(source, "seek"):
            try:
                source.seek(0)
            except Exception:
                pass
        raw_bytes = source.read()  # type: ignore[union-attr]
        if hasattr(source, "seek"):
            try:
                source.seek(0)
            except Exception:
                pass
    else:
        raise ImageValidationError(f"Unsupported image source type: {type(source)}")

    if len(raw_bytes) == 0:
        raise ImageValidationError("Provided image payload is empty (0 bytes).")
    if len(raw_bytes) > max_size_bytes:
        raise ImageValidationError(
            f"Payload size ({len(raw_bytes) / (1024*1024):.1f} MB) exceeds maximum allowed ({max_size_bytes / (1024*1024):.0f} MB)."
        )

    if filename:
        ext = Path(filename).suffix.lower()
        if ext and ext not in SUPPORTED_IMAGE_EXTENSIONS:
            raise ImageValidationError(
                f"Unsupported image extension '{ext}' in filename '{filename}'. Supported: {sorted(SUPPORTED_IMAGE_EXTENSIONS)}"
            )

    return _decode_bytes_robustly(raw_bytes, identifier=filename or "uploaded image")

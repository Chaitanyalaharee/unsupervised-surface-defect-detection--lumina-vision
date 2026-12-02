"""MVTec AD dataset setup, streaming category extraction, and verification helper."""

from __future__ import annotations

import argparse
import shutil
import sys
import tarfile
import urllib.request
from pathlib import Path
from typing import Optional

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.data.dataset_loader import MVTecDatasetManager
from src.utils.config import ALL_CATEGORIES, DATASET_ROOT, ensure_project_dirs

MVTEC_OFFICIAL_PAGE = "https://www.mvtec.com/company/research/datasets/mvtec-ad"
MVTEC_FULL_ARCHIVE_URL = (
    "https://huggingface.co/datasets/micguida1/mvtech_anomaly_detection/"
    "resolve/main/mvtec_anomaly_detection.tar.xz"
)


def _safe_extract_member(tar: tarfile.TarFile, member: tarfile.TarInfo, target_root: Path) -> None:
    target_resolved = target_root.resolve()
    dest_path = (target_root / member.name).resolve()
    if not str(dest_path).startswith(str(target_resolved)):
        raise RuntimeError(f"Unsafe path in archive: {member.name}")
    tar.extract(member, path=target_root)


def stream_extract_category(url: str, target_root: Path, category: str) -> None:
    """Stream tar.xz over HTTP and extract only the requested category without saving 5 GB."""
    target_root.mkdir(parents=True, exist_ok=True)
    print(f"Streaming category '{category}' from:\n  {url}\nInto:\n  {target_root}")
    req = urllib.request.Request(url, headers={"User-Agent": "INDUSTRIAL-AI-VISION/1.0"})
    resp = urllib.request.urlopen(req, timeout=180)
    seen_target = False
    extracted_files = 0
    try:
        with tarfile.open(fileobj=resp, mode="r|xz") as tar:
            for member in tar:
                clean_name = member.name.lstrip("./")
                parts = clean_name.split("/")
                if parts[0] == "mvtec_anomaly_detection" and len(parts) > 1:
                    top_dir = parts[1]
                else:
                    top_dir = parts[0]

                if top_dir == category:
                    seen_target = True
                    _safe_extract_member(tar, member, target_root)
                    if member.isfile():
                        extracted_files += 1
                        if extracted_files % 50 == 0:
                            print(f"\r  Extracted {extracted_files} files for '{category}'...", end="")
                elif seen_target and top_dir in ALL_CATEGORIES and top_dir != category:
                    # Archive entries are grouped by category; stop once the next category starts.
                    break
    finally:
        resp.close()
    print(f"\nFinished extracting {extracted_files} files for '{category}'.")
    _flatten_nested_dir(target_root)


def _flatten_nested_dir(target_root: Path) -> None:
    nested = target_root / "mvtec_anomaly_detection"
    if nested.is_dir():
        for item in nested.iterdir():
            dest = target_root / item.name
            if item.is_dir() and not dest.exists():
                shutil.move(str(item), str(dest))
        if not any(nested.iterdir()):
            nested.rmdir()


def download_file(url: str, destination: Path, max_retries: int = 15) -> Path:
    """Download an archive with resume support and retries for large files."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    temp_path = destination.with_suffix(destination.suffix + ".part")
    print(f"Downloading from:\n  {url}\nTo:\n  {destination}")

    for attempt in range(1, max_retries + 1):
        existing_bytes = temp_path.stat().st_size if temp_path.exists() else 0
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": "INDUSTRIAL-AI-VISION/1.0",
                "Range": f"bytes={existing_bytes}-" if existing_bytes > 0 else "bytes=0-",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=120) as response:
                content_range = response.headers.get("Content-Range")
                total_bytes = None
                if content_range and "/" in content_range:
                    total_bytes = int(content_range.split("/")[-1])
                elif response.headers.get("Content-Length"):
                    total_bytes = int(response.headers.get("Content-Length")) + existing_bytes

                mode = "ab" if existing_bytes > 0 else "wb"
                with open(temp_path, mode) as out_f:
                    downloaded = existing_bytes
                    chunk_size = 2 * 1024 * 1024  # 2MB chunks
                    while True:
                        chunk = response.read(chunk_size)
                        if not chunk:
                            break
                        out_f.write(chunk)
                        downloaded += len(chunk)
                        if total_bytes:
                            pct = 100.0 * downloaded / total_bytes
                            print(
                                f"\r  [Attempt {attempt}] Downloaded {downloaded / (1024 * 1024):.1f} / {total_bytes / (1024 * 1024):.1f} MB ({pct:.1f}%)",
                                end="",
                                flush=True,
                            )
                        else:
                            print(
                                f"\r  [Attempt {attempt}] Downloaded {downloaded / (1024 * 1024):.1f} MB",
                                end="",
                                flush=True,
                            )

            # Check if download finished completely
            if total_bytes and temp_path.stat().st_size >= total_bytes:
                print(f"\nDownload completed successfully ({temp_path.stat().st_size / (1024**2):.1f} MB).")
                if destination.exists():
                    destination.unlink()
                temp_path.rename(destination)
                return destination

        except (urllib.error.URLError, TimeoutError, ConnectionResetError, OSError) as e:
            print(f"\n  Network interruption ({e}). Resuming attempt {attempt + 1}/{max_retries} in 3s...")
            import time
            time.sleep(3)

    if destination.exists():
        return destination
    raise RuntimeError(f"Failed to complete download after {max_retries} attempts.")


def extract_archive(
    archive_path: Path,
    target_root: Path,
    category: Optional[str] = None,
    skip_existing: bool = True,
) -> None:
    """Safely extract local MVTec AD tar.xz archive into dataset/mvtec_ad.
    
    Streams members one by one to avoid loading gigabytes into RAM.
    If skip_existing is True, existing categories (e.g. bottle) are preserved.
    """
    if not archive_path.is_file():
        raise FileNotFoundError(f"Archive not found: {archive_path}")

    target_root.mkdir(parents=True, exist_ok=True)
    print(f"Extracting {archive_path} into {target_root} (skip_existing={skip_existing})...")
    
    extracted_count = 0
    skipped_count = 0
    target_resolved = target_root.resolve()

    with tarfile.open(archive_path, "r:xz") as tar:
        for member in tar:
            clean_name = member.name.lstrip("./")
            parts = clean_name.split("/")
            if not parts or not parts[0]:
                continue
            
            # Determine category name from path
            if parts[0] == "mvtec_anomaly_detection" and len(parts) > 1:
                member_cat = parts[1]
            else:
                member_cat = parts[0]
            
            # Category filter
            if category and category != "all" and member_cat != category:
                continue

            # Skip existing categories if already present (e.g., bottle)
            if skip_existing and (target_root / member_cat / "train" / "good").is_dir():
                skipped_count += 1
                continue

            dest_path = (target_root / member.name).resolve()
            if not str(dest_path).startswith(str(target_resolved)):
                raise RuntimeError(f"Unsafe path in archive: {member.name}")

            tar.extract(member, path=target_root)
            extracted_count += 1
            if extracted_count % 200 == 0:
                print(f"\r  Extracted {extracted_count} items...", end="", flush=True)

    print(f"\nExtraction completed. Extracted: {extracted_count}, Skipped existing: {skipped_count}.")
    _flatten_nested_dir(target_root)
    print("Extraction completed.")


def print_setup_instructions() -> None:
    print(
        "\nMVTec AD Dataset Setup Instructions\n"
        "===================================\n"
        f"1. Official portal (CC BY-NC-SA 4.0 non-commercial license): {MVTEC_OFFICIAL_PAGE}\n"
        f"2. Target directory: {DATASET_ROOT}\n"
        "3. Expected structure per category (e.g. bottle):\n"
        "   dataset/mvtec_ad/bottle/train/good/*.png\n"
        "   dataset/mvtec_ad/bottle/test/good/*.png\n"
        "   dataset/mvtec_ad/bottle/test/<defect_type>/*.png\n"
        "   dataset/mvtec_ad/bottle/ground_truth/<defect_type>/*_mask.png\n"
        "4. Supported categories (15): " + ", ".join(ALL_CATEGORIES) + "\n"
    )


def main() -> int:
    ensure_project_dirs()
    parser = argparse.ArgumentParser(description="Download/extract and verify MVTec AD categories.")
    parser.add_argument("--category", default="bottle", help="Category to download/verify (default: bottle, or 'all').")
    parser.add_argument("--archive", type=Path, default=None, help="Path to a local .tar.xz archive to extract.")
    parser.add_argument("--verify-only", action="store_true", help="Only inspect existing dataset categories.")
    args = parser.parse_args()

    manager = MVTecDatasetManager(DATASET_ROOT)

    if args.verify_only:
        df = manager.get_all_statistics(verify_images=True)
        print(df.to_string(index=False))
        return 0

    if args.archive is not None:
        cat_filter = None if args.category == "all" else args.category
        extract_archive(args.archive, DATASET_ROOT, category=cat_filter)
    elif args.category == "all":
        raw_dir = PROJECT_ROOT / "data" / "raw"
        raw_dir.mkdir(parents=True, exist_ok=True)
        archive_dest = raw_dir / "mvtec_anomaly_detection.tar.xz"
        if not archive_dest.is_file() or archive_dest.stat().st_size < 5_000_000_000:
            print(f"Downloading archive to {archive_dest}...")
            download_file(MVTEC_FULL_ARCHIVE_URL, archive_dest)
        else:
            print(f"Archive already downloaded at {archive_dest} ({archive_dest.stat().st_size / (1024**3):.2f} GB).")
        extract_archive(archive_dest, DATASET_ROOT, skip_existing=True)
    elif args.category in ALL_CATEGORIES:
        cat_dir = DATASET_ROOT / args.category / "train" / "good"
        if not cat_dir.is_dir():
            stream_extract_category(MVTEC_FULL_ARCHIVE_URL, DATASET_ROOT, category=args.category)
        else:
            print(f"Category '{args.category}' is already present.")
    else:
        print(f"Unknown category '{args.category}'.")
        print_setup_instructions()
        return 1

    print("\nVerifying extracted dataset...")
    df = manager.get_all_statistics(verify_images=True)
    available = df[df["available"] == True]  # noqa: E712
    if available.empty:
        print("No valid MVTec AD categories found.")
        print_setup_instructions()
        return 1
    print(available.to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

from pathlib import Path

from utils.constants import JPEG_EXTENSIONS


def list_jpeg_files(directory: Path) -> list[Path]:
    """フォルダ直下のJPEGをファイル名順に返す"""
    return sorted(path for path in directory.iterdir() if path.suffix.lower() in JPEG_EXTENSIONS)

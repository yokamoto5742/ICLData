import os
import shutil

from pathlib import Path
from typing import Dict

from utils.config_manager import ConfigManager

JPEG_EXTENSIONS = {'.jpg', '.jpeg'}

FOLDER_CONFIG_KEYS: Dict[str, str] = {
    "右眼 ICLSIZE": "Right_ICLSIZE_path",
    "左眼 ICLSIZE": "Left_ICLSIZE_path",
    "右眼 Real": "Right_Real_path",
    "左眼 Real": "Left_Real_path",
}


def get_prefix_from_path(path: str) -> str:
    """パスの末尾2階層から「親フォルダ_子フォルダ_」形式のプレフィックスを生成する"""
    parts = Path(path).parts
    return f"{parts[-2]}_{parts[-1]}_"


class ImageManagementService:
    def __init__(self, config: ConfigManager):
        self.config = config

    def move_from_desktop(self, folder_type: str) -> int:
        desktop_path = Path.home() / 'Desktop'
        destination_path = Path(self.config.config.get('Paths', f'{folder_type}_path'))

        if not destination_path.exists():
            raise FileNotFoundError(f"移動先のディレクトリが存在しません: {destination_path}")

        prefix = get_prefix_from_path(str(destination_path))
        moved_files = 0

        for file_path in desktop_path.iterdir():
            # ファイル名が数字のみのJPEGだけを対象にする（機器が出力する連番ファイルを想定）
            if file_path.suffix.lower() in JPEG_EXTENSIONS and file_path.stem.isdigit():
                new_filename = prefix + file_path.name
                shutil.move(str(file_path), str(destination_path / new_filename))
                moved_files += 1

        return moved_files

    def return_to_desktop(self, folder_label: str) -> int:
        config_key = FOLDER_CONFIG_KEYS[folder_label]
        source_path = Path(self.config.config.get('Paths', config_key))
        desktop_path = Path.home() / 'Desktop'
        prefix = get_prefix_from_path(str(source_path))
        moved_files = 0

        for file_path in source_path.iterdir():
            if file_path.name.startswith(prefix) and file_path.suffix.lower() in JPEG_EXTENSIONS:
                # プレフィックス部分を除去して元のファイル名を復元
                original_filename = file_path.name[len(prefix):]
                shutil.move(str(file_path), str(desktop_path / original_filename))
                moved_files += 1

        return moved_files

    def open_folder(self, path: Path) -> None:
        if not path.exists():
            raise FileNotFoundError(f"フォルダが見つかりません: {path}")
        os.startfile(path)

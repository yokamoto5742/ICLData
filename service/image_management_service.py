import os
import shutil

from pathlib import Path

from utils.config_manager import ConfigManager
from utils.constants import FOLDER_CONFIG_KEYS, JPEG_EXTENSIONS


def get_prefix_from_path(path: str) -> str:
    """パスの末尾2階層から「親フォルダ_子フォルダ_」形式のプレフィックスを生成する"""
    parts = Path(path).parts
    return f"{parts[-2]}_{parts[-1]}_"


def _move_files(moves: list[tuple[Path, Path]]) -> int:
    """移動先に同名ファイルが1つでもあれば、1枚も移動せずにエラーにする"""
    for _source, destination in moves:
        if destination.exists():
            raise FileExistsError(f"同名のファイルが既に存在します: {destination}")
    for source, destination in moves:
        shutil.move(source, destination)
    return len(moves)


class ImageManagementService:
    def __init__(self, config: ConfigManager):
        self.config = config

    def move_from_desktop(self, folder_type: str) -> int:
        desktop_path = Path.home() / 'Desktop'
        destination_path = Path(self.config.config.get('Paths', f'{folder_type}_path'))

        if not destination_path.exists():
            raise FileNotFoundError(f"移動先のディレクトリが存在しません: {destination_path}")

        prefix = get_prefix_from_path(str(destination_path))
        # ファイル名が数字のみのJPEGだけを対象にする(GraphicPavilionから出力)
        return _move_files([
            (file_path, destination_path / (prefix + file_path.name))
            for file_path in desktop_path.iterdir()
            if file_path.suffix.lower() in JPEG_EXTENSIONS and file_path.stem.isdigit()
        ])

    def return_to_desktop(self, folder_label: str) -> int:
        config_key = FOLDER_CONFIG_KEYS[folder_label]
        source_path = Path(self.config.config.get('Paths', config_key))
        desktop_path = Path.home() / 'Desktop'
        prefix = get_prefix_from_path(str(source_path))
        # プレフィックス部分を除去して元のファイル名を復元
        return _move_files([
            (file_path, desktop_path / file_path.name.removeprefix(prefix))
            for file_path in source_path.iterdir()
            if file_path.name.startswith(prefix) and file_path.suffix.lower() in JPEG_EXTENSIONS
        ])

    def open_folder(self, path: Path) -> None:
        if not path.exists():
            raise FileNotFoundError(f"フォルダが見つかりません: {path}")
        os.startfile(path)

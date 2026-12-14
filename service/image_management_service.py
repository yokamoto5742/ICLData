import os
import shutil
from pathlib import Path

from utils.config_manager import ConfigManager
from utils.constants import FOLDER_CONFIG_KEYS
from utils.image_files import list_jpeg_files


def get_prefix_from_path(path: Path) -> str:
    """パスの末尾2階層から「親フォルダ_子フォルダ_」形式のプレフィックスを生成する"""
    return f"{path.parent.name}_{path.name}_"


def _move_files(moves: list[tuple[Path, Path]]) -> int:
    """移動先に同名ファイルが1つでもあれば、1枚も移動せずにエラーにする"""
    for _source, destination in moves:
        if destination.exists():
            raise FileExistsError(f"同名のファイルが既に存在します: {destination}")
    for source, destination in moves:
        shutil.move(source, destination)
    return len(moves)


class ImageManagementService:
    def __init__(self, config: ConfigManager) -> None:
        self.config = config

    def move_from_desktop(self, folder_type: str) -> int:
        desktop_path = Path.home() / 'Desktop'
        destination_path = self.config.get_path(f'{folder_type}_path')

        if not destination_path.exists():
            raise FileNotFoundError(f"移動先のディレクトリが存在しません: {destination_path}")

        prefix = get_prefix_from_path(destination_path)
        # ファイル名が数字のみのJPEGだけを対象にする(GraphicPavilionから出力)
        return _move_files([
            (file_path, destination_path / (prefix + file_path.name))
            for file_path in list_jpeg_files(desktop_path)
            if file_path.stem.isdigit()
        ])

    def return_to_desktop(self, folder_label: str) -> int:
        config_key = FOLDER_CONFIG_KEYS[folder_label]
        source_path = self.config.get_path(config_key)
        desktop_path = Path.home() / 'Desktop'
        prefix = get_prefix_from_path(source_path)
        # プレフィックス部分を除去して元のファイル名を復元
        return _move_files([
            (file_path, desktop_path / file_path.name.removeprefix(prefix))
            for file_path in list_jpeg_files(source_path)
            if file_path.name.startswith(prefix)
        ])

    def open_folder(self, path: Path) -> None:
        if not path.exists():
            raise FileNotFoundError(f"フォルダが見つかりません: {path}")
        os.startfile(path)

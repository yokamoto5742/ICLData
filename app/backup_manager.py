import shutil
from pathlib import Path

from utils.config_manager import ConfigManager
from utils.constants import FOLDER_CONFIG_KEYS
from utils.image_files import list_jpeg_files


class BackupManager:
    def __init__(self, config: ConfigManager) -> None:
        self._config = config

    @property
    def backup_path(self) -> Path:
        return self._config.get_path('output_path') / 'backup'

    def _get_image_folders(self) -> list[Path]:
        folders = [self._config.get_path(key) for key in FOLDER_CONFIG_KEYS.values()]
        return [folder for folder in folders if folder.exists()]

    def _get_backup_subfolder(self, image_folder: Path) -> Path:
        return self.backup_path / image_folder.parent.name / image_folder.name

    def perform_backup(self, delete_source: bool = False) -> tuple[int, list[str]]:
        """以前のバックアップを削除して作り直し、コピーした枚数と失敗したファイルの一覧を返す"""
        if self.backup_path.exists():
            shutil.rmtree(self.backup_path)
        self.backup_path.mkdir(parents=True)

        copied_count = 0
        failed_files: list[str] = []
        for image_folder in self._get_image_folders():
            backup_subfolder = self._get_backup_subfolder(image_folder)
            backup_subfolder.mkdir(parents=True, exist_ok=True)
            copied, failed = _copy_images(image_folder, backup_subfolder, delete_source)
            copied_count += copied
            failed_files += failed

        processed_path = self._config.get_path('processed_path')
        if processed_path.exists():
            for file_path in list_jpeg_files(processed_path):
                file_path.unlink()

        return copied_count, failed_files

    def restore_from_backup(self) -> tuple[int, list[str]]:
        """バックアップがあるフォルダの画像を入れ替え、復元した枚数と失敗したファイルの一覧を返す"""
        restored_count = 0
        failed_files: list[str] = []
        for image_folder in self._get_image_folders():
            backup_subfolder = self._get_backup_subfolder(image_folder)
            if not backup_subfolder.exists():
                continue
            for file_path in list_jpeg_files(image_folder):
                file_path.unlink()
            restored, failed = _copy_images(backup_subfolder, image_folder)
            restored_count += restored
            failed_files += failed

        return restored_count, failed_files


def _copy_images(source: Path, destination: Path, delete_source: bool = False) -> tuple[int, list[str]]:
    """1枚の処理に失敗しても残りを続け、コピーした枚数と失敗したファイルの一覧を返す"""
    copied_count = 0
    failed_files = []
    for file_path in list_jpeg_files(source):
        try:
            shutil.copy2(file_path, destination / file_path.name)
            if delete_source:
                file_path.unlink()
            copied_count += 1
        except OSError as e:
            failed_files.append(f"{file_path.name}: {e}")
    return copied_count, failed_files

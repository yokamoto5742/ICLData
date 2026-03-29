import shutil
from pathlib import Path

from PyQt6.QtWidgets import QMessageBox

from utils.constants import JPEG_EXTENSIONS


class BackupManager:
    def __init__(self, parent, config_manager):
        self._parent = parent
        self._config = config_manager.config

    def _get_backup_paths(self):
        base_path = Path(self._config.get('Paths', 'output_path'))
        backup_path = base_path / 'backup'

        iclimage_paths = [
            self._config.get('Paths', 'Right_ICLSIZE_path'),
            self._config.get('Paths', 'Left_ICLSIZE_path'),
            self._config.get('Paths', 'Right_Real_path'),
            self._config.get('Paths', 'Left_Real_path'),
        ]

        return str(backup_path), iclimage_paths

    def _create_backup_folder(self, backup_path: str):
        backup = Path(backup_path)
        if backup.exists():
            shutil.rmtree(backup)
        backup.mkdir(parents=True)

    def _get_backup_subfolder(self, backup_path: str, path: str) -> str:
        source = Path(path)
        backup_subfolder = Path(backup_path) / source.parent.name / source.name
        backup_subfolder.mkdir(parents=True, exist_ok=True)
        return str(backup_subfolder)

    def _backup_images(self, source_path: str, backup_subfolder: str, delete_source: bool = False) -> int:
        copied_files = 0
        for file_path in Path(source_path).iterdir():
            if file_path.suffix.lower() in JPEG_EXTENSIONS:
                try:
                    dst_file = Path(backup_subfolder) / file_path.name
                    shutil.copy2(str(file_path), str(dst_file))
                    if delete_source:
                        file_path.unlink()
                    copied_files += 1
                except (FileNotFoundError, PermissionError, OSError, shutil.Error) as e:
                    QMessageBox.warning(self._parent, "警告", f"ファイル処理中にエラーが発生しました: {str(e)}")

        return copied_files

    def perform_backup(self, delete_source: bool = False):
        try:
            backup_path, iclimage_paths = self._get_backup_paths()
            self._create_backup_folder(backup_path)

            total_copied = 0
            for path in iclimage_paths:
                if Path(path).exists():
                    backup_subfolder = self._get_backup_subfolder(backup_path, path)
                    total_copied += self._backup_images(path, backup_subfolder, delete_source)

            processed_path = Path(self._config.get('Paths', 'processed_path'))
            if processed_path.exists():
                for file_path in processed_path.iterdir():
                    if file_path.suffix.lower() in JPEG_EXTENSIONS:
                        file_path.unlink()

            return total_copied, backup_path

        except (FileNotFoundError, PermissionError, OSError, shutil.Error) as e:
            QMessageBox.critical(self._parent, "エラー", f"バックアップ処理中にエラーが発生しました: {str(e)}")
            return 0, None

    def restore_from_backup(self) -> int:
        try:
            backup_path, iclimage_paths = self._get_backup_paths()

            if not Path(backup_path).exists():
                return 0

            restored_count = 0
            for path in iclimage_paths:
                source = Path(path)
                if source.exists():
                    backup_subfolder = Path(backup_path) / source.parent.name / source.name
                    if backup_subfolder.exists():
                        for file_path in source.iterdir():
                            if file_path.suffix.lower() in JPEG_EXTENSIONS:
                                file_path.unlink()
                        restored_count += self._backup_images(str(backup_subfolder), path)

            return restored_count

        except (FileNotFoundError, PermissionError, OSError, shutil.Error) as e:
            QMessageBox.critical(self._parent, "エラー", f"復元処理中にエラーが発生しました: {str(e)}")
            return 0

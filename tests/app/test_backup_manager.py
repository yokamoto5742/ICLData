import os
import shutil
from pathlib import Path
from unittest.mock import patch

import pytest

from app.backup_manager import BackupManager
from utils.config_manager import ConfigManager


@pytest.fixture
def manager(config_ini: ConfigManager, tmp_image_dirs: dict[str, Path]) -> BackupManager:
    """4つの画像フォルダがある環境のBackupManager"""
    return BackupManager(config_ini)


def add_jpg(directory: Path, name: str, content: bytes = b'image') -> Path:
    file_path = directory / name
    file_path.write_bytes(content)
    return file_path


def fail_copy_of(failing_name: str):
    """指定したファイルのコピーだけが失敗するshutil.copy2の代わり"""
    original_copy = shutil.copy2

    def copy(source: Path, destination: Path) -> None:
        if source.name == failing_name:
            raise PermissionError('permission denied')
        original_copy(source, destination)

    return patch('app.backup_manager.shutil.copy2', side_effect=copy)


class TestPerformBackup:
    """perform_backup のテスト"""

    def test_copies_jpegs_of_all_folders(self, manager: BackupManager, tmp_image_dirs: dict[str, Path]) -> None:
        """4フォルダのJPEGだけがコピーされ、元画像は残ることを確認"""
        sources = [add_jpg(directory, f'{folder}.jpg') for folder, directory in tmp_image_dirs.items()]
        (tmp_image_dirs['Right_Real'] / 'memo.txt').touch()

        assert manager.perform_backup() == (4, [])

        backup_files = {path.relative_to(manager.backup_path).as_posix()
                        for path in manager.backup_path.rglob('*') if path.is_file()}
        assert backup_files == {'Right/Real/Right_Real.jpg', 'Left/Real/Left_Real.jpg',
                                'Right/ICLSIZE/Right_ICLSIZE.jpg', 'Left/ICLSIZE/Left_ICLSIZE.jpg'}
        assert all(source.exists() for source in sources)

    def test_delete_source_removes_originals(self, manager: BackupManager, tmp_image_dirs: dict[str, Path]) -> None:
        """delete_source=Trueのとき元画像が削除されることを確認"""
        image = add_jpg(tmp_image_dirs['Right_Real'], '1.jpg')
        assert manager.perform_backup(delete_source=True) == (1, [])
        assert not image.exists()
        assert (manager.backup_path / 'Right' / 'Real' / '1.jpg').exists()

    def test_keeps_modified_time(self, manager: BackupManager, tmp_image_dirs: dict[str, Path]) -> None:
        """検査日として使う更新日時が保持されることを確認"""
        image = add_jpg(tmp_image_dirs['Right_Real'], '1.jpg')
        os.utime(image, (1_700_000_000, 1_700_000_000))
        manager.perform_backup()
        assert (manager.backup_path / 'Right' / 'Real' / '1.jpg').stat().st_mtime == 1_700_000_000

    def test_replaces_previous_backup(self, manager: BackupManager) -> None:
        """以前のバックアップが削除されることを確認"""
        manager.backup_path.mkdir()
        old_file = add_jpg(manager.backup_path, 'old.jpg')
        assert manager.perform_backup() == (0, [])
        assert manager.backup_path.exists()
        assert not old_file.exists()

    def test_clears_processed_jpegs(self, manager: BackupManager, tmp_path: Path) -> None:
        """前処理画像が削除されることを確認"""
        processed = tmp_path / 'processed'
        processed.mkdir()
        image = add_jpg(processed, 'debug.jpg')
        manager.perform_backup()
        assert not image.exists()

    def test_missing_folder_is_skipped(self, manager: BackupManager, tmp_image_dirs: dict[str, Path]) -> None:
        """存在しない画像フォルダが飛ばされることを確認"""
        tmp_image_dirs['Right_ICLSIZE'].rmdir()
        add_jpg(tmp_image_dirs['Left_ICLSIZE'], '1.jpg')
        assert manager.perform_backup() == (1, [])

    def test_continues_after_failed_file(self, manager: BackupManager, tmp_image_dirs: dict[str, Path]) -> None:
        """1枚失敗しても残りを処理し、失敗した元画像は削除しないことを確認"""
        failed_image = add_jpg(tmp_image_dirs['Right_Real'], '1.jpg')
        copied_image = add_jpg(tmp_image_dirs['Right_Real'], '2.jpg')
        with fail_copy_of('1.jpg'):
            copied_count, failed_files = manager.perform_backup(delete_source=True)

        assert copied_count == 1
        assert failed_files == ['1.jpg: permission denied']
        assert failed_image.exists()
        assert not copied_image.exists()

    def test_folder_error_is_raised(self, manager: BackupManager, tmp_image_dirs: dict[str, Path]) -> None:
        """バックアップフォルダを作り直せない場合は、例外が伝わり元画像が残ることを確認"""
        image = add_jpg(tmp_image_dirs['Right_Real'], '1.jpg')
        manager.backup_path.mkdir()
        with patch('app.backup_manager.shutil.rmtree', side_effect=PermissionError('in use')):
            with pytest.raises(PermissionError):
                manager.perform_backup(delete_source=True)
        assert image.exists()


class TestRestoreFromBackup:
    """restore_from_backup のテスト"""

    def test_returns_zero_without_backup(self, manager: BackupManager, tmp_image_dirs: dict[str, Path]) -> None:
        """バックアップがない場合は画像フォルダを変更しないことを確認"""
        image = add_jpg(tmp_image_dirs['Right_Real'], '1.jpg')
        assert manager.restore_from_backup() == (0, [])
        assert image.exists()

    def test_replaces_current_images(self, manager: BackupManager, tmp_image_dirs: dict[str, Path]) -> None:
        """現在の画像がバックアップの内容に入れ替わることを確認"""
        image = add_jpg(tmp_image_dirs['Right_Real'], '1.jpg', b'original')
        manager.perform_backup()
        image.write_bytes(b'changed')
        newer_image = add_jpg(tmp_image_dirs['Right_Real'], '2.jpg')

        assert manager.restore_from_backup() == (1, [])
        assert image.read_bytes() == b'original'
        assert not newer_image.exists()

    def test_reports_failed_file(self, manager: BackupManager, tmp_image_dirs: dict[str, Path]) -> None:
        """復元に失敗したファイルが一覧で返ることを確認"""
        add_jpg(tmp_image_dirs['Right_Real'], '1.jpg')
        add_jpg(tmp_image_dirs['Right_Real'], '2.jpg')
        manager.perform_backup()
        with fail_copy_of('1.jpg'):
            assert manager.restore_from_backup() == (1, ['1.jpg: permission denied'])

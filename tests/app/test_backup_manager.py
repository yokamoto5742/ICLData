import pytest
import shutil
from pathlib import Path
from unittest.mock import MagicMock, patch

from app.backup_manager import BackupManager


@pytest.fixture
def backup_setup(tmp_path):
    """BackupManagerのテスト用環境を構築"""
    output_path = tmp_path / 'output'
    output_path.mkdir()

    right_iclsize = tmp_path / 'ICLimage' / 'Right' / 'ICLSIZE'
    left_iclsize = tmp_path / 'ICLimage' / 'Left' / 'ICLSIZE'
    right_real = tmp_path / 'ICLimage' / 'Right' / 'Real'
    left_real = tmp_path / 'ICLimage' / 'Left' / 'Real'

    for d in [right_iclsize, left_iclsize, right_real, left_real]:
        d.mkdir(parents=True)

    processed = tmp_path / 'processed'
    processed.mkdir()

    config = MagicMock()
    config.config = MagicMock()

    def config_get(section, key, *args, **kwargs):
        mapping = {
            'output_path': str(output_path),
            'Right_ICLSIZE_path': str(right_iclsize),
            'Left_ICLSIZE_path': str(left_iclsize),
            'Right_Real_path': str(right_real),
            'Left_Real_path': str(left_real),
            'processed_path': str(processed),
        }
        return mapping.get(key, str(tmp_path))

    config.config.get.side_effect = config_get

    parent_mock = MagicMock()
    manager = BackupManager(parent_mock, config)

    return {
        'manager': manager,
        'output': output_path,
        'right_iclsize': right_iclsize,
        'left_iclsize': left_iclsize,
        'right_real': right_real,
        'left_real': left_real,
        'processed': processed,
        'backup_path': output_path / 'backup',
        'parent': parent_mock,
    }


def add_jpg(directory: Path, name: str) -> Path:
    """テスト用JPGファイルを作成"""
    f = directory / name
    f.touch()
    return f


class TestCreateBackupFolder:
    """_create_backup_folder のテスト"""

    def test_creates_new_folder(self, tmp_path):
        """新規バックアップフォルダが作成されることを確認"""
        backup_dir = str(tmp_path / 'backup')
        config = MagicMock()
        config.config = MagicMock()
        config.config.get.return_value = str(tmp_path)
        manager = BackupManager(MagicMock(), config)

        manager._create_backup_folder(backup_dir)
        assert Path(backup_dir).exists()

    def test_removes_existing_folder_and_recreates(self, tmp_path):
        """既存バックアップフォルダを削除して再作成することを確認"""
        backup_dir = tmp_path / 'backup'
        backup_dir.mkdir()
        (backup_dir / 'old.jpg').touch()

        config = MagicMock()
        config.config = MagicMock()
        config.config.get.return_value = str(tmp_path)
        manager = BackupManager(MagicMock(), config)

        manager._create_backup_folder(str(backup_dir))
        assert backup_dir.exists()
        assert not (backup_dir / 'old.jpg').exists()


class TestBackupImages:
    """_backup_images のテスト"""

    def test_copies_jpg_files(self, tmp_path):
        """JPGファイルがコピーされることを確認"""
        source = tmp_path / 'source'
        dest = tmp_path / 'dest'
        source.mkdir()
        dest.mkdir()
        add_jpg(source, 'img1.jpg')
        add_jpg(source, 'img2.jpeg')

        config = MagicMock()
        config.config = MagicMock()
        config.config.get.return_value = str(tmp_path)
        manager = BackupManager(MagicMock(), config)

        count = manager._backup_images(str(source), str(dest), delete_source=False)
        assert count == 2
        assert (dest / 'img1.jpg').exists()
        assert (dest / 'img2.jpeg').exists()

    def test_source_files_preserved_when_delete_false(self, tmp_path):
        """delete_source=Falseのとき元ファイルが保持されることを確認"""
        source = tmp_path / 'source'
        dest = tmp_path / 'dest'
        source.mkdir()
        dest.mkdir()
        add_jpg(source, 'img.jpg')

        config = MagicMock()
        config.config = MagicMock()
        config.config.get.return_value = str(tmp_path)
        manager = BackupManager(MagicMock(), config)

        manager._backup_images(str(source), str(dest), delete_source=False)
        assert (source / 'img.jpg').exists()

    def test_source_files_deleted_when_delete_true(self, tmp_path):
        """delete_source=Trueのとき元ファイルが削除されることを確認"""
        source = tmp_path / 'source'
        dest = tmp_path / 'dest'
        source.mkdir()
        dest.mkdir()
        add_jpg(source, 'img.jpg')

        config = MagicMock()
        config.config = MagicMock()
        config.config.get.return_value = str(tmp_path)
        manager = BackupManager(MagicMock(), config)

        manager._backup_images(str(source), str(dest), delete_source=True)
        assert not (source / 'img.jpg').exists()

    def test_ignores_non_jpg_files(self, tmp_path):
        """非JPGファイルをコピーしないことを確認"""
        source = tmp_path / 'source'
        dest = tmp_path / 'dest'
        source.mkdir()
        dest.mkdir()
        add_jpg(source, 'img.jpg')
        (source / 'doc.txt').touch()

        config = MagicMock()
        config.config = MagicMock()
        config.config.get.return_value = str(tmp_path)
        manager = BackupManager(MagicMock(), config)

        count = manager._backup_images(str(source), str(dest))
        assert count == 1

    def test_returns_zero_for_empty_source(self, tmp_path):
        """空ソースディレクトリで0を返すことを確認"""
        source = tmp_path / 'source'
        dest = tmp_path / 'dest'
        source.mkdir()
        dest.mkdir()

        config = MagicMock()
        config.config = MagicMock()
        config.config.get.return_value = str(tmp_path)
        manager = BackupManager(MagicMock(), config)

        count = manager._backup_images(str(source), str(dest))
        assert count == 0

    def test_permission_error_shows_warning(self, tmp_path):
        """PermissionErrorが発生した場合にwarningダイアログが表示されることを確認"""
        source = tmp_path / 'source'
        dest = tmp_path / 'dest'
        source.mkdir()
        dest.mkdir()
        add_jpg(source, 'img.jpg')

        parent_mock = MagicMock()
        config = MagicMock()
        config.config = MagicMock()
        config.config.get.return_value = str(tmp_path)
        manager = BackupManager(parent_mock, config)

        with patch('shutil.copy2', side_effect=PermissionError('permission denied')), \
             patch('PyQt6.QtWidgets.QMessageBox.warning') as mock_warn:
            count = manager._backup_images(str(source), str(dest))

        mock_warn.assert_called_once()
        assert count == 0


class TestPerformBackup:
    """perform_backup のテスト"""

    def test_backup_copies_files(self, backup_setup):
        """バックアップが正常にファイルをコピーすることを確認"""
        add_jpg(backup_setup['right_iclsize'], 'r1.jpg')
        add_jpg(backup_setup['left_iclsize'], 'l1.jpg')

        with patch('PyQt6.QtWidgets.QMessageBox.warning'), \
             patch('PyQt6.QtWidgets.QMessageBox.critical'):
            total, backup_path = backup_setup['manager'].perform_backup(delete_source=False)

        assert total == 2
        assert backup_path is not None

    def test_backup_with_delete_removes_sources(self, backup_setup):
        """delete_source=Trueでソースファイルが削除されることを確認"""
        img = add_jpg(backup_setup['right_iclsize'], 'r1.jpg')

        with patch('PyQt6.QtWidgets.QMessageBox.warning'), \
             patch('PyQt6.QtWidgets.QMessageBox.critical'):
            _total, _ = backup_setup['manager'].perform_backup(delete_source=True)

        assert not img.exists()

    def test_backup_creates_backup_folder(self, backup_setup):
        """バックアップフォルダが作成されることを確認"""
        with patch('PyQt6.QtWidgets.QMessageBox.warning'), \
             patch('PyQt6.QtWidgets.QMessageBox.critical'):
            _, backup_path = backup_setup['manager'].perform_backup()

        assert backup_path is not None
        assert Path(backup_path).exists()

    def test_backup_clears_processed_jpgs(self, backup_setup):
        """processedフォルダのJPGが削除されることを確認"""
        proc_img = add_jpg(backup_setup['processed'], 'debug.jpg')

        with patch('PyQt6.QtWidgets.QMessageBox.warning'), \
             patch('PyQt6.QtWidgets.QMessageBox.critical'):
            backup_setup['manager'].perform_backup()

        assert not proc_img.exists()

    def test_backup_missing_folder_skipped(self, backup_setup):
        """存在しないフォルダはスキップされることを確認"""
        shutil.rmtree(backup_setup['right_iclsize'])
        add_jpg(backup_setup['left_iclsize'], 'l1.jpg')

        with patch('PyQt6.QtWidgets.QMessageBox.warning'), \
             patch('PyQt6.QtWidgets.QMessageBox.critical'):
            total, _ = backup_setup['manager'].perform_backup()

        assert total == 1

    def test_backup_returns_zero_on_error(self, backup_setup):
        """OSErrorが発生した場合に(0, None)を返すことを確認"""
        with patch.object(backup_setup['manager'], '_create_backup_folder',
                          side_effect=OSError('disk full')), \
             patch('PyQt6.QtWidgets.QMessageBox.critical'):
            total, path = backup_setup['manager'].perform_backup()

        assert total == 0
        assert path is None


class TestRestoreFromBackup:
    """restore_from_backup のテスト"""

    def test_returns_zero_when_no_backup(self, backup_setup):
        """バックアップが存在しない場合に0を返すことを確認"""
        result = backup_setup['manager'].restore_from_backup()
        assert result == 0

    def test_restores_files_from_backup(self, backup_setup):
        """バックアップからファイルが復元されることを確認"""
        add_jpg(backup_setup['right_iclsize'], 'r1.jpg')

        with patch('PyQt6.QtWidgets.QMessageBox.warning'), \
             patch('PyQt6.QtWidgets.QMessageBox.critical'):
            backup_setup['manager'].perform_backup(delete_source=False)
            restored = backup_setup['manager'].restore_from_backup()

        assert restored >= 1

    def test_restore_overwrites_existing_files(self, backup_setup):
        """復元時に既存ファイルが上書きされることを確認"""
        img = add_jpg(backup_setup['right_iclsize'], 'r1.jpg')
        img.write_bytes(b'original')

        with patch('PyQt6.QtWidgets.QMessageBox.warning'), \
             patch('PyQt6.QtWidgets.QMessageBox.critical'):
            backup_setup['manager'].perform_backup(delete_source=False)
            img.write_bytes(b'changed')
            backup_setup['manager'].restore_from_backup()

        assert img.exists()

    def test_restore_returns_zero_on_error(self, backup_setup):
        """OSErrorが発生した場合に0を返すことを確認"""
        # バックアップを作成してから壊す
        add_jpg(backup_setup['right_iclsize'], 'r1.jpg')

        with patch('PyQt6.QtWidgets.QMessageBox.warning'), \
             patch('PyQt6.QtWidgets.QMessageBox.critical'):
            backup_setup['manager'].perform_backup(delete_source=False)

        with patch.object(backup_setup['manager'], '_backup_images',
                          side_effect=OSError('io error')), \
             patch('PyQt6.QtWidgets.QMessageBox.critical'):
            result = backup_setup['manager'].restore_from_backup()

        assert result == 0

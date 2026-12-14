from collections.abc import Iterator
from pathlib import Path
from typing import cast
from unittest.mock import MagicMock, patch

import pytest
from PyQt6.QtWidgets import QApplication, QGroupBox, QMessageBox, QPushButton

from app.main_window import MainWindow
from utils.config_manager import ConfigManager


def make_main_window(tmp_path):
    """MainWindowインスタンスをモックで生成する"""
    mock_cm = MagicMock()
    cast(MagicMock, mock_cm.config.get).return_value = str(tmp_path)

    mock_bm = MagicMock()
    mock_image_service = MagicMock()

    window = MainWindow.__new__(MainWindow)
    window.config_manager = mock_cm
    window.backup_manager = mock_bm
    window.image_service = mock_image_service

    return window


class TestImportImages:
    """import_images のテスト"""

    def test_shows_completion_message_on_success(self, tmp_path):
        """移動成功時に完了メッセージが表示されることを確認"""
        window = make_main_window(tmp_path)
        cast(MagicMock, window.image_service.move_from_desktop).return_value = 3

        with patch('PyQt6.QtWidgets.QMessageBox.information') as mock_info:
            window.import_images('Right_Real')

        mock_info.assert_called_once()

    def test_shows_warning_when_destination_missing(self, tmp_path):
        """FileNotFoundError 発生時に warning が表示されることを確認"""
        window = make_main_window(tmp_path)
        cast(MagicMock, window.image_service.move_from_desktop).side_effect = FileNotFoundError('no dir')

        with patch('PyQt6.QtWidgets.QMessageBox.warning') as mock_warn:
            window.import_images('Right_Real')

        mock_warn.assert_called_once()

    def test_shows_critical_on_permission_error(self, tmp_path):
        """PermissionError 発生時に critical ダイアログが表示されることを確認"""
        window = make_main_window(tmp_path)
        cast(MagicMock, window.image_service.move_from_desktop).side_effect = PermissionError('denied')

        with patch('PyQt6.QtWidgets.QMessageBox.critical') as mock_crit:
            window.import_images('Right_Real')

        mock_crit.assert_called_once()


class TestExtractData:
    """extract_data のテスト"""

    def test_calls_extraction_service(self, tmp_path):
        """ExtractionService.run が呼び出されることを確認"""
        window = make_main_window(tmp_path)

        mock_progress = MagicMock()
        mock_service = MagicMock()

        with patch('service.extraction_service.ExtractionService', return_value=mock_service), \
             patch('app.main_window.QProgressDialog', return_value=mock_progress), \
             patch('app.main_window.QMessageBox.information'):

            window.extract_data()

        mock_service.run.assert_called_once()

    def test_shows_error_on_exception(self, tmp_path):
        """例外発生時にcriticalダイアログが表示されることを確認"""
        window = make_main_window(tmp_path)

        with patch('app.main_window.QProgressDialog', side_effect=RuntimeError('oops')), \
             patch('app.main_window.QMessageBox.critical') as mock_crit:

            window.extract_data()

        mock_crit.assert_called_once()

    @pytest.mark.parametrize(('run_error', 'message_method'), [
        (None, 'information'),
        (RuntimeError('oops'), 'critical'),
    ])
    def test_progress_closed_before_message(self, tmp_path, run_error, message_method):
        """成功時も失敗時も、メッセージより先に進捗ダイアログが閉じることを確認"""
        window = make_main_window(tmp_path)
        calls = MagicMock()

        with patch('service.extraction_service.ExtractionService') as mock_service, \
             patch('app.main_window.QProgressDialog', return_value=calls.progress), \
             patch(f'app.main_window.QMessageBox.{message_method}', calls.message):
            mock_service.return_value.run.side_effect = run_error
            window.extract_data()

        call_names = [c[0] for c in calls.mock_calls]
        assert call_names.index('progress.close') < call_names.index('message')


class TestGenerateOrderForm:
    """generate_order_form のテスト"""

    def test_shows_success_when_no_error(self, tmp_path):
        """import_data()が正常に終わった場合に完了メッセージが表示されることを確認"""
        window = make_main_window(tmp_path)

        with patch('app.main_window.csv_data_importer'), \
             patch('PyQt6.QtWidgets.QMessageBox.information') as mock_info:
            window.generate_order_form()

        mock_info.assert_called_once()

    def test_shows_cause_on_error(self, tmp_path):
        """import_data()の例外の内容が画面に表示されることを確認"""
        window = make_main_window(tmp_path)

        with patch('app.main_window.csv_data_importer') as mock_importer, \
             patch('PyQt6.QtWidgets.QMessageBox.critical') as mock_crit:
            mock_importer.import_data.side_effect = ValueError('検査データがありません')
            window.generate_order_form()

        assert '検査データがありません' in mock_crit.call_args.args[2]


class TestDeleteImages:
    """delete_images のテスト"""

    def test_yes_reply_triggers_backup(self, tmp_path):
        """確認ダイアログでYesを選択するとバックアップが実行されることを確認"""
        window = make_main_window(tmp_path)
        cast(MagicMock, window.backup_manager.perform_backup).return_value = (3, [])

        with patch('PyQt6.QtWidgets.QMessageBox.question',
                   return_value=MagicMock()) as mock_question, \
             patch('PyQt6.QtWidgets.QMessageBox.information'):

            from PyQt6.QtWidgets import QMessageBox
            mock_question.return_value = QMessageBox.StandardButton.Yes
            window.delete_images()

        cast(MagicMock, window.backup_manager.perform_backup).assert_called_once_with(delete_source=True)

    def test_no_reply_skips_backup(self, tmp_path):
        """確認ダイアログでNoを選択するとバックアップが実行されないことを確認"""
        window = make_main_window(tmp_path)

        with patch('PyQt6.QtWidgets.QMessageBox.question') as mock_question:
            from PyQt6.QtWidgets import QMessageBox
            mock_question.return_value = QMessageBox.StandardButton.No
            window.delete_images()

        cast(MagicMock, window.backup_manager.perform_backup).assert_not_called()


class TestBackupErrors:
    """バックアップと復元の失敗を画面に表示するテスト"""

    @pytest.mark.parametrize(('action', 'method'), [
        ('delete_images', 'perform_backup'),
        ('restore_backup', 'restore_from_backup'),
        ('close_application', 'perform_backup'),
    ])
    def test_shows_failed_files_once(self, tmp_path, action, method):
        """失敗したファイルの一覧が1つの警告にまとめて表示されることを確認"""
        window = make_main_window(tmp_path)
        getattr(window.backup_manager, method).return_value = (0, ['1.jpg: denied', '2.jpg: denied'])

        with patch.object(QMessageBox, 'question', return_value=QMessageBox.StandardButton.Yes), \
             patch.object(QMessageBox, 'information') as mock_info, \
             patch.object(QMessageBox, 'warning') as mock_warn, \
             patch.object(MainWindow, 'close'):
            getattr(window, action)()

        mock_warn.assert_called_once()
        assert '1.jpg: denied\n2.jpg: denied' in mock_warn.call_args.args[2]
        mock_info.assert_not_called()

    def test_close_is_cancelled_when_backup_fails(self, tmp_path):
        """バックアップ自体に失敗した場合は、エラーを表示して終了しないことを確認"""
        window = make_main_window(tmp_path)
        cast(MagicMock, window.backup_manager.perform_backup).side_effect = PermissionError('in use')

        with patch.object(QMessageBox, 'question', return_value=QMessageBox.StandardButton.Yes), \
             patch.object(QMessageBox, 'critical') as mock_crit, \
             patch.object(MainWindow, 'close') as mock_close:
            window.close_application()

        mock_crit.assert_called_once()
        mock_close.assert_not_called()


class TestDeleteCsvWithImages:
    """画像の削除にあわせたCSVの削除のテスト"""

    @pytest.fixture
    def window(self, qapp: QApplication, config_ini: ConfigManager, tmp_image_dirs: dict[str, Path]) -> MainWindow:
        """画像とCSVがある状態の、実際の画面"""
        output_path = config_ini.get_path('output_path')
        for file_path in (tmp_image_dirs['Right_Real'] / '1.jpg', output_path / 'Real_data.csv',
                          output_path / 'ICLSIZE_data.csv'):
            file_path.touch()
        return MainWindow(config_ini)

    @pytest.mark.parametrize('action', ['delete_images', 'close_application'])
    @pytest.mark.parametrize(('reply', 'remains'), [
        (QMessageBox.StandardButton.Yes, False),
        (QMessageBox.StandardButton.No, True),
    ])
    def test_csv_deleted_only_with_images(self, window, tmp_path, tmp_image_dirs, action, reply, remains):
        """「はい」なら画像とCSVの両方が消え、「いいえ」ならどちらも残ることを確認"""
        with patch.object(QMessageBox, 'question', return_value=reply), \
             patch.object(QMessageBox, 'information'):
            getattr(window, action)()

        for file_path in (tmp_image_dirs['Right_Real'] / '1.jpg', tmp_path / 'Real_data.csv',
                          tmp_path / 'ICLSIZE_data.csv'):
            assert file_path.exists() == remains

    @pytest.mark.parametrize('action', ['delete_images', 'close_application'])
    def test_images_remain_when_csv_is_in_use(self, window, tmp_image_dirs, action):
        """CSVを削除できない場合は、エラーを表示して画像を残し、終了もしないことを確認"""
        with patch.object(QMessageBox, 'question', return_value=QMessageBox.StandardButton.Yes), \
             patch('service.extraction_service.ExtractionService.delete_csv_files',
                   side_effect=PermissionError('in use')), \
             patch.object(QMessageBox, 'critical') as mock_crit, \
             patch.object(MainWindow, 'close') as mock_close:
            getattr(window, action)()

        mock_crit.assert_called_once()
        mock_close.assert_not_called()
        assert (tmp_image_dirs['Right_Real'] / '1.jpg').exists()


class TestButtons:
    """画面のボタンのテスト"""

    @pytest.fixture
    def window(self, qapp: QApplication, config_ini: ConfigManager) -> Iterator[MainWindow]:
        """ボタンから呼ばれる処理をモックにした、実際の画面"""
        handlers = ('import_images', 'view_images', 'return_to_desktop', 'open_image_folder', 'extract_data',
                    'generate_order_form', 'delete_images', 'restore_backup', 'close_application')
        with patch.multiple(MainWindow, **{name: MagicMock() for name in handlers}):
            yield MainWindow(config_ini)

    @pytest.mark.parametrize(('section_title', 'handler'), [
        ('デスクトップ上の画像取り込み', 'import_images'),
        ('検査画像表示', 'view_images'),
    ])
    def test_folder_buttons_pass_folder_type(self, window: MainWindow, section_title: str, handler: str) -> None:
        """4つのボタンがそれぞれ対応するフォルダの種類を渡すことを確認"""
        section = next(box for box in window.findChildren(QGroupBox) if box.title() == section_title)
        expected = {'右眼 Real': 'Right_Real', '左眼 Real': 'Left_Real',
                    '右眼 ICLSIZE': 'Right_ICLSIZE', '左眼 ICLSIZE': 'Left_ICLSIZE'}
        buttons = section.findChildren(QPushButton)
        assert {button.text() for button in buttons} == set(expected)
        for button in buttons:
            button.click()
            assert getattr(window, handler).call_args.args == (expected[button.text()],)

    @pytest.mark.parametrize(('text', 'handler'), [
        ('画像をデスクトップに戻す', 'return_to_desktop'),
        ('画像フォルダを開く', 'open_image_folder'),
        ('検査データ抽出', 'extract_data'),
        ('計算用ファイル作成', 'generate_order_form'),
        ('検査画像削除', 'delete_images'),
        ('バックアップ復元', 'restore_backup'),
        ('終了', 'close_application'),
    ])
    def test_other_buttons_call_handler(self, window: MainWindow, text: str, handler: str) -> None:
        """各ボタンが対応する処理を1回呼ぶことを確認"""
        next(button for button in window.findChildren(QPushButton) if button.text() == text).click()
        getattr(window, handler).assert_called_once()

from typing import cast
from unittest.mock import MagicMock, patch


def make_main_window(tmp_path):
    """MainWindowインスタンスをモックで生成する"""
    from app.main_window import MainWindow

    mock_cm = MagicMock()
    cast(MagicMock, mock_cm.config.get).return_value = str(tmp_path)

    mock_bm = MagicMock()
    mock_image_service = MagicMock()

    window = MainWindow.__new__(MainWindow)
    window.config_manager = mock_cm
    window.backup_manager = mock_bm
    window.image_service = mock_image_service

    # ボタンモックを設定
    for attr in ['right_real_btn', 'left_real_btn', 'right_iclsize_btn', 'left_iclsize_btn',
                 'return_desktop_btn', 'open_folder_btn', 'extract_data_btn', 'generate_order_btn',
                 'view_right_real_btn', 'view_left_real_btn', 'view_right_iclsize_btn',
                 'view_left_iclsize_btn', 'delete_images_btn', 'restore_backup_btn', 'close_btn']:
        setattr(window, attr, MagicMock())

    return window


class TestGetPrefixFromPath:
    """get_prefix_from_path のテスト"""

    def test_returns_correct_prefix(self):
        """正しいプレフィックスが返ることを確認"""
        from service.image_management_service import get_prefix_from_path
        result = get_prefix_from_path('/root/Parent/Child')
        assert result == 'Parent_Child_'

    def test_prefix_ends_with_underscore(self):
        """プレフィックスが_で終わることを確認"""
        from service.image_management_service import get_prefix_from_path
        result = get_prefix_from_path('/a/b/c')
        assert result.endswith('_')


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


class TestGenerateOrderForm:
    """generate_order_form のテスト"""

    def test_shows_success_on_true_result(self, tmp_path):
        """import_data()がTrueを返す場合に完了メッセージが表示されることを確認"""
        window = make_main_window(tmp_path)

        with patch('app.main_window.csv_data_importer') as mock_importer, \
             patch('PyQt6.QtWidgets.QMessageBox.information') as mock_info:
            mock_importer.import_data.return_value = True
            window.generate_order_form()

        mock_info.assert_called_once()

    def test_shows_warning_on_false_result(self, tmp_path):
        """import_data()がFalseを返す場合にwarningが表示されることを確認"""
        window = make_main_window(tmp_path)

        with patch('app.main_window.csv_data_importer') as mock_importer, \
             patch('PyQt6.QtWidgets.QMessageBox.warning') as mock_warn:
            mock_importer.import_data.return_value = False
            window.generate_order_form()

        mock_warn.assert_called_once()


class TestDeleteImages:
    """delete_images のテスト"""

    def test_yes_reply_triggers_backup(self, tmp_path):
        """確認ダイアログでYesを選択するとバックアップが実行されることを確認"""
        window = make_main_window(tmp_path)
        cast(MagicMock, window.backup_manager.perform_backup).return_value = (3, str(tmp_path / 'backup'))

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


class TestConnectSignals:
    """connect_signals のテスト"""

    def test_all_buttons_have_signals_connected(self, tmp_path):
        """全ボタンのシグナルが接続されることを確認"""
        window = make_main_window(tmp_path)
        window.connect_signals()

        for btn_name in ['right_real_btn', 'left_real_btn', 'right_iclsize_btn', 'left_iclsize_btn',
                         'return_desktop_btn', 'open_folder_btn', 'extract_data_btn', 'generate_order_btn',
                         'view_right_real_btn', 'view_left_real_btn', 'view_right_iclsize_btn',
                         'view_left_iclsize_btn', 'delete_images_btn', 'restore_backup_btn', 'close_btn']:
            btn = getattr(window, btn_name)
            btn.clicked.connect.assert_called_once()

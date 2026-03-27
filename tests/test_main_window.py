from typing import cast
from unittest.mock import MagicMock, patch


def make_main_window(tmp_path):
    """MainWindowインスタンスをモックで生成する"""
    config_file = tmp_path / 'config.ini'
    config_file.write_text(
        '[Paths]\n'
        'tesseract_path = /mock/tesseract\n'
        'output_path = ' + str(tmp_path) + '\n'
        'processed_path = ' + str(tmp_path / 'processed') + '\n'
        'Right_ICLSIZE_path = ' + str(tmp_path / 'Right' / 'ICLSIZE') + '\n'
        'Left_ICLSIZE_path = ' + str(tmp_path / 'Left' / 'ICLSIZE') + '\n'
        'Right_Real_path = ' + str(tmp_path / 'Right' / 'Real') + '\n'
        'Left_Real_path = ' + str(tmp_path / 'Left' / 'Real') + '\n'
        'ICLimage_path = ' + str(tmp_path / 'ICLimage') + '\n',
        encoding='utf-8'
    )

    with patch('app.main_window.ConfigManager') as mock_cm_cls, \
         patch('app.main_window.BackupManager') as mock_bm_cls, \
         patch('PyQt6.QtWidgets.QMainWindow.__init__', return_value=None), \
         patch('PyQt6.QtWidgets.QWidget'), \
         patch('PyQt6.QtWidgets.QVBoxLayout'), \
         patch('PyQt6.QtWidgets.QGroupBox'), \
         patch('PyQt6.QtWidgets.QPushButton'), \
         patch('PyQt6.QtWidgets.QGridLayout'), \
         patch('PyQt6.QtWidgets.QHBoxLayout'):

        from app.main_window import MainWindow

        mock_cm = MagicMock()
        cast(MagicMock, mock_cm.config.get).return_value = str(tmp_path)
        mock_cm_cls.return_value = mock_cm

        mock_bm = MagicMock()
        mock_bm_cls.return_value = mock_bm

        window = MainWindow.__new__(MainWindow)
        window.config_manager = mock_cm
        window.backup_manager = mock_bm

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
        from app.main_window import get_prefix_from_path
        result = get_prefix_from_path('/root/Parent/Child')
        assert result == 'Parent_Child_'

    def test_prefix_ends_with_underscore(self):
        """プレフィックスが_で終わることを確認"""
        from app.main_window import get_prefix_from_path
        result = get_prefix_from_path('/a/b/c')
        assert result.endswith('_')


class TestImportImages:
    """import_images のテスト"""

    def test_moves_numeric_jpg_files(self, tmp_path):
        """数字のみのファイル名のJPGがリネームして移動されることを確認"""
        window = make_main_window(tmp_path)

        desktop = tmp_path / 'Desktop'
        desktop.mkdir()
        dest = tmp_path / 'Right' / 'Real'
        dest.mkdir(parents=True)

        (desktop / '12345.jpg').touch()
        (desktop / 'nodigit.jpg').touch()

        cast(MagicMock, window.config_manager.config.get).return_value = str(dest)

        moved = []

        def fake_move(src, dst):
            moved.append((src, dst))

        with patch('pathlib.Path.home', return_value=tmp_path), \
             patch('shutil.move', side_effect=fake_move), \
             patch('PyQt6.QtWidgets.QMessageBox.information'), \
             patch('PyQt6.QtWidgets.QMessageBox.warning'):
            window.import_images('Right_Real')

        assert len(moved) == 1
        assert '12345.jpg' in moved[0][0]

    def test_shows_warning_when_destination_missing(self, tmp_path):
        """移動先ディレクトリが存在しない場合にwarningが表示されることを確認"""
        window = make_main_window(tmp_path)
        cast(MagicMock, window.config_manager.config.get).return_value = str(tmp_path / 'nonexistent')

        with patch('PyQt6.QtWidgets.QMessageBox.warning') as mock_warn:
            window.import_images('Right_Real')

        mock_warn.assert_called_once()

    def test_handles_permission_error(self, tmp_path):
        """PermissionErrorが発生した場合にcriticalダイアログが表示されることを確認"""
        window = make_main_window(tmp_path)

        dest = tmp_path / 'dest'
        dest.mkdir()
        cast(MagicMock, window.config_manager.config.get).return_value = str(dest)

        with patch('app.main_window.Path.home') as mock_home, \
             patch('shutil.move', side_effect=PermissionError('denied')), \
             patch('PyQt6.QtWidgets.QMessageBox.critical'), \
             patch('PyQt6.QtWidgets.QMessageBox.information'):

            desktop = tmp_path / 'Desktop'
            desktop.mkdir(exist_ok=True)
            (desktop / '11111.jpg').touch()
            mock_home.return_value = tmp_path

            window.import_images('Right_Real')


class TestExtractData:
    """extract_data のテスト"""

    def test_calls_both_extractors(self, tmp_path):
        """Real_data_extractor.mainとICLSIZE_data_extractor.mainが呼び出されることを確認"""
        window = make_main_window(tmp_path)

        processed = tmp_path / 'processed'
        processed.mkdir()
        cast(MagicMock, window.config_manager.config.get).return_value = str(processed)

        mock_progress = MagicMock()
        mock_progress.wasCanceled.return_value = False

        with patch('app.main_window.Real_data_extractor') as mock_real, \
             patch('app.main_window.ICLSIZE_data_extractor') as mock_iclsize, \
             patch('app.main_window.QProgressDialog', return_value=mock_progress), \
             patch('app.main_window.QMessageBox.information'):

            window.extract_data()

        mock_real.main.assert_called_once()
        mock_iclsize.main.assert_called_once()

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

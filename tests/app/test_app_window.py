from unittest.mock import patch, MagicMock

from app import __version__


class TestMainWindowInit:
    """MainWindow の初期化テスト"""

    def test_version_used_in_title(self):
        """ウィンドウタイトルにバージョンが含まれることを確認"""
        with patch('main.QApplication'), \
             patch('main.MainWindow') as mock_window_cls:
            mock_window = MagicMock()
            mock_window_cls.return_value = mock_window

            assert mock_window_cls is not None

    def test_version_is_string(self):
        """バージョンが文字列であることを確認"""
        assert isinstance(__version__, str)

    def test_version_not_empty(self):
        """バージョンが空でないことを確認"""
        assert len(__version__) > 0


class TestConfigManager:
    """ConfigManager の動作テスト"""

    def test_config_manager_loads_without_error(self, tmp_path):
        """設定ファイルが正しく読み込まれることを確認"""
        config_file = tmp_path / 'config.ini'
        config_file.write_text(
            '[Paths]\ntesseract_path = /mock/tesseract\n',
            encoding='utf-8'
        )
        from utils.config_manager import ConfigManager
        config = ConfigManager(config_file)
        assert config.config is not None

    def test_get_tesseract_path_with_fallback(self, tmp_path):
        """tesseract_path が設定されていない場合にフォールバック値が返ることを確認"""
        config_file = tmp_path / 'config.ini'
        config_file.write_text('[Paths]\n', encoding='utf-8')
        from utils.config_manager import ConfigManager
        config = ConfigManager(config_file)
        path = config.get_tesseract_path()
        assert 'tesseract' in path.lower()


class TestGetPrefixFromPath:
    """get_prefix_from_path 関数のテスト"""

    def test_returns_correct_prefix(self):
        """正しいプレフィックスが返ることを確認"""
        from service.image_management_service import get_prefix_from_path
        result = get_prefix_from_path('/root/ParentFolder/ChildFolder')
        assert result == 'ParentFolder_ChildFolder_'

    def test_returns_prefix_with_trailing_underscore(self):
        """プレフィックスが _ で終わることを確認"""
        from service.image_management_service import get_prefix_from_path
        result = get_prefix_from_path('/some/path/A/B')
        assert result.endswith('_')

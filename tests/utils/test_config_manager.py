import pytest

from utils.config_manager import ConfigManager


class TestLoadConfig:
    """load_config のテスト"""

    def test_loads_utf8_file(self, tmp_path):
        """UTF-8ファイルを正常に読み込めることを確認"""
        config_file = tmp_path / 'config.ini'
        config_file.write_text('[Paths]\ntesseract_path = /mock/tesseract\n', encoding='utf-8')
        config = ConfigManager(config_file)
        assert config.config is not None
        assert config.config.get('Paths', 'tesseract_path') == '/mock/tesseract'

    def test_raises_on_missing_file(self):
        """設定ファイルが存在しない場合にFileNotFoundErrorを送出することを確認"""
        with pytest.raises(FileNotFoundError):
            ConfigManager('/nonexistent/config.ini')

    def test_empty_config_file(self, tmp_path):
        """空の設定ファイルでも例外を送出しないことを確認"""
        config_file = tmp_path / 'config.ini'
        config_file.write_text('', encoding='utf-8')
        config = ConfigManager(config_file)
        assert config.config is not None


class TestGetPath:
    """get_path のテスト"""

    def test_returns_path_for_existing_key(self, tmp_path):
        """存在するキーに対してPathオブジェクトを返すことを確認"""
        config_file = tmp_path / 'config.ini'
        config_file.write_text(
            '[Paths]\noutput_path = /some/output\n', encoding='utf-8'
        )
        config = ConfigManager(config_file)
        result = config.get_path('output_path')
        from pathlib import Path
        assert result == Path('/some/output')

    def test_raises_on_missing_key(self, tmp_path):
        """存在しないキーに対して例外を送出することを確認"""
        config_file = tmp_path / 'config.ini'
        config_file.write_text('[Paths]\n', encoding='utf-8')
        config = ConfigManager(config_file)
        with pytest.raises(Exception):
            config.get_path('nonexistent_key')


class TestGetTesseractPath:
    """get_tesseract_path のテスト"""

    def test_returns_configured_path(self, tmp_path):
        """設定済みパスを返すことを確認"""
        config_file = tmp_path / 'config.ini'
        config_file.write_text(
            '[Paths]\ntesseract_path = /custom/tesseract\n', encoding='utf-8'
        )
        config = ConfigManager(config_file)
        assert config.get_tesseract_path() == '/custom/tesseract'

    def test_returns_fallback_when_not_configured(self, tmp_path):
        """tesseract_pathが未設定の場合にフォールバック値を返すことを確認"""
        config_file = tmp_path / 'config.ini'
        config_file.write_text('[Paths]\n', encoding='utf-8')
        config = ConfigManager(config_file)
        path = config.get_tesseract_path()
        assert 'tesseract' in path.lower()

    def test_returns_string(self, tmp_path):
        """戻り値が文字列であることを確認"""
        config_file = tmp_path / 'config.ini'
        config_file.write_text(
            '[Paths]\ntesseract_path = /mock/tesseract\n', encoding='utf-8'
        )
        config = ConfigManager(config_file)
        assert isinstance(config.get_tesseract_path(), str)

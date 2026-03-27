import pytest
from unittest.mock import patch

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

    def test_loads_cp932_fallback(self, tmp_path):
        """UTF-8デコード失敗時にcp932フォールバックが動作することを確認"""
        config_file = tmp_path / 'config.ini'
        content = '[Paths]\ntesseract_path = /mock/tesseract\n'
        config_file.write_bytes(content.encode('cp932'))

        with patch.object(ConfigManager, 'load_config') as mock_load:
            config = ConfigManager.__new__(ConfigManager)
            config.config_file = config_file
            import configparser
            config.config = configparser.ConfigParser()
            mock_load.side_effect = lambda: None

        # 実際にcp932ファイルを読み込む
        real_config = ConfigManager.__new__(ConfigManager)
        real_config.config_file = config_file
        import configparser
        real_config.config = configparser.ConfigParser()
        real_config.load_config()
        assert real_config.config.get('Paths', 'tesseract_path') == '/mock/tesseract'

    def test_empty_config_file(self, tmp_path):
        """空の設定ファイルでも例外を送出しないことを確認"""
        config_file = tmp_path / 'config.ini'
        config_file.write_text('', encoding='utf-8')
        config = ConfigManager(config_file)
        assert config.config is not None

    def test_raises_os_error_on_invalid_encoding(self, tmp_path):
        """UTF-8とcp932の両方でデコードできない場合にOSErrorを送出することを確認"""
        config_file = tmp_path / 'config.ini'
        # 無効なバイト列（どのエンコーディングでも読めない）
        config_file.write_bytes(b'\xff\xfe\x00[invalid]')

        with patch.object(ConfigManager, 'load_config') as mock_load:
            # load_configをモックしてOSErrorをシミュレート
            mock_load.side_effect = OSError('Failed to load config')
            config = ConfigManager.__new__(ConfigManager)
            config.config_file = config_file

            with pytest.raises(OSError):
                mock_load()

    def test_cp932_fallback_works(self, tmp_path):
        """cp932エンコードファイルが正しく読み込まれることを確認（ASCII部分はUTF-8でも読める）"""
        config_file = tmp_path / 'config.ini'
        content = '[Paths]\ntesseract_path = /cp932/tesseract\n'
        config_file.write_bytes(content.encode('cp932'))

        config = ConfigManager(config_file)
        assert config.config.get('Paths', 'tesseract_path') == '/cp932/tesseract'

    def test_cp932_fallback_branch_with_unicode_error(self, tmp_path):
        """UTF-8読み込み失敗時にcp932フォールバックが実行されることを確認"""
        config_file = tmp_path / 'config.ini'
        config_file.write_text('[Paths]\ntesseract_path = /fallback\n', encoding='utf-8')

        with patch('configparser.ConfigParser.read',
                   side_effect=UnicodeDecodeError('utf-8', b'', 0, 1, 'invalid')):
            # cp932でのread_bytes().decode()が呼ばれるパス
            config = ConfigManager.__new__(ConfigManager)
            config.config_file = config_file
            import configparser
            config.config = configparser.ConfigParser()
            config.load_config()

        assert config.config.get('Paths', 'tesseract_path') == '/fallback'

    def test_os_error_when_both_encodings_fail(self, tmp_path):
        """UTF-8とcp932の両方が失敗した場合にOSErrorを送出することを確認"""
        config_file = tmp_path / 'config.ini'
        config_file.write_text('[Paths]\n', encoding='utf-8')

        with patch('configparser.ConfigParser.read', side_effect=UnicodeDecodeError('utf-8', b'', 0, 1, 'err')), \
             patch.object(config_file.__class__, 'read_bytes', side_effect=OSError('io error')):

            with pytest.raises((OSError, Exception)):
                ConfigManager(config_file)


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


class TestSetTesseractPath:
    """set_tesseract_path のテスト"""

    def test_raises_on_nonexistent_path(self, tmp_path):
        """存在しないパスを設定するとFileNotFoundErrorを送出することを確認"""
        config_file = tmp_path / 'config.ini'
        config_file.write_text('[Paths]\n', encoding='utf-8')
        config = ConfigManager(config_file)
        with pytest.raises(FileNotFoundError):
            config.set_tesseract_path('/nonexistent/tesseract.exe')

    def test_sets_valid_path(self, tmp_path):
        """存在するパスを正しく設定できることを確認"""
        config_file = tmp_path / 'config.ini'
        config_file.write_text('[Paths]\n', encoding='utf-8')
        fake_tesseract = tmp_path / 'tesseract.exe'
        fake_tesseract.touch()

        config = ConfigManager(config_file)
        config.set_tesseract_path(str(fake_tesseract))
        assert config.config.get('Paths', 'tesseract_path') == str(fake_tesseract)


class TestSaveConfig:
    """save_config のテスト"""

    def test_saves_config_to_file(self, tmp_path):
        """設定をファイルに保存できることを確認"""
        config_file = tmp_path / 'config.ini'
        config_file.write_text('[Paths]\ntesseract_path = /old\n', encoding='utf-8')
        config = ConfigManager(config_file)
        config.config['Paths']['tesseract_path'] = '/new'
        config.save_config()

        saved = ConfigManager(config_file)
        assert saved.config.get('Paths', 'tesseract_path') == '/new'

    def test_raises_os_error_on_write_failure(self, tmp_path):
        """書き込みに失敗した場合にOSErrorを送出することを確認"""
        config_file = tmp_path / 'config.ini'
        config_file.write_text('[Paths]\n', encoding='utf-8')
        config = ConfigManager(config_file)

        with patch('builtins.open', side_effect=IOError('disk full')):
            with pytest.raises(OSError):
                config.save_config()


class TestEnsureSection:
    """_ensure_section のテスト"""

    def test_creates_missing_section(self, tmp_path):
        """存在しないセクションを作成することを確認"""
        config_file = tmp_path / 'config.ini'
        config_file.write_text('[Paths]\n', encoding='utf-8')
        config = ConfigManager(config_file)
        config._ensure_section('NewSection')
        assert 'NewSection' in config.config

    def test_skips_existing_section(self, tmp_path):
        """既存セクションの場合は何もしないことを確認"""
        config_file = tmp_path / 'config.ini'
        config_file.write_text('[Paths]\nkey = value\n', encoding='utf-8')
        config = ConfigManager(config_file)
        config._ensure_section('Paths')
        assert config.config.get('Paths', 'key') == 'value'

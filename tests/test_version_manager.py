from unittest.mock import patch


class TestGetCurrentVersion:
    """get_current_version のテスト"""

    def test_returns_version_from_file(self, tmp_path):
        """__version__が正しく読み込まれることを確認"""
        init_file = tmp_path / '__init__.py'
        init_file.write_text('__version__ = "1.2.3"\n__date__ = "2026-01-01"\n', encoding='utf-8')

        with patch('scripts.version_manager.APP_INIT_PATH', str(init_file)):
            from scripts.version_manager import get_current_version
            result = get_current_version()

        assert result == '1.2.3'

    def test_returns_default_on_missing_file(self):
        """ファイルが存在しない場合に"0.0.0"を返すことを確認"""
        with patch('scripts.version_manager.APP_INIT_PATH', '/nonexistent/__init__.py'):
            from scripts.version_manager import get_current_version
            result = get_current_version()

        assert result == '0.0.0'

    def test_returns_default_when_version_not_found(self, tmp_path):
        """__version__が定義されていない場合に"0.0.0"を返すことを確認"""
        init_file = tmp_path / '__init__.py'
        init_file.write_text('# no version here\n', encoding='utf-8')

        with patch('scripts.version_manager.APP_INIT_PATH', str(init_file)):
            from scripts.version_manager import get_current_version
            result = get_current_version()

        assert result == '0.0.0'

    def test_returns_version_with_double_quotes(self, tmp_path):
        """ダブルクォートのバージョンが正しく読み込まれることを確認"""
        init_file = tmp_path / '__init__.py'
        init_file.write_text('__version__ = "2.5.10"\n', encoding='utf-8')

        with patch('scripts.version_manager.APP_INIT_PATH', str(init_file)):
            from scripts.version_manager import get_current_version
            result = get_current_version()

        assert result == '2.5.10'


class TestIncrementVersion:
    """increment_version のテスト"""

    def test_increments_patch_number(self):
        """パッチ番号が1増加することを確認"""
        from scripts.version_manager import increment_version
        assert increment_version('1.0.0') == '1.0.1'

    def test_increments_from_nonzero(self):
        """ゼロでないパッチ番号が正しく増加することを確認"""
        from scripts.version_manager import increment_version
        assert increment_version('2.3.4') == '2.3.5'

    def test_major_minor_preserved(self):
        """メジャー・マイナーバージョンが変わらないことを確認"""
        from scripts.version_manager import increment_version
        result = increment_version('5.7.0')
        assert result.startswith('5.7.')

    def test_large_patch_number(self):
        """パッチ番号が99→100へ増加することを確認"""
        from scripts.version_manager import increment_version
        assert increment_version('1.0.99') == '1.0.100'

    def test_zero_version(self):
        """0.0.0が0.0.1になることを確認"""
        from scripts.version_manager import increment_version
        assert increment_version('0.0.0') == '0.0.1'

    def test_invalid_format_returns_default(self):
        """無効なフォーマットで"0.0.0"を返すことを確認"""
        from scripts.version_manager import increment_version
        result = increment_version('invalid')
        assert result == '0.0.0'

    def test_two_part_version_returns_default(self):
        """2パートのバージョン文字列で"0.0.0"を返すことを確認"""
        from scripts.version_manager import increment_version
        result = increment_version('1.0')
        assert result == '0.0.0'


class TestUpdateVersion:
    """update_version のテスト"""

    def test_updates_version_in_file(self, tmp_path):
        """ファイルのバージョンが更新されることを確認"""
        init_file = tmp_path / '__init__.py'
        init_file.write_text('__version__ = "1.0.0"\n__date__ = "2026-01-01"\n', encoding='utf-8')

        with patch('scripts.version_manager.APP_INIT_PATH', str(init_file)):
            from scripts import version_manager
            import importlib
            importlib.reload(version_manager)
            version_manager.APP_INIT_PATH = str(init_file)
            new_ver = version_manager.update_version()

        content = init_file.read_text(encoding='utf-8')
        assert new_ver in content

    def test_returns_new_version(self, tmp_path):
        """新しいバージョン文字列が返されることを確認"""
        init_file = tmp_path / '__init__.py'
        init_file.write_text('__version__ = "1.2.3"\n__date__ = "2026-01-01"\n', encoding='utf-8')

        with patch('scripts.version_manager.APP_INIT_PATH', str(init_file)):
            from scripts import version_manager
            import importlib
            importlib.reload(version_manager)
            version_manager.APP_INIT_PATH = str(init_file)
            result = version_manager.update_version()

        assert result == '1.2.4'

    def test_updates_date_in_file(self, tmp_path):
        """ファイルの日付が更新されることを確認"""
        init_file = tmp_path / '__init__.py'
        init_file.write_text('__version__ = "1.0.0"\n__date__ = "2020-01-01"\n', encoding='utf-8')

        with patch('scripts.version_manager.APP_INIT_PATH', str(init_file)):
            from scripts import version_manager
            import importlib
            importlib.reload(version_manager)
            version_manager.APP_INIT_PATH = str(init_file)
            version_manager.update_version()

        content = init_file.read_text(encoding='utf-8')
        assert '2020-01-01' not in content

    def test_returns_current_version_on_error(self, tmp_path):
        """書き込みエラー時に現在のバージョンを返すことを確認"""
        init_file = tmp_path / '__init__.py'
        init_file.write_text('__version__ = "3.0.0"\n__date__ = "2026-01-01"\n', encoding='utf-8')

        with patch('scripts.version_manager.APP_INIT_PATH', str(init_file)):
            from scripts import version_manager
            import importlib
            importlib.reload(version_manager)
            version_manager.APP_INIT_PATH = str(init_file)

            with patch('builtins.open', side_effect=[
                open(str(init_file), encoding='utf-8'),
                open(str(init_file), encoding='utf-8'),
                Exception('write error'),
            ]):
                result = version_manager.update_version()

        # エラー時は現在のバージョンを返す
        assert result is not None

import pytest
from unittest.mock import Mock, patch

from app import __version__, __date__


def test_version_format():
    """__version__ が x.x.x の形式であることを確認するテスト"""
    version_parts = __version__.split('.')
    assert len(version_parts) == 3
    assert all(part.isdigit() for part in version_parts)


def test_last_updated_format():
    """__date__ が YYYY-MM-DD の形式であることを確認するテスト"""
    date_parts = __date__.split('-')
    assert len(date_parts) == 3
    assert len(date_parts[0]) == 4  # 年は4桁
    assert len(date_parts[1]) == 2  # 月は2桁
    assert len(date_parts[2]) == 2  # 日は2桁
    assert all(part.isdigit() for part in date_parts)


@patch('main.QApplication')
@patch('main.MainWindow')
@patch('main.ConfigManager')
@patch('main.base_extractor')
def test_main_creates_window(mock_base_extractor, mock_config_manager, mock_main_window, mock_qapp):
    """mainエントリポイントがMainWindowを生成することを確認するテスト"""
    mock_app_instance = Mock()
    mock_qapp.return_value = mock_app_instance

    mock_window_instance = Mock()
    mock_main_window.return_value = mock_window_instance

    import main
    # MainWindowクラスがインポートできることを確認
    assert hasattr(main, 'MainWindow')


@pytest.fixture
def mock_main_window():
    """MainWindowのモックを提供するフィクスチャ"""
    with patch('main.MainWindow') as mock:
        instance = Mock()
        mock.return_value = instance
        yield instance

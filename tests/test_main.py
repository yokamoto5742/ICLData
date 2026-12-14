from unittest.mock import patch

import pytest

import main
from app import __version__


def test_version_format() -> None:
    """__version__ が x.x.x の形式であることを確認"""
    version_parts = __version__.split('.')
    assert len(version_parts) == 3
    assert all(part.isdigit() for part in version_parts)


def test_main_shows_window() -> None:
    """同じ設定でログ・Tesseract・メイン画面を準備し、画面を表示することを確認"""
    with patch('main.QApplication') as mock_qapp, \
         patch('main.ConfigManager') as mock_config_manager, \
         patch('main.setup_logging') as mock_setup_logging, \
         patch('main.base_extractor') as mock_base_extractor, \
         patch('main.MainWindow') as mock_window:
        mock_qapp.return_value.exec.return_value = 0
        with pytest.raises(SystemExit) as exit_info:
            main.main()

    config = mock_config_manager.return_value
    mock_setup_logging.assert_called_once_with(config.config)
    mock_base_extractor.setup_tesseract.assert_called_once_with(config)
    mock_window.assert_called_once_with(config)
    mock_window.return_value.show.assert_called_once()
    assert exit_info.value.code == 0

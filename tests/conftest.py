import os
from unittest.mock import MagicMock, patch

import numpy as np
import pandas as pd
import pytest
from PyQt6.QtWidgets import QApplication

# テスト中に実際のウィンドウを表示しない
os.environ['QT_QPA_PLATFORM'] = 'offscreen'


@pytest.fixture(scope='session')
def qapp() -> QApplication:
    """画面部品の生成に必要なQApplication"""
    return QApplication([])


@pytest.fixture
def sample_bgr_image():
    """100×100 BGR numpy配列"""
    return np.ones((100, 100, 3), dtype=np.uint8) * 128


@pytest.fixture
def sample_grayscale_image():
    """100×100 グレースケールnumpy配列"""
    return np.ones((100, 100), dtype=np.uint8) * 128


@pytest.fixture
def mock_config(tmp_path):
    """テスト用ConfigManagerモック（tmp_path内のconfig.ini使用）"""
    with patch('utils.config_manager.ConfigManager.load_config'):
        from utils.config_manager import ConfigManager
        config = ConfigManager.__new__(ConfigManager)
        config.config = MagicMock()
        config.config.get.return_value = str(tmp_path)
        config.config.has_section.return_value = True
        config.get_tesseract_path = MagicMock(return_value='/mock/tesseract')
        yield config


@pytest.fixture
def config_ini(tmp_path):
    """実際のconfig.iniファイルを持つConfigManager"""
    from utils.config_manager import ConfigManager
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
    return ConfigManager(config_file)


@pytest.fixture
def sample_iclsize_df():
    """ICLSIZE測定値のサンプルDataFrame"""
    return pd.DataFrame({
        'ファイル名': ['right.jpg', 'left.jpg'],
        '検査眼': ['R', 'L'],
        '検査日': pd.to_datetime(['2026-01-01', '2026-01-01']),
        'CCT': [500.0, 510.0],
        'WTW': [11.5, 11.6],
        'ACW': [12.0, 12.1],
        'CLR': [600.0, 610.0],
        'ATA': [11.0, 11.1],
        'ACD': [3.0, 3.1],
    })


@pytest.fixture
def sample_real_df():
    """Real測定値のサンプルDataFrame"""
    return pd.DataFrame({
        'ファイル名': ['right.jpg', 'left.jpg'],
        '検査眼': ['R', 'L'],
        '検査日': pd.to_datetime(['2026-01-01', '2026-01-01']),
        'Ks': ['43.5', '43.0'],
        'Kf': ['42.0', '42.5'],
        'CYL': ['-1.5', '-1.0'],
        'Axis': ['90', '85'],
        'AvgK': ['42.75', '42.75'],
        'AA': ['8.0', '8.5'],
        'ACCP': ['41.0', '41.5'],
    })


@pytest.fixture
def tmp_image_dirs(tmp_path):
    """tmp_path内に4フォルダ構造を構築"""
    dirs = {
        'Right_ICLSIZE': tmp_path / 'Right' / 'ICLSIZE',
        'Left_ICLSIZE': tmp_path / 'Left' / 'ICLSIZE',
        'Right_Real': tmp_path / 'Right' / 'Real',
        'Left_Real': tmp_path / 'Left' / 'Real',
    }
    for d in dirs.values():
        d.mkdir(parents=True)
    return dirs

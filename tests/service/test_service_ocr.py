import pytest
import numpy as np
from unittest.mock import patch, MagicMock

from utils.config_manager import ConfigManager


@pytest.fixture
def mock_config(tmp_path):
    """テスト用の ConfigManager モック"""
    with patch('utils.config_manager.ConfigManager.load_config'):
        config = ConfigManager.__new__(ConfigManager)
        config.config = MagicMock()
        config.config.get.return_value = str(tmp_path)
        config.config.has_section.return_value = True
        config.get_tesseract_path = MagicMock(return_value='/mock/tesseract')
        yield config


@pytest.fixture
def sample_roi():
    """テスト用のダミーROI画像 (BGR 3ch)"""
    return np.ones((100, 100, 3), dtype=np.uint8) * 200


class TestPreprocessImage:
    """preprocess_image 関数のテスト"""

    def test_returns_binary_image(self, sample_roi):
        """前処理後の画像が2値画像であることを確認"""
        from service.ICLSIZE_data_extractor import preprocess_image
        result = preprocess_image(sample_roi)
        unique_values = np.unique(result)
        assert all(v in [0, 255] for v in unique_values)

    def test_output_size_is_doubled(self, sample_roi):
        """前処理後の画像サイズが2倍になっていることを確認"""
        from service.ICLSIZE_data_extractor import preprocess_image
        result = preprocess_image(sample_roi)
        assert result.shape[0] == sample_roi.shape[0] * 2
        assert result.shape[1] == sample_roi.shape[1] * 2

    def test_output_is_grayscale(self, sample_roi):
        """前処理後の画像がグレースケール(2次元)であることを確認"""
        from service.ICLSIZE_data_extractor import preprocess_image
        result = preprocess_image(sample_roi)
        assert result.ndim == 2


class TestExtractMeasurements:
    """extract_measurements 関数のテスト"""

    def test_file_not_found_returns_error(self, mock_config):
        """存在しないファイルパスを渡すとエラーキーが含まれることを確認"""
        from service.ICLSIZE_data_extractor import extract_measurements
        result = extract_measurements('/nonexistent/path/image.jpg', 'R', mock_config)
        assert 'エラー' in result

    def test_returns_required_keys(self, mock_config, tmp_path):
        """戻り値の辞書に必要なキーが含まれることを確認"""
        from service.ICLSIZE_data_extractor import extract_measurements
        # 存在しないパスでも辞書構造は返る
        result = extract_measurements(str(tmp_path / 'dummy.jpg'), 'R', mock_config)
        expected_keys = ['ファイル名', '検査眼', '検査日', 'CCT', 'WTW', 'ACW', 'CLR', 'ATA', 'ACD']
        for key in expected_keys:
            assert key in result

    def test_eye_side_stored_correctly(self, mock_config, tmp_path):
        """検査眼の値が正しく格納されることを確認"""
        from service.ICLSIZE_data_extractor import extract_measurements
        result = extract_measurements(str(tmp_path / 'dummy.jpg'), 'L', mock_config)
        assert result['検査眼'] == 'L'


class TestProcessDirectory:
    """process_directory 関数のテスト"""

    def test_nonexistent_directory_returns_empty_list(self, mock_config):
        """存在しないディレクトリを渡すと空のリストを返すことを確認"""
        from service.ICLSIZE_data_extractor import process_directory
        result = process_directory('/nonexistent/directory', 'R', mock_config)
        assert result == []

    def test_empty_directory_returns_empty_list(self, mock_config, tmp_path):
        """空のディレクトリを渡すと空のリストを返すことを確認"""
        from service.ICLSIZE_data_extractor import process_directory
        result = process_directory(str(tmp_path), 'R', mock_config)
        assert result == []


class TestConfigManager:
    """ConfigManager のテスト"""

    def test_get_tesseract_path_returns_string(self, tmp_path):
        """get_tesseract_path が文字列を返すことを確認"""
        config_file = tmp_path / 'config.ini'
        config_file.write_text(
            '[Paths]\ntesseract_path = /mock/tesseract\n',
            encoding='utf-8'
        )
        config = ConfigManager(config_file)
        path = config.get_tesseract_path()
        assert isinstance(path, str)
        assert path == '/mock/tesseract'

    def test_load_config_raises_on_missing_file(self):
        """設定ファイルが存在しない場合に FileNotFoundError を送出することを確認"""
        with pytest.raises(FileNotFoundError):
            ConfigManager('/nonexistent/config.ini')

from pathlib import Path

import numpy as np
from unittest.mock import MagicMock

from service.base_extractor import preprocess_image, process_directory


class TestPreprocessImage:
    """preprocess_image のテスト"""

    def test_returns_binary_image(self, sample_bgr_image):
        """前処理後の画像が2値画像であることを確認"""
        result = preprocess_image(sample_bgr_image)
        unique_values = np.unique(result)
        assert all(v in [0, 255] for v in unique_values)

    def test_output_size_is_doubled(self, sample_bgr_image):
        """前処理後の画像サイズが2倍になっていることを確認"""
        result = preprocess_image(sample_bgr_image)
        assert result.shape[0] == sample_bgr_image.shape[0] * 2
        assert result.shape[1] == sample_bgr_image.shape[1] * 2

    def test_output_is_2d(self, sample_bgr_image):
        """前処理後の画像がグレースケール(2次元)であることを確認"""
        result = preprocess_image(sample_bgr_image)
        assert result.ndim == 2

    def test_1x1_image(self):
        """1×1画像でも正常に前処理できることを確認"""
        roi = np.array([[[128, 128, 128]]], dtype=np.uint8)
        result = preprocess_image(roi)
        assert result.shape == (2, 2)
        assert result.ndim == 2

    def test_large_image(self):
        """大きな画像でも正常に前処理できることを確認"""
        roi = np.ones((500, 500, 3), dtype=np.uint8) * 200
        result = preprocess_image(roi)
        assert result.shape == (1000, 1000)

    def test_all_white_image(self):
        """全白画像が二値化されることを確認"""
        roi = np.ones((50, 50, 3), dtype=np.uint8) * 255
        result = preprocess_image(roi)
        assert result.ndim == 2


class TestProcessDirectory:
    """process_directory のテスト"""

    def _make_mock_extract_fn(self):
        return MagicMock(return_value={
            'ファイル名': 'test.jpg',
            '検査眼': 'R',
            '検査日': '2026/01/01',
        })

    def test_nonexistent_directory_returns_empty(self, mock_config):
        """存在しないディレクトリを渡すと空リストを返すことを確認"""
        extract_fn = self._make_mock_extract_fn()
        result = process_directory(Path('/nonexistent/dir'), 'R', mock_config, extract_fn, ['CCT'])
        assert result == []

    def test_empty_directory_returns_empty(self, mock_config, tmp_path):
        """空のディレクトリを渡すと空リストを返すことを確認"""
        extract_fn = self._make_mock_extract_fn()
        result = process_directory(tmp_path, 'R', mock_config, extract_fn, ['CCT'])
        assert result == []

    def test_processes_jpeg_files(self, mock_config, tmp_path):
        """JPEGファイルを正しく処理することを確認"""
        (tmp_path / 'img1.jpg').touch()
        (tmp_path / 'img2.jpeg').touch()

        extract_fn = self._make_mock_extract_fn()
        result = process_directory(tmp_path, 'R', mock_config, extract_fn, ['CCT'])
        assert len(result) == 2
        assert extract_fn.call_count == 2

    def test_ignores_non_jpeg_files(self, mock_config, tmp_path):
        """非JPEGファイルを無視することを確認"""
        (tmp_path / 'img.jpg').touch()
        (tmp_path / 'doc.txt').touch()
        (tmp_path / 'data.csv').touch()

        extract_fn = self._make_mock_extract_fn()
        result = process_directory(tmp_path, 'R', mock_config, extract_fn, ['CCT'])
        assert len(result) == 1

    def test_single_file_directory(self, mock_config, tmp_path):
        """1ファイルのディレクトリを正しく処理することを確認"""
        (tmp_path / 'only.jpg').touch()

        extract_fn = self._make_mock_extract_fn()
        result = process_directory(tmp_path, 'L', mock_config, extract_fn, ['CCT'])
        assert len(result) == 1
        extract_fn.assert_called_once()

    def test_logs_warning_when_no_measure_values(self, mock_config, tmp_path, caplog):
        """measure_keysが指定されているが全値Noneの場合にwarningログが出ることを確認"""
        (tmp_path / 'img.jpg').touch()

        def empty_extract(path, eye, cfg):
            return {'ファイル名': 'img.jpg', '検査眼': 'R', '検査日': None, 'CCT': None}

        result = process_directory(tmp_path, 'R', mock_config, empty_extract, ['CCT'])
        assert len(result) == 1
        assert '測定値が取得できませんでした: img.jpg' in caplog.text

    def test_extract_fn_exception_does_not_stop_processing(self, mock_config, tmp_path):
        """1ファイルでエラーが発生しても他のファイルを処理し続けることを確認"""
        (tmp_path / 'img1.jpg').touch()
        (tmp_path / 'img2.jpg').touch()

        call_count = 0

        def flaky_extract(path, eye, cfg):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                raise RuntimeError('mock error')
            return {'ファイル名': 'img2.jpg', '検査眼': 'R', '検査日': None}

        result = process_directory(tmp_path, 'R', mock_config, flaky_extract, ['CCT'])
        assert len(result) == 1

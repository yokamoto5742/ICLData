from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from service.extraction_service import ExtractionService, _count_jpeg_files


class TestCountJpegFiles:
    """_count_jpeg_files のテスト"""

    def test_nonexistent_directory_returns_zero(self, tmp_path):
        """存在しないディレクトリを渡すと0を返すことを確認"""
        result = _count_jpeg_files(str(tmp_path / 'nonexistent'))
        assert result == 0

    def test_counts_only_jpeg_files(self, tmp_path):
        """JPEGファイルのみカウントされることを確認"""
        (tmp_path / 'a.jpg').touch()
        (tmp_path / 'b.jpeg').touch()
        (tmp_path / 'c.png').touch()
        assert _count_jpeg_files(str(tmp_path)) == 2

    def test_empty_directory_returns_zero(self, tmp_path):
        """空ディレクトリを渡すと0を返すことを確認"""
        assert _count_jpeg_files(str(tmp_path)) == 0


class TestExtractionServiceRun:
    """ExtractionService.run のテスト"""

    def _make_service(self, tmp_path):
        config = MagicMock()
        config.config.get.side_effect = lambda section, key: {
            'Right_Real_path': str(tmp_path / 'Right' / 'Real'),
            'Left_Real_path': str(tmp_path / 'Left' / 'Real'),
            'Right_ICLSIZE_path': str(tmp_path / 'Right' / 'ICLSIZE'),
            'Left_ICLSIZE_path': str(tmp_path / 'Left' / 'ICLSIZE'),
            'output_path': str(tmp_path / 'output'),
            'processed_path': str(tmp_path / 'processed'),
        }[key]
        return ExtractionService(config)

    def test_progress_callback_called_per_image(self, tmp_path):
        """画像1枚ごとに progress_callback が呼ばれることを確認"""
        real_dir = tmp_path / 'Right' / 'Real'
        real_dir.mkdir(parents=True)
        (real_dir / '001.jpg').touch()
        (real_dir / '002.jpg').touch()

        service = self._make_service(tmp_path)
        callback = MagicMock()

        with patch('service.extraction_service.Real_data_extractor') as mock_real, \
             patch('service.extraction_service.ICLSIZE_data_extractor') as mock_iclsize, \
             patch('service.extraction_service.shutil.rmtree'), \
             patch('pathlib.Path.mkdir'):

            def fake_process(directory, eye, config, progress_callback=None):
                if progress_callback and Path(directory) == real_dir:
                    progress_callback('001.jpg')
                    progress_callback('002.jpg')
                return []

            mock_real.process_directory.side_effect = fake_process
            mock_iclsize.process_directory.return_value = []

            service.run(callback)

        assert callback.call_count == 2

    def test_progress_percentage_increases(self, tmp_path):
        """進捗パーセントが増加することを確認"""
        real_dir = tmp_path / 'Right' / 'Real'
        real_dir.mkdir(parents=True)
        (real_dir / '001.jpg').touch()
        (real_dir / '002.jpg').touch()

        service = self._make_service(tmp_path)
        percentages = []

        def callback(pct: int, filename: str) -> None:
            percentages.append(pct)

        with patch('service.extraction_service.Real_data_extractor') as mock_real, \
             patch('service.extraction_service.ICLSIZE_data_extractor') as mock_iclsize, \
             patch('service.extraction_service.shutil.rmtree'), \
             patch('pathlib.Path.mkdir'):

            def fake_process(directory, eye, config, progress_callback=None):
                if progress_callback and Path(directory) == real_dir:
                    progress_callback('001.jpg')
                    progress_callback('002.jpg')
                return []

            mock_real.process_directory.side_effect = fake_process
            mock_iclsize.process_directory.return_value = []

            service.run(callback)

        assert len(percentages) == 2
        assert percentages[0] < percentages[1]
        assert percentages[-1] == 100

    def test_existing_csv_deleted_before_processing(self, tmp_path):
        """処理前に既存 CSV が削除されることを確認"""
        output_dir = tmp_path / 'output'
        output_dir.mkdir(parents=True)
        real_csv = output_dir / 'Real_data.csv'
        iclsize_csv = output_dir / 'ICLSIZE_data.csv'
        real_csv.touch()
        iclsize_csv.touch()

        service = self._make_service(tmp_path)

        with patch('service.extraction_service.Real_data_extractor') as mock_real, \
             patch('service.extraction_service.ICLSIZE_data_extractor') as mock_iclsize, \
             patch('service.extraction_service.shutil.rmtree'):

            mock_real.process_directory.return_value = []
            mock_iclsize.process_directory.return_value = []

            service.run(lambda pct, fn: None)

        assert not real_csv.exists()
        assert not iclsize_csv.exists()

    def test_old_csv_deleted_even_if_real_fails(self, tmp_path):
        """Realの処理で例外が出ても前回のCSVが残らないことを確認"""
        output_dir = tmp_path / 'output'
        output_dir.mkdir(parents=True)
        real_csv = output_dir / 'Real_data.csv'
        iclsize_csv = output_dir / 'ICLSIZE_data.csv'
        real_csv.touch()
        iclsize_csv.touch()

        service = self._make_service(tmp_path)

        with patch('service.extraction_service.Real_data_extractor') as mock_real:
            mock_real.process_directory.side_effect = ValueError('ocr failed')
            with pytest.raises(ValueError):
                service.run(lambda pct, fn: None)

        assert not real_csv.exists()
        assert not iclsize_csv.exists()

    def test_prepare_debug_dir_clears_existing(self, tmp_path):
        """デバッグディレクトリが再作成されることを確認"""
        processed_dir = tmp_path / 'processed'
        processed_dir.mkdir()
        (processed_dir / 'old.jpg').touch()

        service = self._make_service(tmp_path)

        with patch('service.extraction_service.Real_data_extractor') as mock_real, \
             patch('service.extraction_service.ICLSIZE_data_extractor') as mock_iclsize:

            mock_real.process_directory.return_value = []
            mock_iclsize.process_directory.return_value = []

            service.run(lambda pct, fn: None)

        assert processed_dir.exists()
        assert not (processed_dir / 'old.jpg').exists()

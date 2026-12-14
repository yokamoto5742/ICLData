from pathlib import Path
from unittest.mock import MagicMock, patch

import numpy as np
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

    @pytest.fixture
    def service(self, config_ini):
        return ExtractionService(config_ini)

    def test_progress_callback_called_per_image(self, service, tmp_path):
        """画像1枚ごとに progress_callback が呼ばれることを確認"""
        real_dir = tmp_path / 'Right' / 'Real'
        real_dir.mkdir(parents=True)
        (real_dir / '001.jpg').touch()
        (real_dir / '002.jpg').touch()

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

    def test_progress_percentage_increases(self, service, tmp_path):
        """進捗パーセントが増加することを確認"""
        real_dir = tmp_path / 'Right' / 'Real'
        real_dir.mkdir(parents=True)
        (real_dir / '001.jpg').touch()
        (real_dir / '002.jpg').touch()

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

    def test_existing_csv_deleted_before_processing(self, service, tmp_path):
        """処理前に既存 CSV が削除されることを確認"""
        output_dir = tmp_path
        real_csv = output_dir / 'Real_data.csv'
        iclsize_csv = output_dir / 'ICLSIZE_data.csv'
        real_csv.touch()
        iclsize_csv.touch()


        with patch('service.extraction_service.Real_data_extractor') as mock_real, \
             patch('service.extraction_service.ICLSIZE_data_extractor') as mock_iclsize, \
             patch('service.extraction_service.shutil.rmtree'):

            mock_real.process_directory.return_value = []
            mock_iclsize.process_directory.return_value = []

            service.run(lambda pct, fn: None)

        assert not real_csv.exists()
        assert not iclsize_csv.exists()

    def test_old_csv_deleted_even_if_real_fails(self, service, tmp_path):
        """Realの処理で例外が出ても前回のCSVが残らないことを確認"""
        output_dir = tmp_path
        real_csv = output_dir / 'Real_data.csv'
        iclsize_csv = output_dir / 'ICLSIZE_data.csv'
        real_csv.touch()
        iclsize_csv.touch()


        with patch('service.extraction_service.Real_data_extractor') as mock_real:
            mock_real.process_directory.side_effect = ValueError('ocr failed')
            with pytest.raises(ValueError):
                service.run(lambda pct, fn: None)

        assert not real_csv.exists()
        assert not iclsize_csv.exists()

    def test_prepare_debug_dir_clears_existing(self, service, tmp_path):
        """デバッグディレクトリが再作成されることを確認"""
        processed_dir = tmp_path / 'processed'
        processed_dir.mkdir()
        (processed_dir / 'old.jpg').touch()


        with patch('service.extraction_service.Real_data_extractor') as mock_real, \
             patch('service.extraction_service.ICLSIZE_data_extractor') as mock_iclsize:

            mock_real.process_directory.return_value = []
            mock_iclsize.process_directory.return_value = []

            service.run(lambda pct, fn: None)

        assert processed_dir.exists()
        assert not (processed_dir / 'old.jpg').exists()

    def test_exports_csv_for_each_image_type(self, service, tmp_path, tmp_image_dirs):
        """4フォルダの画像が、右眼・左眼の順で対応するCSVに決まった列順で出力されることを確認"""
        for folder, directory in tmp_image_dirs.items():
            (directory / f'{folder}_1.jpg').touch()
        image = np.full((100, 100, 3), 200, dtype=np.uint8)
        roi_values = {key: '0.1' if key[1] in '13' else '0.9' for key in ('x1', 'y1', 'x2', 'y2', 'x3', 'y3', 'x4', 'y4')}
        sections = ['Real_Measurements'] + [f'ICLSIZE_{key}' for key in ('CCT', 'WTW', 'ACW', 'CLR', 'ATA', 'ACD')]
        service.config.config.read_dict({section: roi_values for section in sections})

        with patch('cv2.imread', return_value=image), \
             patch('pytesseract.image_to_string', return_value='43.5\n42.0\n1.5\n42.75\n8.0\n41.0'):
            service.run(lambda pct, fn: None)

        real_lines = (tmp_path / 'Real_data.csv').read_text(encoding='utf-8-sig').splitlines()
        iclsize_lines = (tmp_path / 'ICLSIZE_data.csv').read_text(encoding='utf-8-sig').splitlines()
        assert real_lines[0] == 'ファイル名,検査眼,検査日,Ks (D),Kf (D),CYL (D),Axis (°),AvgK (D),AA (％),ACCP (D),種別'
        assert iclsize_lines[0] == 'ファイル名,検査眼,検査日,CCT (μm),WTW (mm),ACW (mm),CLR (μm),ATA (mm),ACD (mm)'
        assert [line.split(',')[0] for line in real_lines[1:]] == ['Right_Real_1.jpg'] * 2 + ['Left_Real_1.jpg'] * 2
        assert [line.split(',')[0] for line in iclsize_lines[1:]] == ['Right_ICLSIZE_1.jpg', 'Left_ICLSIZE_1.jpg']
        assert real_lines[1].split(',')[3:6] == ['43.5', '42.0', '-1.5']

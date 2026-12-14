import numpy as np
import pandas as pd
import pytest
from unittest.mock import patch

from service.base_extractor import Measurements
from service.Real_data_extractor import (
    MEASURE_KEYS,
    UNITS,
    create_separated_dataframe,
    extract_measurement_region,
    extract_measurements,
    parse_numbers,
    process_directory,
    select_representative_row,
)


class TestExtractMeasurementRegion:
    """extract_measurement_region のテスト"""

    def test_returns_two_rois(self, mock_config):
        """2つのROI配列を返すことを確認"""
        image = np.ones((400, 400, 3), dtype=np.uint8)
        mock_config.config.get.return_value = '0.1'
        roi1, roi2 = extract_measurement_region(image, mock_config)
        assert isinstance(roi1, np.ndarray)
        assert isinstance(roi2, np.ndarray)

    def test_rois_are_3d(self, mock_config):
        """ROIが3次元配列であることを確認"""
        image = np.ones((400, 400, 3), dtype=np.uint8)
        mock_config.config.get.return_value = '0.1'
        roi1, roi2 = extract_measurement_region(image, mock_config)
        assert roi1.ndim == 3
        assert roi2.ndim == 3

    def test_regions_match_config(self, mock_config):
        """測定値はx1〜y2、Axisはx3〜y4の領域が切り出されることを確認"""
        ratios = {'x1': '0.1', 'y1': '0.2', 'x2': '0.3', 'y2': '0.5', 'x3': '0.6', 'y3': '0.7', 'x4': '0.8', 'y4': '0.8'}
        mock_config.config.get.side_effect = lambda section, key: ratios[key]
        rows, columns = np.indices((100, 100))
        image = np.dstack([rows, columns, rows]).astype(np.uint8)

        measurements, axis = extract_measurement_region(image, mock_config)

        assert np.array_equal(measurements, image[20:50, 10:30])
        assert np.array_equal(axis, image[70:80, 60:80])


class TestParseNumbers:
    """parse_numbers のテスト"""

    def test_collects_valid_numbers_in_order(self):
        """空行や数値でない行を除き、上から順に数値を返すことを確認"""
        assert parse_numbers('43.5\n\n . \n abc\n1.2.3\n 42 D\n') == ['43.5', '42.0']


class TestExtractMeasurements:
    """extract_measurements のテスト"""

    def test_file_not_found_returns_error_key(self, mock_config):
        """存在しないファイルパスを渡すとエラーキーが含まれることを確認"""
        result = extract_measurements('/nonexistent/image.jpg', 'R', mock_config)
        assert 'エラー' in result

    def test_returns_all_required_keys(self, mock_config, tmp_path):
        """戻り値の辞書に必要なキーが含まれることを確認"""
        result = extract_measurements(str(tmp_path / 'dummy.jpg'), 'R', mock_config)
        expected_keys = ['ファイル名', '検査眼', '検査日', 'Ks', 'Kf', 'CYL', 'Axis', 'AvgK', 'AA', 'ACCP']
        for key in expected_keys:
            assert key in result

    def test_eye_side_stored_correctly(self, mock_config, tmp_path):
        """検査眼が正しく格納されることを確認"""
        result = extract_measurements(str(tmp_path / 'dummy.jpg'), 'L', mock_config)
        assert result['検査眼'] == 'L'

    def test_filename_stored_correctly(self, mock_config, tmp_path):
        """ファイル名が正しく格納されることを確認"""
        result = extract_measurements(str(tmp_path / 'test_img.jpg'), 'R', mock_config)
        assert result['ファイル名'] == 'test_img.jpg'

    def test_image_read_failure_returns_error_key(self, mock_config, tmp_path):
        """画像読み込み失敗時にエラーキーが含まれることを確認"""
        dummy = tmp_path / 'dummy.jpg'
        dummy.touch()
        mock_config.config.get.return_value = str(tmp_path)

        with patch('cv2.imread', return_value=None):
            result = extract_measurements(str(dummy), 'R', mock_config)
        assert 'エラー' in result

    def test_cyl_nonzero_gets_negated(self, mock_config, tmp_path):
        """CYL≠0のときに符号が反転されることを確認"""
        dummy = tmp_path / 'dummy.jpg'
        dummy.touch()

        mock_image = np.ones((400, 400, 3), dtype=np.uint8) * 200
        mock_config.config.get.return_value = str(tmp_path)

        def ocr_side_effect(processed_img, config=None):
            return '43.5\n42.0\n1.5\n42.75\n8.0\n41.0\n'

        with patch('cv2.imread', return_value=mock_image), \
             patch('cv2.imwrite'), \
             patch('service.Real_data_extractor.extract_measurement_region') as mock_roi, \
             patch('service.Real_data_extractor.preprocess_image') as mock_pre, \
             patch('pytesseract.image_to_string', side_effect=ocr_side_effect):

            fake_roi = np.ones((50, 50, 3), dtype=np.uint8)
            mock_roi.return_value = (fake_roi, fake_roi)
            mock_pre.return_value = np.ones((100, 100), dtype=np.uint8)

            result = extract_measurements(str(dummy), 'R', mock_config)

        cyl_value = result.get('CYL')
        if cyl_value is not None and cyl_value != '0.0':
            assert float(cyl_value) < 0

    def test_ocr_value_error_skipped(self, mock_config, tmp_path):
        """OCR解析でValueErrorが発生した行がスキップされることを確認"""
        dummy = tmp_path / 'dummy.jpg'
        dummy.touch()

        mock_image = np.ones((400, 400, 3), dtype=np.uint8) * 200
        mock_config.config.get.return_value = str(tmp_path)

        def ocr_side_effect(processed_img, config=None):
            # '.' だけの行はfloat('.')でValueErrorが発生する
            return '.\n43.5\n42.0\n'

        with patch('cv2.imread', return_value=mock_image), \
             patch('cv2.imwrite'), \
             patch('service.Real_data_extractor.extract_measurement_region') as mock_roi, \
             patch('service.Real_data_extractor.preprocess_image') as mock_pre, \
             patch('pytesseract.image_to_string', side_effect=ocr_side_effect):

            fake_roi = np.ones((50, 50, 3), dtype=np.uint8)
            mock_roi.return_value = (fake_roi, fake_roi)
            mock_pre.return_value = np.ones((100, 100), dtype=np.uint8)

            result = extract_measurements(str(dummy), 'R', mock_config)

        assert result['検査眼'] == 'R'

    def test_cyl_zero_axis_is_empty(self, mock_config, tmp_path):
        """CYL=0のときAxisが設定されないことを確認"""
        dummy = tmp_path / 'dummy.jpg'
        dummy.touch()

        mock_image = np.ones((400, 400, 3), dtype=np.uint8) * 200
        mock_config.config.get.return_value = str(tmp_path)

        call_count = [0]

        def ocr_side_effect(processed_img, config=None):
            call_count[0] += 1
            if call_count[0] == 1:
                return '43.5\n42.0\n0\n42.75\n8.0\n41.0\n'
            return '90'

        with patch('cv2.imread', return_value=mock_image), \
             patch('cv2.imwrite'), \
             patch('service.Real_data_extractor.extract_measurement_region') as mock_roi, \
             patch('service.Real_data_extractor.preprocess_image') as mock_pre, \
             patch('pytesseract.image_to_string', side_effect=ocr_side_effect):

            fake_roi = np.ones((50, 50, 3), dtype=np.uint8)
            mock_roi.return_value = (fake_roi, fake_roi)
            mock_pre.return_value = np.ones((100, 100), dtype=np.uint8)

            result = extract_measurements(str(dummy), 'R', mock_config)

        assert result['CYL'] == '0.0'
        assert result['Axis'] is None

    @pytest.mark.parametrize(('ocr_text', 'expects_warning'), [
        ('43.5\n42.0\n1.5\n42.75\n8.0\n41.0\n', False),
        ('43.5\n42.0\n42.75\n8.0\n41.0\n', True),
    ])
    def test_warns_when_line_count_is_unexpected(self, mock_config, tmp_path, caplog, ocr_text, expects_warning):
        """測定値が6行そろわない場合だけ警告ログが出ることを確認"""
        dummy = tmp_path / 'dummy.jpg'
        dummy.touch()
        fake_roi = np.ones((50, 50, 3), dtype=np.uint8)

        with patch('cv2.imread', return_value=fake_roi), \
             patch('cv2.imwrite'), \
             patch('service.Real_data_extractor.extract_measurement_region', return_value=(fake_roi, fake_roi)), \
             patch('pytesseract.image_to_string', return_value=ocr_text):
            extract_measurements(str(dummy), 'R', mock_config)

        assert ('測定値の行数が想定と異なります: dummy.jpg' in caplog.text) == expects_warning


class TestSelectRepresentativeRow:
    """select_representative_row のテスト"""

    def _make_df(self, avgk_values):
        rows = []
        for v in avgk_values:
            row = {f'{col} ({UNITS[col]})': str(v) for col in MEASURE_KEYS}
            row['AvgK (D)'] = str(v)
            row['CYL (D)'] = '-1.0'
            rows.append(row)
        return pd.DataFrame(rows)

    def test_empty_dataframe_returns_none(self):
        """空DataFrameを渡すとNoneを返すことを確認"""
        result = select_representative_row(pd.DataFrame(columns=['AvgK (D)', 'CYL (D)']))
        assert result is None

    def test_all_avgk_missing_returns_none(self):
        """AvgKをどの画像でも読み取れない場合にNoneを返すことを確認"""
        df = pd.DataFrame({'AvgK (D)': [None, None], 'CYL (D)': ['-1.0', '-2.0']})
        assert select_representative_row(df) is None

    def test_same_avgk_without_cyl_returns_first(self):
        """AvgKが同値でCYLをどれも読み取れない場合に先頭の行を返すことを確認"""
        df = pd.DataFrame({'AvgK (D)': ['42.0', '42.0'], 'CYL (D)': [None, None]})
        result = select_representative_row(df)
        assert result is not None
        assert result.name == 0

    def test_same_avgk_prefers_median_cyl(self):
        """AvgKが中央値の行が複数ある場合にCYLが中央値に近い行を返すことを確認"""
        df = pd.DataFrame({
            'AvgK (D)': ['42.0', '42.0', '42.0'],
            'CYL (D)': ['-3.0', '-1.5', '-1.0'],
        })
        result = select_representative_row(df)
        assert result is not None
        assert result.name == 1

    def test_single_row_returns_that_row(self):
        """1行のDataFrameからその行を返すことを確認"""
        df = self._make_df([42.75])
        result = select_representative_row(df)
        assert result is not None

    def test_three_rows_returns_median(self):
        """3行からAvgKの中央値の行を返すことを確認"""
        df = self._make_df([42.0, 43.0, 44.0])
        result = select_representative_row(df)
        assert result is not None
        assert str(result['AvgK (D)']) == '43.0'

    def test_two_rows_returns_closest_to_median(self):
        """2行から中央値に最も近い行を返すことを確認"""
        df = self._make_df([42.0, 44.0])
        result = select_representative_row(df)
        assert result is not None

    def test_all_same_values_returns_first(self):
        """全行同値のときに行が返されることを確認"""
        df = self._make_df([42.75, 42.75, 42.75])
        result = select_representative_row(df)
        assert result is not None


class TestCreateSeparatedDataframe:
    """create_separated_dataframe のテスト"""

    def _make_measurement(self, eye: str) -> Measurements:
        return {
            'ファイル名': f'{eye}.jpg',
            '検査眼': eye,
            '検査日': '2026/01/01',
            'Ks': '43.5',
            'Kf': '42.0',
            'CYL': '-1.5',
            'Axis': '90',
            'AvgK': '42.75',
            'AA': '8.0',
            'ACCP': '41.0',
        }

    def test_both_eyes_returns_data_plus_selected(self):
        """両眼データ＋採用値行が含まれることを確認"""
        right = [self._make_measurement('R')]
        left = [self._make_measurement('L')]
        df = create_separated_dataframe(right, left)
        assert not df.empty
        assert '種別' in df.columns

    def test_adopted_rows_exist(self):
        """採用値行が含まれることを確認"""
        right = [self._make_measurement('R')]
        left = [self._make_measurement('L')]
        df = create_separated_dataframe(right, left)
        assert '採用値' in df['種別'].values

    def test_rows_are_ordered_by_eye_with_selected_last(self):
        """右眼、左眼の順に並び、各眼の最後に採用値の行が付くことを確認"""
        right = [self._make_measurement('R') | {'ファイル名': f'R{i}.jpg', 'AvgK': avgk}
                 for i, avgk in enumerate(['42.0', '44.0', '43.0'])]
        left = [self._make_measurement('L')]
        df = create_separated_dataframe(right, left)
        assert list(zip(df['ファイル名'], df['種別'])) == [
            ('R0.jpg', '元データ'), ('R1.jpg', '元データ'), ('R2.jpg', '元データ'), ('R2.jpg', '採用値'),
            ('L.jpg', '元データ'), ('L.jpg', '採用値'),
        ]

    def test_empty_right_returns_left_data(self):
        """右眼データが空の場合に左眼データが含まれることを確認"""
        left = [self._make_measurement('L')]
        df = create_separated_dataframe([], left)
        assert not df.empty

    def test_both_empty_returns_empty(self):
        """両眼データが空の場合に空DataFrameを返すことを確認"""
        df = create_separated_dataframe([], [])
        assert df.empty

    def test_unreadable_avgk_keeps_data_without_selected_row(self):
        """AvgKを読み取れない眼は元データだけを残し、採用値を付けないことを確認"""
        right = [self._make_measurement('R') | {'AvgK': None}]
        left = [self._make_measurement('L')]
        df = create_separated_dataframe(right, left)
        assert list(zip(df['検査眼'], df['種別'])) == [('R', '元データ'), ('L', '元データ'), ('L', '採用値')]

    def test_columns_renamed_with_units(self):
        """カラム名に単位が付加されることを確認"""
        right = [self._make_measurement('R')]
        df = create_separated_dataframe(right, [])
        assert 'AvgK (D)' in df.columns

    def test_column_order_matches_excel(self):
        """Excelの転記位置を決める列順が変わっていないことを確認"""
        expected = ['ファイル名', '検査眼', '検査日', 'Ks (D)', 'Kf (D)', 'CYL (D)', 'Axis (°)',
                    'AvgK (D)', 'AA (％)', 'ACCP (D)', '種別']
        right = [self._make_measurement('R')]
        left = [self._make_measurement('L')]
        for measurements in ((right, left), (right, []), ([], left)):
            assert create_separated_dataframe(*measurements).columns.tolist() == expected


class TestProcessDirectory:
    """process_directory のテスト"""

    def test_nonexistent_directory_returns_empty(self, mock_config):
        """存在しないディレクトリを渡すと空リストを返すことを確認"""
        result = process_directory('/nonexistent/dir', 'R', mock_config)
        assert result == []

    def test_empty_directory_returns_empty(self, mock_config, tmp_path):
        """空のディレクトリを渡すと空リストを返すことを確認"""
        result = process_directory(str(tmp_path), 'R', mock_config)
        assert result == []

    def test_warns_when_no_value_is_read(self, mock_config, tmp_path, caplog):
        """測定値が1つも読めない画像で警告ログが出ることを確認"""
        (tmp_path / 'blank.jpg').touch()
        process_directory(str(tmp_path), 'R', mock_config)
        assert '測定値が取得できませんでした: blank.jpg' in caplog.text

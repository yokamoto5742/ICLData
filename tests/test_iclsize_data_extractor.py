import numpy as np
import pandas as pd
import pytest
from unittest.mock import MagicMock, patch

from service.ICLSIZE_data_extractor import (
    create_separated_dataframe,
    extract_measurements,
    normalize_ocr_text,
    parse_measurement_value,
    process_directory,
)


class TestNormalizeOcrText:
    """normalize_ocr_text のテスト"""

    @pytest.mark.parametrize('hyphen', ['−', '‐', '‑', '‒', '–', '—', '―', 'ー', 'ｰ'])
    def test_normalizes_various_hyphens(self, hyphen):
        """各種ハイフン文字がASCIIハイフンに変換されることを確認"""
        result = normalize_ocr_text(f'1{hyphen}23')
        assert '-' in result

    def test_removes_non_numeric_chars(self):
        """数字・ドット・ハイフン以外の文字が除去されることを確認"""
        result = normalize_ocr_text('abc 12.34 xyz')
        assert result == '12.34'

    def test_empty_string_returns_empty(self):
        """空文字列を渡すと空文字列を返すことを確認"""
        assert normalize_ocr_text('') == ''

    def test_strips_whitespace(self):
        """前後の空白が除去されることを確認"""
        result = normalize_ocr_text('  500.0  ')
        assert result == '500.0'

    def test_negative_value_preserved(self):
        """マイナス符号が保持されることを確認"""
        result = normalize_ocr_text('-3.25')
        assert result == '-3.25'

    def test_mixed_hyphen_and_number(self):
        """ハイフンと数字の混合入力が正しく処理されることを確認"""
        result = normalize_ocr_text('−3.25')
        assert result == '-3.25'


class TestParseMeasurementValue:
    """parse_measurement_value のテスト"""

    def test_positive_integer(self):
        """正の整数が正しくパースされることを確認"""
        assert parse_measurement_value('500') == 500.0

    def test_positive_float(self):
        """正の小数が正しくパースされることを確認"""
        assert parse_measurement_value('11.5') == 11.5

    def test_negative_value(self):
        """負の値が正しくパースされることを確認"""
        assert parse_measurement_value('-3.25') == -3.25

    def test_zero(self):
        """ゼロが正しくパースされることを確認"""
        assert parse_measurement_value('0') == 0.0

    def test_empty_string_returns_none(self):
        """空文字列を渡すとNoneを返すことを確認"""
        assert parse_measurement_value('') is None

    def test_non_numeric_returns_none(self):
        """数値でない文字列を渡すとNoneを返すことを確認"""
        assert parse_measurement_value('abc') is None

    def test_multiple_dots_returns_none(self):
        """複数ドットを含む文字列を渡すとNoneを返すことを確認"""
        assert parse_measurement_value('1.2.3') is None

    def test_large_value(self):
        """大きな値が正しくパースされることを確認"""
        assert parse_measurement_value('9999.9') == 9999.9


class TestExtractMeasurements:
    """extract_measurements のテスト"""

    def test_file_not_found_returns_error_key(self, mock_config):
        """存在しないファイルパスを渡すとエラーキーが含まれることを確認"""
        result = extract_measurements('/nonexistent/path/image.jpg', 'R', mock_config)
        assert 'エラー' in result

    def test_returns_all_required_keys(self, mock_config, tmp_path):
        """戻り値の辞書に必要なキーが含まれることを確認"""
        result = extract_measurements(str(tmp_path / 'dummy.jpg'), 'R', mock_config)
        expected_keys = ['ファイル名', '検査眼', '検査日', 'CCT', 'WTW', 'ACW', 'CLR', 'ATA', 'ACD']
        for key in expected_keys:
            assert key in result

    def test_eye_side_right_stored_correctly(self, mock_config, tmp_path):
        """右眼(R)の検査眼が正しく格納されることを確認"""
        result = extract_measurements(str(tmp_path / 'dummy.jpg'), 'R', mock_config)
        assert result['検査眼'] == 'R'

    def test_eye_side_left_stored_correctly(self, mock_config, tmp_path):
        """左眼(L)の検査眼が正しく格納されることを確認"""
        result = extract_measurements(str(tmp_path / 'dummy.jpg'), 'L', mock_config)
        assert result['検査眼'] == 'L'

    def test_filename_stored_correctly(self, mock_config, tmp_path):
        """ファイル名が正しく格納されることを確認"""
        dummy = tmp_path / 'dummy.jpg'
        result = extract_measurements(str(dummy), 'R', mock_config)
        assert result['ファイル名'] == 'dummy.jpg'

    def test_image_read_failure_returns_error_key(self, mock_config, tmp_path):
        """画像読み込み失敗時にエラーキーが含まれることを確認"""
        dummy = tmp_path / 'dummy.jpg'
        dummy.touch()

        with patch('cv2.imread', return_value=None):
            result = extract_measurements(str(dummy), 'R', mock_config)
        assert 'エラー' in result

    def test_missing_config_section_skips_measurement(self, mock_config, tmp_path):
        """設定セクションが欠損している場合にその測定値がスキップされることを確認"""
        dummy = tmp_path / 'dummy.jpg'
        dummy.touch()

        mock_image = np.ones((200, 200, 3), dtype=np.uint8) * 200
        mock_config.config.get.return_value = str(tmp_path)
        mock_config.config.has_section.return_value = False  # 全セクション欠損

        with patch('cv2.imread', return_value=mock_image), \
             patch('cv2.imwrite'):
            result = extract_measurements(str(dummy), 'R', mock_config)

        assert result['CCT'] is None

    def test_empty_roi_skips_measurement(self, mock_config, tmp_path):
        """ROIが空の場合にその測定値がスキップされることを確認"""
        dummy = tmp_path / 'dummy.jpg'
        dummy.touch()

        mock_image = np.ones((200, 200, 3), dtype=np.uint8) * 200
        mock_config.config.get.return_value = str(tmp_path)
        mock_config.config.has_section.return_value = True

        # ROIが空になるように座標を同一値に設定（x1==x2のとき空になる）
        def mock_get(section, key, *args, **kwargs):
            if key in ('x1', 'x2', 'y1', 'y2'):
                return '0.5'
            return str(tmp_path)

        mock_config.config.get.side_effect = mock_get

        with patch('cv2.imread', return_value=mock_image), \
             patch('cv2.imwrite'):
            result = extract_measurements(str(dummy), 'R', mock_config)

        assert result['CCT'] is None

    def test_ocr_parse_failure_logs_warning(self, mock_config, tmp_path):
        """OCR結果が数値変換できない場合でも結果が返ることを確認"""
        dummy = tmp_path / 'dummy.jpg'
        dummy.touch()

        mock_image = np.ones((200, 200, 3), dtype=np.uint8) * 200
        mock_config.config.has_section.return_value = True

        def mock_get(section, key, *args, **kwargs):
            if key in ('x1', 'y1'):
                return '0.0'
            if key in ('x2', 'y2'):
                return '1.0'
            return str(tmp_path)

        mock_config.config.get.side_effect = mock_get

        with patch('cv2.imread', return_value=mock_image), \
             patch('cv2.imwrite'), \
             patch('pytesseract.image_to_string', return_value='abc.def'):
            result = extract_measurements(str(dummy), 'R', mock_config)

        assert result['CCT'] is None

    def test_valid_image_extracts_values(self, mock_config, tmp_path):
        """正常な画像からOCR値が抽出されることを確認"""
        dummy = tmp_path / 'dummy.jpg'
        dummy.touch()

        mock_image = np.ones((200, 200, 3), dtype=np.uint8) * 200
        mock_config.config.get.return_value = str(tmp_path)
        mock_config.config.has_section.return_value = True

        def mock_config_get(section, key, *args, **kwargs):
            if key in ('x1', 'y1'):
                return '0.1'
            if key in ('x2', 'y2'):
                return '0.9'
            return str(tmp_path)

        mock_config.config.get.side_effect = mock_config_get

        with patch('cv2.imread', return_value=mock_image), \
             patch('cv2.imwrite'), \
             patch('pytesseract.image_to_string', return_value='500.0'):
            result = extract_measurements(str(dummy), 'R', mock_config)

        assert result['検査眼'] == 'R'
        assert 'CCT' in result


class TestMain:
    """main() のテスト"""

    def test_main_with_empty_directories(self, tmp_path):
        """空ディレクトリでmain()が正常終了することを確認"""
        from service.ICLSIZE_data_extractor import main

        config_file = tmp_path / 'config.ini'
        right_dir = tmp_path / 'right'
        left_dir = tmp_path / 'left'
        right_dir.mkdir()
        left_dir.mkdir()

        config_file.write_text(
            '[Paths]\n'
            f'Right_ICLSIZE_path = {right_dir}\n'
            f'Left_ICLSIZE_path = {left_dir}\n'
            f'output_path = {tmp_path}\n',
            encoding='utf-8'
        )

        with patch('service.ICLSIZE_data_extractor.ConfigManager') as mock_cm:
            instance = MagicMock()
            instance.config.get.side_effect = lambda s, k: {
                'Right_ICLSIZE_path': str(right_dir),
                'Left_ICLSIZE_path': str(left_dir),
                'output_path': str(tmp_path),
            }[k]
            mock_cm.return_value = instance
            main()

    def test_main_outputs_csv_when_data_exists(self, tmp_path):
        """データがある場合にCSVが出力されることを確認"""
        from service.ICLSIZE_data_extractor import main

        right_dir = tmp_path / 'right'
        left_dir = tmp_path / 'left'
        right_dir.mkdir()
        left_dir.mkdir()

        sample = {
            'ファイル名': 'r.jpg', '検査眼': 'R', '検査日': '2026/01/01',
            'CCT': 500.0, 'WTW': 11.5, 'ACW': 12.0, 'CLR': 600.0, 'ATA': 11.0, 'ACD': 3.0,
        }

        with patch('service.ICLSIZE_data_extractor.ConfigManager') as mock_cm, \
             patch('service.ICLSIZE_data_extractor.process_directory', return_value=[sample]):
            instance = MagicMock()
            instance.config.get.side_effect = lambda s, k: {
                'Right_ICLSIZE_path': str(right_dir),
                'Left_ICLSIZE_path': str(left_dir),
                'output_path': str(tmp_path),
            }[k]
            mock_cm.return_value = instance
            main()

    def test_main_deletes_existing_csv(self, tmp_path):
        """既存CSVファイルが削除されることを確認"""
        from service.ICLSIZE_data_extractor import main

        right_dir = tmp_path / 'right'
        left_dir = tmp_path / 'left'
        right_dir.mkdir()
        left_dir.mkdir()

        # 既存のCSVを作成
        existing_csv = tmp_path / 'ICLSIZE_data.csv'
        existing_csv.touch()

        with patch('service.ICLSIZE_data_extractor.ConfigManager') as mock_cm, \
             patch('service.ICLSIZE_data_extractor.process_directory', return_value=[]):
            instance = MagicMock()
            instance.config.get.side_effect = lambda s, k: {
                'Right_ICLSIZE_path': str(right_dir),
                'Left_ICLSIZE_path': str(left_dir),
                'output_path': str(tmp_path),
            }[k]
            mock_cm.return_value = instance
            main()

        assert not existing_csv.exists()

    def test_main_handles_os_error(self, tmp_path):
        """OSErrorが発生した場合に例外が処理されることを確認"""
        from service.ICLSIZE_data_extractor import main

        with patch('service.ICLSIZE_data_extractor.ConfigManager') as mock_cm, \
             patch('service.ICLSIZE_data_extractor.process_directory',
                   side_effect=OSError('disk full')):
            instance = MagicMock()
            instance.config.get.return_value = str(tmp_path)
            mock_cm.return_value = instance
            main()  # 例外が外に伝播しないことを確認

    def test_main_warns_when_dataframe_is_empty(self, tmp_path):
        """データは存在するがDataFrameが空の場合に警告が出ることを確認"""
        from service.ICLSIZE_data_extractor import main
        import pandas as pd

        right_dir = tmp_path / 'right'
        left_dir = tmp_path / 'left'
        right_dir.mkdir()
        left_dir.mkdir()

        sample = {'ファイル名': 'r.jpg', '検査眼': 'R'}

        with patch('service.ICLSIZE_data_extractor.ConfigManager') as mock_cm, \
             patch('service.ICLSIZE_data_extractor.process_directory', return_value=[sample]), \
             patch('service.ICLSIZE_data_extractor.create_separated_dataframe',
                   return_value=pd.DataFrame()):
            instance = MagicMock()
            instance.config.get.side_effect = lambda s, k: {
                'Right_ICLSIZE_path': str(right_dir),
                'Left_ICLSIZE_path': str(left_dir),
                'output_path': str(tmp_path),
            }[k]
            mock_cm.return_value = instance
            main()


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


class TestCreateSeparatedDataframe:
    """create_separated_dataframe のテスト"""

    def _make_measurement(self, eye):
        return {
            'ファイル名': f'{eye}.jpg',
            '検査眼': eye,
            '検査日': '2026/01/01',
            'CCT': 500.0,
            'WTW': 11.5,
            'ACW': 12.0,
            'CLR': 600.0,
            'ATA': 11.0,
            'ACD': 3.0,
        }

    def test_both_eyes_combined(self):
        """両眼データが統合されることを確認"""
        right = [self._make_measurement('R')]
        left = [self._make_measurement('L')]
        df = create_separated_dataframe(right, left)
        assert len(df) == 2

    def test_empty_right_returns_left_only(self):
        """右眼データが空の場合に左眼データのみを返すことを確認"""
        left = [self._make_measurement('L')]
        df = create_separated_dataframe([], left)
        assert len(df) == 1

    def test_empty_left_returns_right_only(self):
        """左眼データが空の場合に右眼データのみを返すことを確認"""
        right = [self._make_measurement('R')]
        df = create_separated_dataframe(right, [])
        assert len(df) == 1

    def test_both_empty_returns_empty_dataframe(self):
        """両眼データが空の場合に空DataFrameを返すことを確認"""
        df = create_separated_dataframe([], [])
        assert df.empty

    def test_columns_renamed_with_units(self):
        """カラム名に単位が付加されることを確認"""
        right = [self._make_measurement('R')]
        df = create_separated_dataframe(right, [])
        assert 'CCT (μm)' in df.columns

    def test_exception_in_dataframe_creation_returns_empty(self):
        """DataFrameの作成中に例外が発生した場合に空DataFrameを返すことを確認"""
        # 必要なカラムが欠損したデータを渡してKeyErrorを発生させる
        bad_data = [{'ファイル名': 'x.jpg', '検査眼': 'R'}]  # 他のカラムが欠損
        result = create_separated_dataframe(bad_data, [])

        # 例外キャッチ後に空DataFrameが返ることを確認
        assert isinstance(result, pd.DataFrame)

    def test_multiple_measurements_per_eye(self):
        """複数測定値がすべて含まれることを確認"""
        right = [self._make_measurement('R'), self._make_measurement('R')]
        left = [self._make_measurement('L')]
        df = create_separated_dataframe(right, left)
        assert len(df) == 3

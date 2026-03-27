import pandas as pd
import pytest
from datetime import datetime
from unittest.mock import MagicMock, patch

from service import csv_data_importer


@pytest.fixture
def mock_config_manager():
    """ConfigManager のモック"""
    with patch('service.csv_data_importer.ConfigManager') as mock_cls:
        instance = MagicMock()
        instance.config = {'Paths': {'output_path': '/mock/output'}}
        instance.load_config = MagicMock()
        mock_cls.return_value = instance
        yield instance


@pytest.fixture
def iclsize_df():
    """ICLSIZE用サンプルDataFrame"""
    return pd.DataFrame({
        'ファイル名': ['r1.jpg', 'r2.jpg', 'l1.jpg'],
        '検査眼': ['R', 'R', 'L'],
        '検査日': pd.to_datetime(['2026-01-01', '2026-01-02', '2026-01-01']),
        'CCT': [500.0, 505.0, 510.0],
        'WTW': [11.5, 11.6, 11.7],
        'ACW': [12.0, 12.1, 12.2],
        'CLR': [600.0, 610.0, 620.0],
        'ATA': [11.0, 11.1, 11.2],
        'ACD': [3.0, 3.1, 3.2],
    })


class TestWriteDataToWorksheet:
    """write_data_to_worksheet のテスト"""

    def test_writes_correct_number_of_cells(self):
        """指定した行数×列数のセルが書き込まれることを確認"""
        df = pd.DataFrame({
            '検査眼': ['R'],
            'A': [1],
            'B': [2],
        })
        mock_ws = MagicMock()
        csv_data_importer.write_data_to_worksheet(df, mock_ws, 'R', start_row=2, num_rows=1, num_cols=3)
        assert mock_ws.cell.call_count == 3

    def test_filters_by_eye_type_right(self, iclsize_df):
        """右眼データのみが書き込まれることを確認"""
        mock_ws = MagicMock()
        csv_data_importer.write_data_to_worksheet(
            iclsize_df, mock_ws, 'R', start_row=2, num_rows=9, num_cols=3
        )
        # R行が2件 × 3列 = 6回
        assert mock_ws.cell.call_count == 6

    def test_filters_by_eye_type_left(self, iclsize_df):
        """左眼データのみが書き込まれることを確認"""
        mock_ws = MagicMock()
        csv_data_importer.write_data_to_worksheet(
            iclsize_df, mock_ws, 'L', start_row=11, num_rows=9, num_cols=3
        )
        # L行が1件 × 3列 = 3回
        assert mock_ws.cell.call_count == 3

    def test_no_data_writes_nothing(self):
        """該当する検査眼データがない場合は何も書き込まれないことを確認"""
        df = pd.DataFrame({'検査眼': ['R'], 'A': [1]})
        mock_ws = MagicMock()
        csv_data_importer.write_data_to_worksheet(df, mock_ws, 'L', start_row=2, num_rows=5, num_cols=1)
        mock_ws.cell.assert_not_called()

    def test_timestamp_converted_to_pydatetime(self):
        """pd.Timestamp値がPythonのdatetimeに変換されて書き込まれることを確認"""
        df = pd.DataFrame({
            '検査眼': ['R'],
            '検査日': pd.to_datetime(['2026-01-01']),
        })
        mock_ws = MagicMock()
        csv_data_importer.write_data_to_worksheet(df, mock_ws, 'R', start_row=2, num_rows=1, num_cols=2)
        calls = mock_ws.cell.call_args_list
        # 2列目(検査日)の値がdatetime型であることを確認
        date_value = calls[1][1]['value']
        assert isinstance(date_value, datetime)

    def test_start_row_position_is_correct(self):
        """書き込み開始行が正しいことを確認"""
        df = pd.DataFrame({'検査眼': ['R'], 'A': [42]})
        mock_ws = MagicMock()
        csv_data_importer.write_data_to_worksheet(df, mock_ws, 'R', start_row=5, num_rows=1, num_cols=2)
        call_rows = [c[1]['row'] for c in mock_ws.cell.call_args_list]
        assert 5 in call_rows

    def test_num_rows_limits_output(self):
        """num_rowsで出力行数が制限されることを確認"""
        df = pd.DataFrame({
            '検査眼': ['R', 'R', 'R', 'R', 'R'],
            'A': [1, 2, 3, 4, 5],
        })
        mock_ws = MagicMock()
        csv_data_importer.write_data_to_worksheet(df, mock_ws, 'R', start_row=2, num_rows=2, num_cols=2)
        # 最大2行 × 2列 = 4回
        assert mock_ws.cell.call_count == 4


class TestImportData:
    """import_data のテスト"""

    def test_returns_false_on_exception(self, mock_config_manager):
        """例外発生時にFalseを返すことを確認"""
        mock_config_manager.config = {'Paths': {'output_path': '/nonexistent'}}
        result = csv_data_importer.import_data()
        assert result is False

    def test_returns_true_on_success(self, mock_config_manager, tmp_path):
        """正常処理時にTrueを返すことを確認"""
        mock_config_manager.config = {'Paths': {'output_path': str(tmp_path)}}

        excel_file = tmp_path / 'IPCL検査データ注文書.xlsm'
        excel_file.touch()

        mock_workbook = MagicMock()
        mock_ws = MagicMock()
        mock_workbook.__getitem__ = MagicMock(return_value=mock_ws)
        mock_workbook.active = None

        with patch('service.csv_data_importer.load_workbook', return_value=mock_workbook), \
             patch('subprocess.Popen'):
            result = csv_data_importer.import_data()

        assert result is True

    def test_skips_iclsize_csv_when_missing(self, mock_config_manager, tmp_path):
        """ICLSIZE CSVが存在しない場合でもエラーにならないことを確認"""
        mock_config_manager.config = {'Paths': {'output_path': str(tmp_path)}}

        excel_file = tmp_path / 'IPCL検査データ注文書.xlsm'
        excel_file.touch()

        mock_workbook = MagicMock()
        mock_ws = MagicMock()
        mock_workbook.__getitem__ = MagicMock(return_value=mock_ws)

        with patch('service.csv_data_importer.load_workbook', return_value=mock_workbook), \
             patch('subprocess.Popen'):
            result = csv_data_importer.import_data()

        assert result is True

    def test_returns_false_when_excel_template_missing(self, mock_config_manager, tmp_path):
        """Excelテンプレートが存在しない場合にFalseを返すことを確認"""
        mock_config_manager.config = {'Paths': {'output_path': str(tmp_path)}}
        result = csv_data_importer.import_data()
        assert result is False

    def test_reads_iclsize_csv_when_present(self, mock_config_manager, tmp_path):
        """ICLSIZE CSVが存在する場合に読み込まれることを確認"""
        mock_config_manager.config = {'Paths': {'output_path': str(tmp_path)}}

        excel_file = tmp_path / 'IPCL検査データ注文書.xlsm'
        excel_file.touch()

        # ICLSIZE CSVを作成
        iclsize_csv = tmp_path / 'ICLSIZE_data.csv'
        iclsize_csv.write_text(
            'ファイル名,検査眼,検査日,CCT (μm),WTW (mm),ACW (mm),CLR (μm),ATA (mm),ACD (mm)\n'
            'r.jpg,R,2026-01-01,500.0,11.5,12.0,600.0,11.0,3.0\n',
            encoding='utf-8-sig'
        )

        mock_workbook = MagicMock()
        mock_ws = MagicMock()
        mock_workbook.__getitem__ = MagicMock(return_value=mock_ws)

        with patch('service.csv_data_importer.load_workbook', return_value=mock_workbook), \
             patch('subprocess.Popen'):
            result = csv_data_importer.import_data()

        assert result is True

    def test_reads_real_csv_when_present(self, mock_config_manager, tmp_path):
        """Real CSVが存在する場合に読み込まれることを確認"""
        mock_config_manager.config = {'Paths': {'output_path': str(tmp_path)}}

        excel_file = tmp_path / 'IPCL検査データ注文書.xlsm'
        excel_file.touch()

        # Real CSVを作成
        real_csv = tmp_path / 'Real_data.csv'
        real_csv.write_text(
            'ファイル名,検査眼,検査日,Ks (D),Kf (D),CYL (D),Axis (°),AvgK (D),AA (％),ACCP (D),種別\n'
            'r.jpg,R,2026-01-01,43.5,42.0,-1.5,90,42.75,8.0,41.0,元データ\n',
            encoding='utf-8-sig'
        )

        mock_workbook = MagicMock()
        mock_ws = MagicMock()
        mock_workbook.__getitem__ = MagicMock(return_value=mock_ws)

        with patch('service.csv_data_importer.load_workbook', return_value=mock_workbook), \
             patch('subprocess.Popen'):
            result = csv_data_importer.import_data()

        assert result is True

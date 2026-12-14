from collections.abc import Callable, Iterator
from datetime import datetime
from pathlib import Path
from unittest.mock import MagicMock, patch

import pandas as pd
import pytest
from openpyxl import Workbook, load_workbook

from service import csv_data_importer
from utils.config_manager import ConfigManager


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


ICLSIZE_HEADER = 'ファイル名,検査眼,検査日,CCT (μm),WTW (mm),ACW (mm),CLR (μm),ATA (mm),ACD (mm)\n'
REAL_HEADER = 'ファイル名,検査眼,検査日,Ks (D),Kf (D),CYL (D),Axis (°),AvgK (D),AA (％),ACCP (D),種別\n'


def write_iclsize_csv(directory: Path, rows_per_eye: int = 1) -> None:
    rows = [f'{eye}{i}.jpg,{eye},2026/01/01,500.0,11.5,12.0,600.0,11.0,3.0\n'
            for eye in 'RL' for i in range(rows_per_eye)]
    (directory / 'ICLSIZE_data.csv').write_text(ICLSIZE_HEADER + ''.join(rows), encoding='utf-8-sig')


def write_real_csv(directory: Path, rows_per_eye: int = 1) -> None:
    rows = [f'{eye}{i}.jpg,{eye},2026/01/01,43.5,42.0,-1.5,90,42.75,8.0,41.0,元データ\n'
            for eye in 'RL' for i in range(rows_per_eye)]
    (directory / 'Real_data.csv').write_text(REAL_HEADER + ''.join(rows), encoding='utf-8-sig')


class TestImportData:
    """import_data のテスト"""

    @pytest.fixture
    def downloads(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
        """注文書テンプレートとダウンロードフォルダを一時フォルダに用意する"""
        workbook = Workbook()
        workbook.create_sheet('基本情報')
        workbook.create_sheet('転記データ')
        workbook.save(tmp_path / 'IPCL検査データ注文書.xlsm')

        monkeypatch.setattr(Path, 'home', lambda: tmp_path / 'home')
        downloads_path = tmp_path / 'home' / 'Downloads'
        downloads_path.mkdir(parents=True)
        return downloads_path

    @pytest.fixture(autouse=True)
    def mock_popen(self) -> Iterator[MagicMock]:
        """Excelとエクスプローラーを起動させない"""
        with patch('service.csv_data_importer.subprocess.Popen') as popen:
            yield popen

    def test_transfers_each_csv_to_fixed_position(self, config_ini: ConfigManager, tmp_path: Path, downloads: Path) -> None:
        """CSVが列の順序のまま決まった行に転記されることを確認"""
        write_iclsize_csv(tmp_path)
        write_real_csv(tmp_path)

        csv_data_importer.import_data(config_ini)

        saved_file = next(downloads.glob('*.xlsm'))
        worksheet = load_workbook(saved_file)['転記データ']
        examination_date = datetime(2026, 1, 1)
        iclsize_values = [examination_date, 500, 11.5, 12, 600, 11, 3]
        real_values = [examination_date, 43.5, 42, -1.5, 90, 42.75, 8, 41, '元データ']
        assert [c.value for c in worksheet[2]][:9] == ['R0.jpg', 'R', *iclsize_values]
        assert [c.value for c in worksheet[11]][:9] == ['L0.jpg', 'L', *iclsize_values]
        assert [c.value for c in worksheet[22]][:11] == ['R0.jpg', 'R', *real_values]
        assert [c.value for c in worksheet[26]][:11] == ['L0.jpg', 'L', *real_values]

    @pytest.mark.parametrize('write_csv', [write_iclsize_csv, write_real_csv])
    def test_one_missing_csv_is_allowed(
            self, config_ini: ConfigManager, write_csv: Callable[[Path], None], tmp_path: Path, downloads: Path) -> None:
        """片方のCSVだけでも注文書が作られることを確認"""
        write_csv(tmp_path)
        csv_data_importer.import_data(config_ini)
        assert len(list(downloads.iterdir())) == 1

    def test_both_csv_missing_raises(
            self, config_ini: ConfigManager, downloads: Path, mock_popen: MagicMock) -> None:
        """CSVが両方ない場合は空の注文書を作らずエラーになることを確認"""
        with pytest.raises(ValueError, match='検査データがありません'):
            csv_data_importer.import_data(config_ini)
        assert list(downloads.iterdir()) == []
        mock_popen.assert_not_called()

    @pytest.mark.parametrize(('write_csv', 'max_rows'), [(write_iclsize_csv, 9), (write_real_csv, 4)])
    def test_row_count_over_limit_raises(
            self, config_ini: ConfigManager, write_csv: Callable[[Path, int], None], max_rows: int,
            tmp_path: Path, downloads: Path) -> None:
        """上限までは転記でき、上限を超えると切り捨てずエラーになることを確認"""
        write_csv(tmp_path, max_rows)
        csv_data_importer.import_data(config_ini)
        saved_files = list(downloads.iterdir())
        assert len(saved_files) == 1
        saved_files[0].unlink()

        write_csv(tmp_path, max_rows + 1)
        with pytest.raises(ValueError, match='右眼'):
            csv_data_importer.import_data(config_ini)
        assert list(downloads.iterdir()) == []

    def test_missing_template_raises(self, config_ini: ConfigManager, tmp_path: Path) -> None:
        """テンプレートがない場合に原因の例外が伝わることを確認"""
        write_real_csv(tmp_path)
        with pytest.raises(FileNotFoundError):
            csv_data_importer.import_data(config_ini)

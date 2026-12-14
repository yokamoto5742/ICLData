import pandas as pd
import pytest
from unittest.mock import MagicMock

from service import csv_data_importer


@pytest.fixture
def sample_iclsize_df():
    """ICLSIZE用サンプルDataFrame"""
    return pd.DataFrame({
        'ファイル名': ['test.jpg'],
        '検査眼': ['R'],
        '検査日': pd.to_datetime(['2026-01-01']),
        'CCT': [500.0],
        'WTW': [11.5],
        'ACW': [12.0],
        'CLR': [600.0],
        'ATA': [11.0],
        'ACD': [3.0],
    })


class TestWriteDataToWorksheet:
    """write_data_to_worksheet 関数のテスト"""

    def test_writes_correct_number_of_rows(self, sample_iclsize_df):
        """指定した行数分のデータが書き込まれることを確認"""
        mock_ws = MagicMock()
        csv_data_importer.write_data_to_worksheet(
            sample_iclsize_df, mock_ws, 'R', start_row=2, num_rows=1, num_cols=3
        )
        # 1行×3列 = 3回 cell() が呼ばれるはず
        assert mock_ws.cell.call_count == 3

    def test_filters_by_eye_type(self):
        """指定した検査眼のデータのみが書き込まれることを確認"""
        df = pd.DataFrame({
            'ファイル名': ['right.jpg', 'left.jpg'],
            '検査眼': ['R', 'L'],
            'CCT': [500.0, 510.0],
        })
        mock_ws = MagicMock()
        csv_data_importer.write_data_to_worksheet(
            df, mock_ws, 'R', start_row=2, num_rows=9, num_cols=3
        )
        # Rのみ1行 × 3列 = 3回
        assert mock_ws.cell.call_count == 3

    def test_no_data_for_eye_type_writes_nothing(self, sample_iclsize_df):
        """該当する検査眼データがない場合は何も書き込まれないことを確認"""
        mock_ws = MagicMock()
        csv_data_importer.write_data_to_worksheet(
            sample_iclsize_df, mock_ws, 'L', start_row=11, num_rows=9, num_cols=3
        )
        mock_ws.cell.assert_not_called()

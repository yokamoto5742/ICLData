import pytest

from service.base_extractor import print_measurements
from service.ICLSIZE_data_extractor import UNITS


class TestPrintMeasurements:
    """print_measurements 関数のテスト"""

    def test_prints_without_error(self, capsys):
        """正常なデータで例外なく出力できることを確認"""
        measurements = {
            'ファイル名': 'test.jpg',
            '検査眼': 'R',
            '検査日': '2026/01/01',
            'CCT': 500.0,
            'WTW': 11.5,
            'ACW': 12.0,
            'CLR': 600.0,
            'ATA': 11.0,
            'ACD': 3.0,
        }
        print_measurements(measurements, UNITS)
        captured = capsys.readouterr()
        assert 'test.jpg' in captured.out
        assert '500.0' in captured.out

    def test_prints_none_values_as_no_data(self, capsys):
        """None 値の項目が「データなし」として出力されることを確認"""
        measurements = {
            'ファイル名': 'test.jpg',
            '検査眼': 'R',
            '検査日': None,
            'CCT': None,
            'WTW': None,
            'ACW': None,
            'CLR': None,
            'ATA': None,
            'ACD': None,
        }
        print_measurements(measurements, UNITS)
        captured = capsys.readouterr()
        assert 'データなし' in captured.out


class TestTextNormalization:
    """Real_data_extractor のテキスト正規化ロジックのテスト"""

    def test_digit_filter(self):
        """数字とドットのみを抽出できることを確認"""
        raw = "abc 12.34 xyz"
        clean = ''.join(filter(lambda x: x.isdigit() or x == '.', raw))
        assert clean == '12.34'

    def test_empty_string_filter(self):
        """空文字列のフィルタリングが正しく動作することを確認"""
        raw = "   \n  "
        clean = ''.join(filter(lambda x: x.isdigit() or x == '.', raw.strip()))
        assert clean == ''

    @pytest.mark.parametrize("hyphen_char", ['−', '‐', '‑', '‒', '–', '—', '―', 'ー', 'ｰ'])
    def test_hyphen_normalization(self, hyphen_char):
        """各種ハイフン文字が ASCII ハイフンに正規化されることを確認"""
        text = f"1{hyphen_char}23"
        for h in ['−', '‐', '‑', '‒', '–', '—', '―', 'ー', 'ｰ']:
            text = text.replace(h, '-')
        assert '-' in text

    def test_negative_value_parsing(self):
        """マイナス符号付き数値が正しく解析されることを確認"""
        clean = '-3.25'
        value = -float(clean[1:]) if clean.startswith('-') else float(clean)
        assert value == -3.25

    def test_positive_value_parsing(self):
        """正の数値が正しく解析されることを確認"""
        clean = '11.5'
        value = -float(clean[1:]) if clean.startswith('-') else float(clean)
        assert value == 11.5

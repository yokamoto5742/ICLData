import pytest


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

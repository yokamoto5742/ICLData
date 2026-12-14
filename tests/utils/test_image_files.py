from pathlib import Path

from utils.image_files import list_jpeg_files


def test_lists_only_jpegs_in_name_order(tmp_path: Path) -> None:
    """JPEGだけをファイル名順に返すことを確認"""
    for name in ('b.jpeg', 'a.JPG', 'c.jpg', 'd.png'):
        (tmp_path / name).touch()
    assert [path.name for path in list_jpeg_files(tmp_path)] == ['a.JPG', 'b.jpeg', 'c.jpg']

from pathlib import Path

import pytest

from service.image_management_service import ImageManagementService, get_prefix_from_path
from utils.config_manager import ConfigManager


@pytest.fixture
def desktop(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """ホームフォルダを一時フォルダに差し替えたデスクトップ"""
    monkeypatch.setattr(Path, 'home', lambda: tmp_path / 'home')
    desktop_path = tmp_path / 'home' / 'Desktop'
    desktop_path.mkdir(parents=True)
    return desktop_path


def test_prefix_uses_last_two_folders() -> None:
    """末尾2階層のフォルダ名からプレフィックスを作ることを確認"""
    assert get_prefix_from_path(Path('/root/Parent/Child')) == 'Parent_Child_'


class TestMoveFromDesktop:
    """move_from_desktop のテスト"""

    def test_moves_only_numeric_jpegs_with_prefix(
            self, config_ini: ConfigManager, tmp_image_dirs: dict[str, Path], desktop: Path) -> None:
        """数字のみのJPEGだけがプレフィックス付きで移動されることを確認"""
        (desktop / '1.jpg').write_bytes(b'one')
        (desktop / 'photo.jpg').touch()
        (desktop / '2.png').touch()

        assert ImageManagementService(config_ini).move_from_desktop('Right_Real') == 1

        assert (tmp_image_dirs['Right_Real'] / 'Right_Real_1.jpg').read_bytes() == b'one'
        assert sorted(p.name for p in desktop.iterdir()) == ['2.png', 'photo.jpg']

    def test_missing_destination_raises(self, config_ini: ConfigManager, desktop: Path) -> None:
        """移動先フォルダがない場合にFileNotFoundErrorになることを確認"""
        with pytest.raises(FileNotFoundError):
            ImageManagementService(config_ini).move_from_desktop('Right_Real')

    def test_same_name_is_not_overwritten(
            self, config_ini: ConfigManager, tmp_image_dirs: dict[str, Path], desktop: Path) -> None:
        """同名ファイルがある場合は1枚も移動せず、既存の画像を残すことを確認"""
        existing = tmp_image_dirs['Right_Real'] / 'Right_Real_2.jpg'
        existing.write_bytes(b'old')
        (desktop / '1.jpg').write_bytes(b'one')
        (desktop / '2.jpg').write_bytes(b'new')

        with pytest.raises(FileExistsError):
            ImageManagementService(config_ini).move_from_desktop('Right_Real')

        assert existing.read_bytes() == b'old'
        assert (desktop / '1.jpg').exists()
        assert (desktop / '2.jpg').read_bytes() == b'new'


class TestReturnToDesktop:
    """return_to_desktop のテスト"""

    def test_restores_original_name(
            self, config_ini: ConfigManager, tmp_image_dirs: dict[str, Path], desktop: Path) -> None:
        """プレフィックスを除いた名前でデスクトップに戻ることを確認"""
        (tmp_image_dirs['Right_Real'] / 'Right_Real_1.jpg').touch()

        assert ImageManagementService(config_ini).return_to_desktop('右眼 Real') == 1

        assert (desktop / '1.jpg').exists()

    def test_same_name_is_not_overwritten(
            self, config_ini: ConfigManager, tmp_image_dirs: dict[str, Path], desktop: Path) -> None:
        """デスクトップに同名ファイルがある場合は上書きしないことを確認"""
        source = tmp_image_dirs['Right_Real'] / 'Right_Real_1.jpg'
        source.write_bytes(b'stored')
        (desktop / '1.jpg').write_bytes(b'desktop')

        with pytest.raises(FileExistsError):
            ImageManagementService(config_ini).return_to_desktop('右眼 Real')

        assert source.read_bytes() == b'stored'
        assert (desktop / '1.jpg').read_bytes() == b'desktop'

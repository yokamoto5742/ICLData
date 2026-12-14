from pathlib import Path
from typing import cast
from unittest.mock import MagicMock, patch


def make_viewer():
    """ImageViewerインスタンスをモックで生成する"""
    from service.image_viewer import ImageViewer
    viewer = ImageViewer.__new__(ImageViewer)
    viewer.image_files = []
    viewer.current_index = 0
    viewer.current_pixmap = None
    viewer.show_image = MagicMock()
    return viewer


class TestLoadImages:
    """load_images のテスト"""

    def test_loads_jpg_files(self, tmp_path):
        """JPGファイルが画像リストに追加されることを確認"""
        (tmp_path / 'a.jpg').touch()
        (tmp_path / 'b.jpeg').touch()

        viewer = make_viewer()
        viewer.load_images(tmp_path)

        assert len(viewer.image_files) == 2
        cast(MagicMock, viewer.show_image).assert_called_once_with(0)

    def test_empty_directory_shows_warning(self, tmp_path):
        """空のディレクトリでwarningが表示されることを確認"""
        viewer = make_viewer()

        with patch('PyQt6.QtWidgets.QMessageBox.warning') as mock_warn:
            viewer.load_images(tmp_path)

        mock_warn.assert_called_once()

    def test_ignores_non_jpg_files(self, tmp_path):
        """非JPGファイルが無視されることを確認"""
        (tmp_path / 'img.jpg').touch()
        (tmp_path / 'doc.txt').touch()

        viewer = make_viewer()
        viewer.load_images(tmp_path)

        assert len(viewer.image_files) == 1

    def test_load_twice_accumulates_files(self, tmp_path):
        """load_imagesを2回呼ぶとファイルが累積されることを確認"""
        dir1 = tmp_path / 'd1'
        dir1.mkdir()
        (dir1 / 'a.jpg').touch()

        viewer = make_viewer()
        viewer.load_images(dir1)
        viewer.load_images(dir1)

        assert len(viewer.image_files) == 2


class TestShowNextImage:
    """show_next_image のテスト"""

    def test_increments_index(self):
        """show_next_imageがインデックスを1増やすことを確認"""
        viewer = make_viewer()
        viewer.image_files = [Path('a.jpg'), Path('b.jpg'), Path('c.jpg')]
        viewer.current_index = 0

        viewer.show_next_image()

        cast(MagicMock, viewer.show_image).assert_called_once_with(1)

    def test_does_not_exceed_last_index(self):
        """最後のインデックスを超えないことを確認"""
        viewer = make_viewer()
        viewer.image_files = [Path('a.jpg'), Path('b.jpg')]
        viewer.current_index = 1

        viewer.show_next_image()

        cast(MagicMock, viewer.show_image).assert_not_called()

    def test_from_middle_goes_to_next(self):
        """中間インデックスから次へ移動することを確認"""
        viewer = make_viewer()
        viewer.image_files = [Path('a.jpg'), Path('b.jpg'), Path('c.jpg')]
        viewer.current_index = 1

        viewer.show_next_image()

        cast(MagicMock, viewer.show_image).assert_called_once_with(2)


class TestShowPreviousImage:
    """show_previous_image のテスト"""

    def test_decrements_index(self):
        """show_previous_imageがインデックスを1減らすことを確認"""
        viewer = make_viewer()
        viewer.image_files = [Path('a.jpg'), Path('b.jpg'), Path('c.jpg')]
        viewer.current_index = 2

        viewer.show_previous_image()

        cast(MagicMock, viewer.show_image).assert_called_once_with(1)

    def test_does_not_go_below_zero(self):
        """インデックスが0を下回らないことを確認"""
        viewer = make_viewer()
        viewer.image_files = [Path('a.jpg'), Path('b.jpg')]
        viewer.current_index = 0

        viewer.show_previous_image()

        cast(MagicMock, viewer.show_image).assert_not_called()

    def test_from_last_goes_to_previous(self):
        """最後のインデックスから前へ移動することを確認"""
        viewer = make_viewer()
        viewer.image_files = [Path('a.jpg'), Path('b.jpg'), Path('c.jpg')]
        viewer.current_index = 2

        viewer.show_previous_image()

        cast(MagicMock, viewer.show_image).assert_called_once_with(1)


class TestShowImage:
    """show_image のテスト（実メソッド）"""

    def test_invalid_index_does_nothing(self):
        """範囲外のインデックスで何も起きないことを確認"""
        from service.image_viewer import ImageViewer
        viewer = ImageViewer.__new__(ImageViewer)
        viewer.image_files = [Path('a.jpg')]
        viewer.current_index = 0
        viewer.current_pixmap = None

        with patch('PyQt6.QtGui.QImageReader') as mock_reader_cls:
            # show_imageを実際に呼び出す（インデックス範囲外）
            viewer.show_image(5)

        mock_reader_cls.assert_not_called()

    def test_valid_index_reads_image(self, tmp_path):
        """有効なインデックスでQImageReaderが呼び出されることを確認"""
        img_file = tmp_path / 'test.jpg'
        (tmp_path / 'test.jpg').touch()

        from service.image_viewer import ImageViewer
        viewer = ImageViewer.__new__(ImageViewer)
        viewer.image_files = [img_file]
        viewer.current_index = 0
        viewer.current_pixmap = None
        viewer.image_label = MagicMock()
        viewer.scroll_area = MagicMock()
        viewer.setWindowTitle = MagicMock()
        viewer.update_image_display = MagicMock()

        mock_image = MagicMock()
        mock_image.isNull.return_value = False
        mock_image.convertToFormat.return_value = mock_image

        with patch('service.image_viewer.QImageReader') as mock_reader_cls, \
             patch('service.image_viewer.QPixmap'), \
             patch('service.image_viewer.QMessageBox.warning'):

            mock_reader = MagicMock()
            mock_reader.read.return_value = mock_image
            mock_reader_cls.return_value = mock_reader

            viewer.show_image(0)

        mock_reader_cls.assert_called_once_with(str(img_file))

    def test_null_image_shows_warning(self, tmp_path):
        """破損画像（isNull=True）でwarningが表示されることを確認"""
        img_file = tmp_path / 'corrupt.jpg'
        (tmp_path / 'corrupt.jpg').touch()

        from service.image_viewer import ImageViewer
        viewer = ImageViewer.__new__(ImageViewer)
        viewer.image_files = [img_file]
        viewer.current_index = 0
        viewer.current_pixmap = None

        mock_image = MagicMock()
        mock_image.isNull.return_value = True
        mock_image.convertToFormat.return_value = mock_image

        with patch('service.image_viewer.QImageReader') as mock_reader_cls, \
             patch('service.image_viewer.QMessageBox.warning') as mock_warn:

            mock_reader = MagicMock()
            mock_reader.read.return_value = mock_image
            mock_reader_cls.return_value = mock_reader

            viewer.show_image(0)

        mock_warn.assert_called_once()

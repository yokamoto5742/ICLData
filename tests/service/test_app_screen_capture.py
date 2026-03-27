from unittest.mock import patch, MagicMock


class TestImageViewerNavigation:
    """ImageViewer の画像ナビゲーション機能のテスト"""

    def test_show_next_image_increments_index(self):
        """show_next_image が current_index を増加させることを確認"""
        with patch('service.ImageViewer.read_config') as mock_cfg, \
             patch('PyQt6.QtWidgets.QMainWindow.__init__', return_value=None), \
             patch('PyQt6.QtWidgets.QWidget'), \
             patch('PyQt6.QtWidgets.QScrollArea'), \
             patch('PyQt6.QtWidgets.QLabel'), \
             patch('PyQt6.QtWidgets.QPushButton'), \
             patch('PyQt6.QtWidgets.QVBoxLayout'), \
             patch('PyQt6.QtWidgets.QHBoxLayout'), \
             patch('PyQt6.QtGui.QShortcut'):

            mock_cfg.return_value = {
                'image_path': '/mock/path',
                'window_width': 1200,
                'window_height': 1000,
                'window_x': 0,
                'window_y': 0,
            }

            from service.ImageViewer import ImageViewer
            viewer = ImageViewer.__new__(ImageViewer)
            viewer.image_files = ['a.jpg', 'b.jpg', 'c.jpg']
            viewer.current_index = 0
            viewer.show_image = MagicMock()

            viewer.show_next_image()

            viewer.show_image.assert_called_once_with(1)

    def test_show_next_image_does_not_exceed_last(self):
        """show_next_image が最後の画像を超えないことを確認"""
        from service.ImageViewer import ImageViewer
        viewer = ImageViewer.__new__(ImageViewer)
        viewer.image_files = ['a.jpg', 'b.jpg']
        viewer.current_index = 1
        viewer.show_image = MagicMock()

        viewer.show_next_image()

        viewer.show_image.assert_not_called()

    def test_show_previous_image_decrements_index(self):
        """show_previous_image が current_index を減少させることを確認"""
        from service.ImageViewer import ImageViewer
        viewer = ImageViewer.__new__(ImageViewer)
        viewer.image_files = ['a.jpg', 'b.jpg', 'c.jpg']
        viewer.current_index = 2
        viewer.show_image = MagicMock()

        viewer.show_previous_image()

        viewer.show_image.assert_called_once_with(1)

    def test_show_previous_image_does_not_go_below_zero(self):
        """show_previous_image がインデックス0を下回らないことを確認"""
        from service.ImageViewer import ImageViewer
        viewer = ImageViewer.__new__(ImageViewer)
        viewer.image_files = ['a.jpg', 'b.jpg']
        viewer.current_index = 0
        viewer.show_image = MagicMock()

        viewer.show_previous_image()

        viewer.show_image.assert_not_called()


class TestLoadImages:
    """load_images 関数のテスト"""

    def test_load_images_empty_directory(self, tmp_path):
        """空のディレクトリで load_images を呼ぶと警告が出ることを確認"""
        from service.ImageViewer import ImageViewer
        viewer = ImageViewer.__new__(ImageViewer)
        viewer.image_files = []
        viewer.current_index = 0
        viewer.show_image = MagicMock()

        with patch('PyQt6.QtWidgets.QMessageBox.warning') as mock_warning:
            viewer.load_images(str(tmp_path))
            mock_warning.assert_called_once()

    def test_load_images_with_jpg_files(self, tmp_path):
        """JPGファイルが存在する場合に画像リストに追加されることを確認"""
        from service.ImageViewer import ImageViewer
        (tmp_path / 'test.jpg').touch()
        (tmp_path / 'test2.jpeg').touch()

        viewer = ImageViewer.__new__(ImageViewer)
        viewer.image_files = []
        viewer.current_index = 0
        viewer.show_image = MagicMock()

        viewer.load_images(str(tmp_path))

        assert len(viewer.image_files) == 2
        viewer.show_image.assert_called_once_with(0)

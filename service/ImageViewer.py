import os
import glob
from PyQt6.QtWidgets import (QApplication, QMainWindow, QLabel, QScrollArea,
                             QMessageBox, QPushButton, QVBoxLayout,
                             QHBoxLayout, QWidget)
from PyQt6.QtGui import QPixmap, QImage, QImageReader, QShortcut
from PyQt6.QtCore import Qt, QSize
from utils.config_manager import ConfigManager


def read_config():
    """設定ファイルを読み込む"""
    config_manager = ConfigManager()
    config_manager.load_config()
    return {
        'image_path': config_manager.config['Paths']['Right_ICLSIZE_path'],
        'window_width': config_manager.config.getint('ImageViewer', 'window_width', fallback=1200),
        'window_height': config_manager.config.getint('ImageViewer', 'window_height', fallback=1000),
        'window_x': config_manager.config.getint('ImageViewer', 'window_x', fallback=0),
        'window_y': config_manager.config.getint('ImageViewer', 'window_y', fallback=0)
    }


class ImageViewer(QMainWindow):
    def __init__(self):
        super().__init__()
        # 設定を読み込む
        config = read_config()
        self.setWindowTitle("画像ビューアー")
        self.setGeometry(
            config['window_x'],
            config['window_y'],
            config['window_width'],
            config['window_height']
        )

        # メインウィジェットとレイアウト
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        layout = QVBoxLayout(main_widget)

        # スクロール可能な領域を作成
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        layout.addWidget(self.scroll_area)

        # 画像表示用のラベル
        self.image_label = QLabel()
        self.image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image_label.setMinimumSize(1, 1)
        self.scroll_area.setWidget(self.image_label)

        # ボタンレイアウト
        button_layout = QHBoxLayout()

        # 前へボタン
        self.prev_button = QPushButton("前へ")
        self.prev_button.clicked.connect(self.show_previous_image)
        button_layout.addWidget(self.prev_button)

        # 次へボタン
        self.next_button = QPushButton("次へ")
        self.next_button.clicked.connect(self.show_next_image)
        button_layout.addWidget(self.next_button)

        layout.addLayout(button_layout)

        # 画像リストと現在のインデックス
        self.image_files = []
        self.current_index = 0
        self.current_pixmap = None

        # キーボードショートカットの設定
        self.shortcut_left = QShortcut(Qt.Key.Key_Left, self)
        self.shortcut_left.activated.connect(self.show_previous_image)

        self.shortcut_right = QShortcut(Qt.Key.Key_Right, self)
        self.shortcut_right.activated.connect(self.show_next_image)

    def load_images(self, path):
        """指定されたパスからJPEGファイルを読み込む"""
        patterns = ['*.jpg', '*.jpeg']
        for pattern in patterns:
            self.image_files.extend(glob.glob(os.path.join(path, pattern)))

        if self.image_files:
            self.show_image(0)
        else:
            QMessageBox.warning(self, "警告", "画像が見つかりません")

    def show_image(self, index):
        if 0 <= index < len(self.image_files):
            try:
                reader = QImageReader(self.image_files[index])
                # EXIFの向き情報に従って画像を自動回転させる
                reader.setAutoTransform(True)
                # 画質設定を最高に
                reader.setQuality(100)
                # アルファチャンネルを含む形式に統一してQPixmapへの変換を安定させる
                image = reader.read().convertToFormat(QImage.Format.Format_ARGB32)

                if image.isNull():
                    QMessageBox.warning(self, "エラー", f"画像を読み込めません: {self.image_files[index]}")
                    return

                self.current_pixmap = QPixmap.fromImage(image)
                self.update_image_display()
                self.current_index = index

                self.setWindowTitle(f"画像ビューアー - {os.path.basename(self.image_files[index])} "
                                    f"({index + 1}/{len(self.image_files)})")

            except Exception as e:
                QMessageBox.warning(self, "エラー", str(e))

    def update_image_display(self):
        if self.current_pixmap and not self.current_pixmap.isNull():
            window_size = self.scroll_area.size()
            # デバイスのピクセル比を取得
            device_pixel_ratio = self.devicePixelRatio()

            # HiDPI環境でボケないよう論理サイズに物理ピクセル比を掛けた実ピクセルサイズを求める
            target_size = QSize(
                int(window_size.width() * device_pixel_ratio),
                int(window_size.height() * device_pixel_ratio)
            )

            scaled_size = self.current_pixmap.size()
            scaled_size.scale(target_size, Qt.AspectRatioMode.KeepAspectRatio)

            # 高品質なスケーリングを使用
            scaled_pixmap = self.current_pixmap.scaled(
                scaled_size,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            )

            # Qtがピクセル比を考慮して正しい論理サイズで描画するよう設定
            scaled_pixmap.setDevicePixelRatio(device_pixel_ratio)
            self.image_label.setPixmap(scaled_pixmap)

    def show_next_image(self):
        """次の画像を表示"""
        if self.current_index < len(self.image_files) - 1:
            self.show_image(self.current_index + 1)

    def show_previous_image(self):
        """前の画像を表示"""
        if self.current_index > 0:
            self.show_image(self.current_index - 1)

    def resizeEvent(self, a0):  # type: ignore[override]
        """ウィンドウリサイズ時の処理"""
        super().resizeEvent(a0)
        self.update_image_display()


def main():
    # 設定ファイルから設定を取得
    config = read_config()

    # パスが存在することを確認
    if not os.path.exists(config['image_path']):
        print(f"エラー: パス {config['image_path']} が見つかりません。")
        return

    # アプリケーションを起動
    app = QApplication([])
    viewer = ImageViewer()
    viewer.show()
    viewer.load_images(config['image_path'])
    app.exec()


if __name__ == "__main__":
    main()

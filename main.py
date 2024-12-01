import sys
import os
from pathlib import Path
from PyQt6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QPushButton,
    QMessageBox,
    QFileDialog,
    QLabel
)
from PyQt6.QtCore import Qt


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.init_ui()

    def init_ui(self):
        # メインウィンドウの設定
        self.setWindowTitle("ICLData v1.0.0")
        self.setFixedSize(400, 300)

        # メインウィジェットとレイアウトの設定
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        layout = QVBoxLayout()
        main_widget.setLayout(layout)

        # タイトルラベル
        title_label = QLabel("デスクトップの画像取り込み")
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title_label)

        # グリッドレイアウトの作成（2x2グリッド）
        grid_layout = QGridLayout()

        # 画像取り込みボタンの作成
        self.right_real_btn = QPushButton("右眼Real")
        self.left_real_btn = QPushButton("左眼Real")
        self.right_iclsize_btn = QPushButton("右眼ICLSIZE")
        self.left_iclsize_btn = QPushButton("左眼ICLSIZE")

        # グリッドにボタンを配置
        grid_layout.addWidget(self.right_real_btn, 0, 0)
        grid_layout.addWidget(self.left_real_btn, 0, 1)
        grid_layout.addWidget(self.right_iclsize_btn, 1, 0)
        grid_layout.addWidget(self.left_iclsize_btn, 1, 1)

        layout.addLayout(grid_layout)

        # 水平レイアウトの作成
        h_layout = QHBoxLayout()
        self.return_desktop_btn = QPushButton("デスクトップに戻す")
        self.open_folder_btn = QPushButton("画像フォルダを開く")
        h_layout.addWidget(self.return_desktop_btn)
        h_layout.addWidget(self.open_folder_btn)
        layout.addLayout(h_layout)

        # その他のボタンの作成
        self.extract_data_btn = QPushButton("検査データ抽出")
        self.delete_images_btn = QPushButton("検査画像削除")
        self.restore_backup_btn = QPushButton("バックアップ復元")
        self.close_btn = QPushButton("閉じる")

        # ボタンをレイアウトに追加
        layout.addWidget(self.extract_data_btn)

        h_layout2 = QHBoxLayout()
        h_layout2.addWidget(self.delete_images_btn)
        h_layout2.addWidget(self.restore_backup_btn)
        layout.addLayout(h_layout2)

        layout.addWidget(self.close_btn)

        # シグナルとスロットの接続
        self.connect_signals()

    def connect_signals(self):
        # 画像取り込みボタン
        self.right_real_btn.clicked.connect(lambda: self.import_images('Right_Real'))
        self.left_real_btn.clicked.connect(lambda: self.import_images('Left_Real'))
        self.right_iclsize_btn.clicked.connect(lambda: self.import_images('Right_ICLSIZE'))
        self.left_iclsize_btn.clicked.connect(lambda: self.import_images('Left_ICLSIZE'))

        # その他のボタン
        self.return_desktop_btn.clicked.connect(self.return_to_desktop)
        self.open_folder_btn.clicked.connect(self.open_image_folder)
        self.extract_data_btn.clicked.connect(self.extract_data)
        self.delete_images_btn.clicked.connect(self.delete_images)
        self.restore_backup_btn.clicked.connect(self.restore_backup)
        self.close_btn.clicked.connect(self.close)

    def import_images(self, folder_type):
        # 画像取り込み処理の実装
        QMessageBox.information(self, "情報", f"{folder_type}フォルダに画像を取り込みます")

    def return_to_desktop(self):
        # デスクトップに戻す処理の実装
        QMessageBox.information(self, "情報", "選択した画像をデスクトップに戻します")

    def open_image_folder(self):
        # 画像フォルダを開く処理の実装
        QMessageBox.information(self, "情報", "画像フォルダを開きます")

    def extract_data(self):
        # データ抽出処理の実装
        QMessageBox.information(self, "情報", "検査データを抽出します")

    def delete_images(self):
        # 画像削除処理の実装
        reply = QMessageBox.question(
            self,
            "確認",
            "検査画像を削除してもよろしいですか？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            QMessageBox.information(self, "情報", "検査画像を削除しました")

    def restore_backup(self):
        # バックアップ復元処理の実装
        QMessageBox.information(self, "情報", "バックアップを復元します")


def main():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == '__main__':
    main()
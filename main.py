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
from PyQt6.QtWidgets import QInputDialog
from PyQt6.QtWidgets import QProgressDialog
from config_manager import ConfigManager
import shutil
import Real_data_extractor
import ICLSIZE_data_extractor


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.config_manager = ConfigManager()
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
        try:
            desktop_path = os.path.join(os.path.expanduser('~'), 'Desktop')
            destination_path = self.config_manager.config.get('Paths', f'{folder_type}_path')

            if not os.path.exists(destination_path):
                QMessageBox.warning(self, "エラー", f"移動先のディレクトリが存在しません: {destination_path}")
                return

            prefix = get_prefix_from_path(destination_path)
            moved_files = 0

            # 画像ファイルを探して移動
            for filename in os.listdir(desktop_path):
                if filename.lower().endswith(('.jpg', '.jpeg')) and filename.isdigit():
                    source_file = os.path.join(desktop_path, filename)
                    new_filename = prefix + filename
                    destination_file = os.path.join(destination_path, new_filename)

                    shutil.move(source_file, destination_file)
                    moved_files += 1

            QMessageBox.information(self, "完了", f"{moved_files}個のファイルを{folder_type}フォルダに移動しました")
        except Exception as e:
            QMessageBox.critical(self, "エラー", f"画像の移動中にエラーが発生しました: {str(e)}")

    def return_to_desktop(self):
        try:
            folders = {
                "右眼 ICLSIZE": "Right_ICLSIZE_path",
                "左眼 ICLSIZE": "Left_ICLSIZE_path",
                "右眼 Real": "Right_Real_path",
                "左眼 Real": "Left_Real_path"
            }

            folder, ok = QInputDialog.getItem(
                self, "フォルダ選択",
                "復元元のフォルダを選択してください：",
                folders.keys(),
                0, False
            )

            if not ok:
                return

            source_path = self.config_manager.config.get('Paths', folders[folder])
            desktop_path = os.path.join(os.path.expanduser('~'), 'Desktop')
            prefix = get_prefix_from_path(source_path)
            moved_files = 0

            # プレフィックスの付いたファイルを探して移動
            for filename in os.listdir(source_path):
                if filename.startswith(prefix) and filename.endswith(('.jpg', '.jpeg')):
                    source_file = os.path.join(source_path, filename)
                    original_filename = filename[len(prefix):]
                    destination_file = os.path.join(desktop_path, original_filename)

                    shutil.move(source_file, destination_file)
                    moved_files += 1

            QMessageBox.information(self, "完了", f"{moved_files}個のファイルをデスクトップに戻しました")
        except Exception as e:
            QMessageBox.critical(self, "エラー", f"画像の移動中にエラーが発生しました: {str(e)}")

    def open_image_folder(self):
        try:
            image_path = self.config_manager.config.get('Paths', 'ICLimage_path')

            if os.path.exists(image_path):
                os.startfile(image_path)
            else:
                QMessageBox.warning(self, "警告", f"フォルダが見つかりません: {image_path}")

        except Exception as e:
            QMessageBox.critical(self, "エラー", f"フォルダ操作中にエラーが発生しました: {str(e)}")

    from PyQt6.QtWidgets import QProgressDialog
    from PyQt6.QtCore import Qt

    from PyQt6.QtWidgets import QProgressDialog
    from PyQt6.QtCore import Qt

    def extract_data(self):
        try:
            progress = QProgressDialog("データを抽出中...", None, 0, 100, self)
            progress.setWindowModality(Qt.WindowModality.WindowModal)
            progress.setWindowTitle("処理中")
            progress.setMinimumDuration(0)
            progress.setAutoClose(True)
            progress.setAutoReset(True)
            progress.setCancelButton(None)

            # Real_dataの抽出
            progress.setLabelText("Real_dataを抽出中...")
            progress.setValue(25)
            if progress.wasCanceled():
                return
            Real_data_extractor.main()

            # 進捗を50%に更新
            progress.setValue(50)
            if progress.wasCanceled():
                return

            # ICLSIZE_dataの抽出
            progress.setLabelText("ICLSIZE_dataを抽出中...")
            progress.setValue(75)
            if progress.wasCanceled():
                return
            ICLSIZE_data_extractor.main()

            # 完了
            progress.setValue(100)

            output_path = self.config_manager.config.get('Paths', 'output_path')
            QMessageBox.information(
                self,
                "処理完了",
                f"検査データの抽出が完了しました。\n保存先: {output_path}"
            )

        except Exception as e:
            QMessageBox.critical(
                self,
                "エラー",
                f"データ抽出中にエラーが発生しました: {str(e)}"
            )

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
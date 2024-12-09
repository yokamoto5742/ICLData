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
    QLabel,
    QGroupBox,
)
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QInputDialog
from PyQt6.QtWidgets import QProgressDialog
from config_manager import ConfigManager
import shutil
import Real_data_extractor
import ICLSIZE_data_extractor
import csv_data_importer
import ImageViewer

VERSION = "1.0.3"
LAST_UPDATED = "2024/12/09"

def get_prefix_from_path(path):
    parts = os.path.normpath(path).split(os.sep)
    return f"{parts[-2]}_{parts[-1]}_"

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.config_manager = ConfigManager()
        self.init_ui()
        self.connect_signals()

    def init_ui(self):
        self.setWindowTitle(f"ICLData v{VERSION}")
        self.setFixedSize(500, 700)  # ウィンドウサイズを大きく

        # メインウィジェットとレイアウトの設定
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        layout = QVBoxLayout()
        main_widget.setLayout(layout)

        # セクション1: 画像取り込み
        section1 = QGroupBox("デスクトップ上の画像取り込み")
        section1_layout = QVBoxLayout()

        # グリッドレイアウトの作成（2x2グリッド）
        grid_layout = QGridLayout()

        # 画像取り込みボタンの作成と改善
        self.right_real_btn = QPushButton("右眼 Real")
        self.left_real_btn = QPushButton("左眼 Real")
        self.right_iclsize_btn = QPushButton("右眼 ICLSIZE")
        self.left_iclsize_btn = QPushButton("左眼 ICLSIZE")

        # ボタンのスタイル改善
        primary_button_style = """
            QPushButton {
                background-color: #1976D2;
                color: white;
                border: none;
                padding: 8px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #1565C0;
            }
            QPushButton:pressed {
                background-color: #0D47A1;
            }
        """

        for btn in [self.right_real_btn, self.left_real_btn,
                    self.right_iclsize_btn, self.left_iclsize_btn]:
            btn.setStyleSheet(primary_button_style)
            btn.setMinimumHeight(50)

        # グリッドにボタンを配置
        grid_layout.addWidget(self.right_real_btn, 0, 0)
        grid_layout.addWidget(self.left_real_btn, 0, 1)
        grid_layout.addWidget(self.right_iclsize_btn, 1, 0)
        grid_layout.addWidget(self.left_iclsize_btn, 1, 1)

        section1_layout.addLayout(grid_layout)
        section1.setLayout(section1_layout)
        layout.addWidget(section1)

        # セクション2: ファイル管理
        section2 = QGroupBox("画像ファイル管理")
        section2_layout = QHBoxLayout()

        self.return_desktop_btn = QPushButton("画像をデスクトップに戻す")
        self.open_folder_btn = QPushButton("画像フォルダを開く")

        secondary_button_style = """
            QPushButton {
                background-color: #757575;
                color: white;
                border: none;
                padding: 8px;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: #616161;
            }
        """

        self.return_desktop_btn.setStyleSheet(secondary_button_style)
        self.open_folder_btn.setStyleSheet(secondary_button_style)

        section2_layout.addWidget(self.return_desktop_btn)
        section2_layout.addWidget(self.open_folder_btn)
        section2.setLayout(section2_layout)
        layout.addWidget(section2)

        # セクション3: データ処理
        section3 = QGroupBox("データ処理")
        section3_layout = QVBoxLayout()

        success_button_style = """
            QPushButton {
                background-color: #2E7D32;
                color: white;
                border: none;
                padding: 10px;
                border-radius: 5px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #1B5E20;
            }
        """

        self.extract_data_btn = QPushButton("検査データ抽出")
        self.generate_order_btn = QPushButton("計算用ファイル作成")

        self.extract_data_btn.setStyleSheet(success_button_style)
        self.generate_order_btn.setStyleSheet(success_button_style)

        section3_layout.addWidget(self.extract_data_btn)
        section3_layout.addWidget(self.generate_order_btn)
        section3.setLayout(section3_layout)
        layout.addWidget(section3)

        # セクション4: 画像表示
        section4 = QGroupBox("検査画像の表示")
        section4_layout = QVBoxLayout()

        view_grid_layout = QGridLayout()

        self.view_right_real_btn = QPushButton("右眼 Real")
        self.view_left_real_btn = QPushButton("左眼 Real")
        self.view_right_iclsize_btn = QPushButton("右眼 ICLSIZE")
        self.view_left_iclsize_btn = QPushButton("左眼 ICLSIZE")

        for btn in [self.view_right_real_btn, self.view_left_real_btn,
                    self.view_right_iclsize_btn, self.view_left_iclsize_btn]:
            btn.setStyleSheet(primary_button_style)

        view_grid_layout.addWidget(self.view_right_real_btn, 0, 0)
        view_grid_layout.addWidget(self.view_left_real_btn, 0, 1)
        view_grid_layout.addWidget(self.view_right_iclsize_btn, 1, 0)
        view_grid_layout.addWidget(self.view_left_iclsize_btn, 1, 1)

        section4_layout.addLayout(view_grid_layout)
        section4.setLayout(section4_layout)
        layout.addWidget(section4)

        # セクション5: システム管理
        section5 = QGroupBox("システム管理")
        section5_layout = QVBoxLayout()

        h_layout2 = QHBoxLayout()
        self.delete_images_btn = QPushButton("検査画像削除")
        self.restore_backup_btn = QPushButton("バックアップ復元")

        self.delete_images_btn.setStyleSheet(secondary_button_style)
        self.restore_backup_btn.setStyleSheet(secondary_button_style)

        h_layout2.addWidget(self.delete_images_btn)
        h_layout2.addWidget(self.restore_backup_btn)
        section5_layout.addLayout(h_layout2)

        danger_button_style = """
            QPushButton {
                background-color: #C62828;
                color: white;
                border: none;
                padding: 10px;
                border-radius: 4px;
                font-weight: bold;
                margin-top: 5px;
            }
            QPushButton:hover {
                background-color: #B71C1C;
            }
        """

        self.close_btn = QPushButton("アプリケーションを終了")
        self.close_btn.setStyleSheet(danger_button_style)
        section5_layout.addWidget(self.close_btn)

        section5.setLayout(section5_layout)
        layout.addWidget(section5)

    def connect_signals(self):
        # 画像取り込みボタン
        self.right_real_btn.clicked.connect(lambda: self.import_images('Right_Real'))
        self.left_real_btn.clicked.connect(lambda: self.import_images('Left_Real'))
        self.right_iclsize_btn.clicked.connect(lambda: self.import_images('Right_ICLSIZE'))
        self.left_iclsize_btn.clicked.connect(lambda: self.import_images('Left_ICLSIZE'))

        self.return_desktop_btn.clicked.connect(self.return_to_desktop)
        self.open_folder_btn.clicked.connect(self.open_image_folder)
        self.extract_data_btn.clicked.connect(self.extract_data)
        self.generate_order_btn.clicked.connect(self.generate_order_form)
        self.view_right_real_btn.clicked.connect(lambda: self.view_images('Right_Real'))
        self.view_left_real_btn.clicked.connect(lambda: self.view_images('Left_Real'))
        self.view_right_iclsize_btn.clicked.connect(lambda: self.view_images('Right_ICLSIZE'))
        self.view_left_iclsize_btn.clicked.connect(lambda: self.view_images('Left_ICLSIZE'))
        self.delete_images_btn.clicked.connect(self.delete_images)
        self.restore_backup_btn.clicked.connect(self.restore_backup)
        self.close_btn.clicked.connect(self.close_application)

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
                if filename.lower().endswith(('.jpg', '.jpeg')):  # filenameの数字チェックを修正
                    file_name_without_ext = os.path.splitext(filename)[0]
                    if file_name_without_ext.isdigit():  # 拡張子を除いた部分が数字かチェック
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

    def extract_data(self):
        try:
            progress = QProgressDialog("データを抽出中...", None, 0, 100, self)
            progress.setWindowModality(Qt.WindowModality.WindowModal)
            progress.setWindowTitle("処理中")
            progress.setMinimumDuration(0)
            progress.setAutoClose(True)
            progress.setAutoReset(True)
            progress.setCancelButton(None)

            debug_dir = Path(self.config_manager.config.get('Paths', 'processed_path'))
            if debug_dir.exists():
                shutil.rmtree(debug_dir)
            debug_dir.mkdir(exist_ok=True)

            # Real_dataの抽出
            progress.setLabelText("Real_dataを抽出中...")
            progress.setValue(25)
            if progress.wasCanceled():
                return
            Real_data_extractor.main()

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

    def generate_order_form(self):
        try:
            result = csv_data_importer.import_data()
            if result:
                QMessageBox.information(
                    self,
                    "完了",
                    "計算用ファイルを作成しました"
                )
            else:
                QMessageBox.warning(
                    self,
                    "警告",
                    "計算用ファイル作成中にエラーが発生しました。"
                )
        except Exception as e:
            QMessageBox.critical(
                self,
                "エラー",
                f"計算用ファイル作成中にエラーが発生しました: {str(e)}"
            )

    def view_images(self, folder_type):
        """指定されたフォルダタイプの画像を表示する"""
        try:
            # 設定からパスを取得
            image_path = self.config_manager.config.get('Paths', f'{folder_type}_path')

            if not os.path.exists(image_path):
                QMessageBox.warning(self, "エラー", f"画像フォルダが存在しません: {image_path}")
                return

            # 画像ビューアーを起動
            self.viewer = ImageViewer.ImageViewer()  # インスタンスをself.viewerとして保持
            self.viewer.show()
            self.viewer.load_images(image_path)

        except Exception as e:
            QMessageBox.critical(self, "エラー", f"画像の表示中にエラーが発生しました: {str(e)}")

    def delete_images(self):
        try:
            reply = QMessageBox.question(
                self,
                "確認",
                "検査画像を削除してもよろしいですか？\n(画像は自動的にバックアップされます)",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )

            if reply == QMessageBox.StandardButton.Yes:
                # バックアップパスの取得
                base_path = self.config_manager.config.get('Paths', 'output_path')
                backup_path = os.path.join(base_path, 'backup')

                # ICLimageフォルダのパスを取得
                iclimage_paths = [
                    self.config_manager.config.get('Paths', 'Right_ICLSIZE_path'),
                    self.config_manager.config.get('Paths', 'Left_ICLSIZE_path'),
                    self.config_manager.config.get('Paths', 'Right_Real_path'),
                    self.config_manager.config.get('Paths', 'Left_Real_path')
                ]

                # バックアップフォルダが存在する場合は中身を削除
                if os.path.exists(backup_path):
                    shutil.rmtree(backup_path)

                # バックアップフォルダを作成
                os.makedirs(backup_path)

                # 各ICLimageフォルダに対して処理を実行
                for path in iclimage_paths:
                    if os.path.exists(path):
                        # フォルダ名を取得
                        folder_name = os.path.basename(os.path.dirname(path))
                        subfolder_name = os.path.basename(path)

                        # バックアップ先のパスを作成
                        backup_subfolder = os.path.join(backup_path, folder_name, subfolder_name)
                        os.makedirs(backup_subfolder, exist_ok=True)

                        # フォルダ内のJPEGファイルを処理
                        for file in os.listdir(path):
                            if file.lower().endswith(('.jpg', '.jpeg')):
                                # ファイルをバックアップ
                                src_file = os.path.join(path, file)
                                dst_file = os.path.join(backup_subfolder, file)
                                shutil.copy2(src_file, dst_file)

                                # 元のファイルを削除
                                os.remove(src_file)

                QMessageBox.information(
                    self,
                    "完了",
                    f"検査画像を削除し、バックアップを作成しました。\nバックアップ保存先: {backup_path}"
                )

        except Exception as e:
            QMessageBox.critical(
                self,
                "エラー",
                f"画像の削除中にエラーが発生しました: {str(e)}"
            )

    def restore_backup(self):
        try:
            reply = QMessageBox.question(
                self,
                "確認",
                "バックアップから画像を復元しますか？\n(現在のフォルダ内の画像は上書きされます)",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )

            if reply == QMessageBox.StandardButton.Yes:
                # バックアップパスの取得
                base_path = self.config_manager.config.get('Paths', 'output_path')
                backup_path = os.path.join(base_path, 'backup')

                if not os.path.exists(backup_path):
                    QMessageBox.warning(
                        self,
                        "警告",
                        "バックアップフォルダが見つかりません。"
                    )
                    return

                # ICLimageフォルダのパスを取得
                iclimage_paths = [
                    self.config_manager.config.get('Paths', 'Right_ICLSIZE_path'),
                    self.config_manager.config.get('Paths', 'Left_ICLSIZE_path'),
                    self.config_manager.config.get('Paths', 'Right_Real_path'),
                    self.config_manager.config.get('Paths', 'Left_Real_path')
                ]

                # 各ICLimageフォルダに対して処理を実行
                restored_count = 0
                for path in iclimage_paths:
                    if os.path.exists(path):
                        # バックアップフォルダのパスを構築
                        folder_name = os.path.basename(os.path.dirname(path))
                        subfolder_name = os.path.basename(path)
                        backup_subfolder = os.path.join(backup_path, folder_name, subfolder_name)

                        if os.path.exists(backup_subfolder):
                            # フォルダ内の既存のJPEGファイルを削除
                            for file in os.listdir(path):
                                if file.lower().endswith(('.jpg', '.jpeg')):
                                    os.remove(os.path.join(path, file))

                            # バックアップからファイルを復元
                            for file in os.listdir(backup_subfolder):
                                if file.lower().endswith(('.jpg', '.jpeg')):
                                    src_file = os.path.join(backup_subfolder, file)
                                    dst_file = os.path.join(path, file)
                                    shutil.copy2(src_file, dst_file)
                                    restored_count += 1

                if restored_count > 0:
                    QMessageBox.information(
                        self,
                        "完了",
                        f"バックアップから{restored_count}個の画像を復元しました。"
                    )
                else:
                    QMessageBox.information(
                        self,
                        "情報",
                        "復元可能な画像が見つかりませんでした。"
                    )

        except Exception as e:
            QMessageBox.critical(
                self,
                "エラー",
                f"バックアップの復元中にエラーが発生しました: {str(e)}"
            )

    def close_application(self):
        try:
            reply = QMessageBox.question(
                self,
                "確認",
                "アプリケーションを終了します\n検査画像をバックアップしますか？",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No
            )

            if reply != QMessageBox.StandardButton.Yes:
                return False

            # バックアップパスの取得
            base_path = self.config_manager.config.get('Paths', 'output_path')
            backup_path = os.path.join(base_path, 'backup')

            # ICLimageフォルダのパスを取得
            iclimage_paths = [
                self.config_manager.config.get('Paths', 'Right_ICLSIZE_path'),
                self.config_manager.config.get('Paths', 'Left_ICLSIZE_path'),
                self.config_manager.config.get('Paths', 'Right_Real_path'),
                self.config_manager.config.get('Paths', 'Left_Real_path')
            ]

            # バックアップフォルダが存在する場合は中身を削除
            if os.path.exists(backup_path):
                shutil.rmtree(backup_path)

            # バックアップフォルダを作成
            os.makedirs(backup_path)

            # 各ICLimageフォルダに対して処理を実行
            for path in iclimage_paths:
                if os.path.exists(path):
                    # フォルダ名を取得
                    folder_name = os.path.basename(os.path.dirname(path))
                    subfolder_name = os.path.basename(path)

                    # バックアップ先のパスを作成
                    backup_subfolder = os.path.join(backup_path, folder_name, subfolder_name)
                    os.makedirs(backup_subfolder, exist_ok=True)

                    # フォルダ内のJPEGファイルを処理
                    for file in os.listdir(path):
                        if file.lower().endswith(('.jpg', '.jpeg')):
                            try:
                                # ファイルをバックアップ
                                src_file = os.path.join(path, file)
                                dst_file = os.path.join(backup_subfolder, file)
                                shutil.copy2(src_file, dst_file)

                                # 元のファイルを削除
                                os.remove(src_file)
                            except Exception as e:
                                QMessageBox.warning(
                                    self,
                                    "警告",
                                    f"ファイル処理中にエラーが発生しました: {str(e)}"
                                )

            # 完了メッセージを表示
            QMessageBox.information(
                self,
                "完了",
                "バックアップが完了しました"
            )

            self.close()
            return True

        except Exception as e:
            QMessageBox.critical(
                self,
                "エラー",
                f"終了処理中にエラーが発生しました: {str(e)}"
            )
            return False

def main():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == '__main__':
    main()
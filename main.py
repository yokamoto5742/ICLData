import shutil
import sys
from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QApplication,
    QGroupBox,
    QGridLayout,
    QHBoxLayout,
    QInputDialog,
    QMainWindow,
    QMessageBox,
    QProgressDialog,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app import __version__
from service import ICLSIZE_data_extractor
from service import ImageViewer
from service import Real_data_extractor
from service import csv_data_importer
from utils.config_manager import ConfigManager

_PRIMARY_BUTTON_STYLE = """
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

_SECONDARY_BUTTON_STYLE = """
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

_SUCCESS_BUTTON_STYLE = """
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

_DANGER_BUTTON_STYLE = """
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


def get_prefix_from_path(path: str) -> str:
    parts = Path(path).parts
    return f"{parts[-2]}_{parts[-1]}_"


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.config_manager = ConfigManager()
        self.init_ui()
        self.connect_signals()

    def init_ui(self):
        self.setWindowTitle(f"ICLData {__version__}")
        self.setFixedSize(500, 700)

        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        layout = QVBoxLayout()
        main_widget.setLayout(layout)

        layout.addWidget(self._create_import_section())
        layout.addWidget(self._create_file_management_section())
        layout.addWidget(self._create_data_processing_section())
        layout.addWidget(self._create_image_viewer_section())
        layout.addWidget(self._create_system_management_section())

    def _create_import_section(self) -> QGroupBox:
        section = QGroupBox("デスクトップ上の画像取り込み")
        layout = QVBoxLayout()
        grid = QGridLayout()

        self.right_real_btn = QPushButton("右眼 Real")
        self.left_real_btn = QPushButton("左眼 Real")
        self.right_iclsize_btn = QPushButton("右眼 ICLSIZE")
        self.left_iclsize_btn = QPushButton("左眼 ICLSIZE")

        for btn in [self.right_real_btn, self.left_real_btn,
                    self.right_iclsize_btn, self.left_iclsize_btn]:
            btn.setStyleSheet(_PRIMARY_BUTTON_STYLE)
            btn.setMinimumHeight(50)

        grid.addWidget(self.right_real_btn, 0, 0)
        grid.addWidget(self.left_real_btn, 0, 1)
        grid.addWidget(self.right_iclsize_btn, 1, 0)
        grid.addWidget(self.left_iclsize_btn, 1, 1)

        layout.addLayout(grid)
        section.setLayout(layout)
        return section

    def _create_file_management_section(self) -> QGroupBox:
        section = QGroupBox("画像ファイル管理")
        layout = QHBoxLayout()

        self.return_desktop_btn = QPushButton("画像をデスクトップに戻す")
        self.open_folder_btn = QPushButton("画像フォルダを開く")

        self.return_desktop_btn.setStyleSheet(_SECONDARY_BUTTON_STYLE)
        self.open_folder_btn.setStyleSheet(_SECONDARY_BUTTON_STYLE)

        layout.addWidget(self.return_desktop_btn)
        layout.addWidget(self.open_folder_btn)
        section.setLayout(layout)
        return section

    def _create_data_processing_section(self) -> QGroupBox:
        section = QGroupBox("データ処理")
        layout = QVBoxLayout()

        self.extract_data_btn = QPushButton("検査データ抽出")
        self.generate_order_btn = QPushButton("計算用ファイル作成")

        self.extract_data_btn.setStyleSheet(_SUCCESS_BUTTON_STYLE)
        self.generate_order_btn.setStyleSheet(_SUCCESS_BUTTON_STYLE)

        layout.addWidget(self.extract_data_btn)
        layout.addWidget(self.generate_order_btn)
        section.setLayout(layout)
        return section

    def _create_image_viewer_section(self) -> QGroupBox:
        section = QGroupBox("検査画像の表示")
        layout = QVBoxLayout()
        grid = QGridLayout()

        self.view_right_real_btn = QPushButton("右眼 Real")
        self.view_left_real_btn = QPushButton("左眼 Real")
        self.view_right_iclsize_btn = QPushButton("右眼 ICLSIZE")
        self.view_left_iclsize_btn = QPushButton("左眼 ICLSIZE")

        for btn in [self.view_right_real_btn, self.view_left_real_btn,
                    self.view_right_iclsize_btn, self.view_left_iclsize_btn]:
            btn.setStyleSheet(_PRIMARY_BUTTON_STYLE)

        grid.addWidget(self.view_right_real_btn, 0, 0)
        grid.addWidget(self.view_left_real_btn, 0, 1)
        grid.addWidget(self.view_right_iclsize_btn, 1, 0)
        grid.addWidget(self.view_left_iclsize_btn, 1, 1)

        layout.addLayout(grid)
        section.setLayout(layout)
        return section

    def _create_system_management_section(self) -> QGroupBox:
        section = QGroupBox("システム管理")
        layout = QVBoxLayout()
        h_layout = QHBoxLayout()

        self.delete_images_btn = QPushButton("検査画像削除")
        self.restore_backup_btn = QPushButton("バックアップ復元")

        self.delete_images_btn.setStyleSheet(_SECONDARY_BUTTON_STYLE)
        self.restore_backup_btn.setStyleSheet(_SECONDARY_BUTTON_STYLE)

        h_layout.addWidget(self.delete_images_btn)
        h_layout.addWidget(self.restore_backup_btn)
        layout.addLayout(h_layout)

        self.close_btn = QPushButton("アプリケーションを終了")
        self.close_btn.setStyleSheet(_DANGER_BUTTON_STYLE)
        layout.addWidget(self.close_btn)

        section.setLayout(layout)
        return section

    def connect_signals(self):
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

    def import_images(self, folder_type: str):
        try:
            desktop_path = Path.home() / 'Desktop'
            destination_path = Path(self.config_manager.config.get('Paths', f'{folder_type}_path'))

            if not destination_path.exists():
                QMessageBox.warning(self, "エラー", f"移動先のディレクトリが存在しません: {destination_path}")
                return

            prefix = get_prefix_from_path(str(destination_path))
            moved_files = 0

            for file_path in desktop_path.iterdir():
                if file_path.suffix.lower() in ('.jpg', '.jpeg'):
                    if file_path.stem.isdigit():
                        new_filename = prefix + file_path.name
                        shutil.move(str(file_path), str(destination_path / new_filename))
                        moved_files += 1

            QMessageBox.information(self, "完了", f"{moved_files}個のファイルを{folder_type}フォルダに移動しました")
        except (FileNotFoundError, PermissionError, OSError, shutil.Error) as e:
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

            source_path = Path(self.config_manager.config.get('Paths', folders[folder]))
            desktop_path = Path.home() / 'Desktop'
            prefix = get_prefix_from_path(str(source_path))
            moved_files = 0

            for file_path in source_path.iterdir():
                if file_path.name.startswith(prefix) and file_path.suffix.lower() in ('.jpg', '.jpeg'):
                    original_filename = file_path.name[len(prefix):]
                    shutil.move(str(file_path), str(desktop_path / original_filename))
                    moved_files += 1

            QMessageBox.information(self, "完了", f"{moved_files}個のファイルをデスクトップに戻しました")
        except (FileNotFoundError, PermissionError, OSError, shutil.Error) as e:
            QMessageBox.critical(self, "エラー", f"画像の移動中にエラーが発生しました: {str(e)}")

    def open_image_folder(self):
        try:
            import os
            image_path = Path(self.config_manager.config.get('Paths', 'ICLimage_path'))
            if image_path.exists():
                os.startfile(image_path)
            else:
                QMessageBox.warning(self, "警告", f"フォルダが見つかりません: {image_path}")
        except OSError as e:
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

            progress.setLabelText("Real_dataを抽出中...")
            progress.setValue(25)
            if progress.wasCanceled():
                return
            Real_data_extractor.main()

            progress.setValue(50)
            if progress.wasCanceled():
                return

            progress.setLabelText("ICLSIZE_dataを抽出中...")
            progress.setValue(75)
            if progress.wasCanceled():
                return
            ICLSIZE_data_extractor.main()

            progress.setValue(100)

            output_path = self.config_manager.config.get('Paths', 'output_path')
            QMessageBox.information(
                self,
                "処理完了",
                f"検査データの抽出が完了しました。\n保存先: {output_path}"
            )

        except Exception as e:
            QMessageBox.critical(self, "エラー", f"データ抽出中にエラーが発生しました: {str(e)}")

    def generate_order_form(self):
        try:
            result = csv_data_importer.import_data()
            if result:
                QMessageBox.information(self, "完了", "計算用ファイルを作成しました")
            else:
                QMessageBox.warning(self, "警告", "計算用ファイル作成中にエラーが発生しました。")
        except Exception as e:
            QMessageBox.critical(self, "エラー", f"計算用ファイル作成中にエラーが発生しました: {str(e)}")

    def view_images(self, folder_type: str):
        try:
            image_path = Path(self.config_manager.config.get('Paths', f'{folder_type}_path'))
            if not image_path.exists():
                QMessageBox.warning(self, "エラー", f"画像フォルダが存在しません: {image_path}")
                return

            self.viewer = ImageViewer.ImageViewer()
            self.viewer.show()
            self.viewer.load_images(str(image_path))

        except (FileNotFoundError, OSError) as e:
            QMessageBox.critical(self, "エラー", f"画像の表示中にエラーが発生しました: {str(e)}")

    def _get_backup_paths(self):
        base_path = Path(self.config_manager.config.get('Paths', 'output_path'))
        backup_path = base_path / 'backup'

        iclimage_paths = [
            self.config_manager.config.get('Paths', 'Right_ICLSIZE_path'),
            self.config_manager.config.get('Paths', 'Left_ICLSIZE_path'),
            self.config_manager.config.get('Paths', 'Right_Real_path'),
            self.config_manager.config.get('Paths', 'Left_Real_path'),
        ]

        return str(backup_path), iclimage_paths

    def _create_backup_folder(self, backup_path: str):
        backup = Path(backup_path)
        if backup.exists():
            shutil.rmtree(backup)
        backup.mkdir(parents=True)

    def _get_backup_subfolder(self, backup_path: str, path: str) -> str:
        source = Path(path)
        backup_subfolder = Path(backup_path) / source.parent.name / source.name
        backup_subfolder.mkdir(parents=True, exist_ok=True)
        return str(backup_subfolder)

    def _backup_images(self, source_path: str, backup_subfolder: str, delete_source: bool = False) -> int:
        copied_files = 0
        for file_path in Path(source_path).iterdir():
            if file_path.suffix.lower() in ('.jpg', '.jpeg'):
                try:
                    dst_file = Path(backup_subfolder) / file_path.name
                    shutil.copy2(str(file_path), str(dst_file))
                    if delete_source:
                        file_path.unlink()
                    copied_files += 1
                except (FileNotFoundError, PermissionError, OSError, shutil.Error) as e:
                    QMessageBox.warning(self, "警告", f"ファイル処理中にエラーが発生しました: {str(e)}")

        return copied_files

    def perform_backup(self, delete_source: bool = False):
        try:
            backup_path, iclimage_paths = self._get_backup_paths()
            self._create_backup_folder(backup_path)

            total_copied = 0
            for path in iclimage_paths:
                if Path(path).exists():
                    backup_subfolder = self._get_backup_subfolder(backup_path, path)
                    total_copied += self._backup_images(path, backup_subfolder, delete_source)

            processed_path = Path(self.config_manager.config.get('Paths', 'processed_path'))
            if processed_path.exists():
                for file_path in processed_path.iterdir():
                    if file_path.suffix.lower() in ('.jpg', '.jpeg'):
                        file_path.unlink()

            return total_copied, backup_path

        except (FileNotFoundError, PermissionError, OSError, shutil.Error) as e:
            QMessageBox.critical(self, "エラー", f"バックアップ処理中にエラーが発生しました: {str(e)}")
            return 0, None

    def restore_from_backup(self) -> int:
        try:
            backup_path, iclimage_paths = self._get_backup_paths()

            if not Path(backup_path).exists():
                return 0

            restored_count = 0
            for path in iclimage_paths:
                source = Path(path)
                if source.exists():
                    backup_subfolder = Path(backup_path) / source.parent.name / source.name
                    if backup_subfolder.exists():
                        for file_path in source.iterdir():
                            if file_path.suffix.lower() in ('.jpg', '.jpeg'):
                                file_path.unlink()
                        restored_count += self._backup_images(str(backup_subfolder), path)

            return restored_count

        except (FileNotFoundError, PermissionError, OSError, shutil.Error) as e:
            QMessageBox.critical(self, "エラー", f"復元処理中にエラーが発生しました: {str(e)}")
            return 0

    def delete_images(self):
        try:
            reply = QMessageBox.question(
                self,
                "確認",
                "検査画像を削除してもよろしいですか？\n(画像は自動的にバックアップされます)",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )

            if reply == QMessageBox.StandardButton.Yes:
                total_copied, backup_path = self.perform_backup(delete_source=True)
                if total_copied > 0:
                    QMessageBox.information(
                        self,
                        "完了",
                        f"検査画像を削除し、バックアップを作成しました。\nバックアップ保存先: {backup_path}"
                    )

        except (FileNotFoundError, PermissionError, OSError, shutil.Error) as e:
            QMessageBox.critical(self, "エラー", f"画像の削除中にエラーが発生しました: {str(e)}")

    def restore_backup(self):
        try:
            reply = QMessageBox.question(
                self,
                "確認",
                "バックアップから画像を復元しますか？\n(現在のフォルダ内の画像は上書きされます)",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )

            if reply == QMessageBox.StandardButton.Yes:
                restored_count = self.restore_from_backup()
                if restored_count > 0:
                    QMessageBox.information(
                        self,
                        "完了",
                        f"バックアップから{restored_count}個の画像を復元しました。"
                    )
                else:
                    QMessageBox.information(self, "情報", "復元可能な画像が見つかりませんでした。")

        except (FileNotFoundError, PermissionError, OSError, shutil.Error) as e:
            QMessageBox.critical(self, "エラー", f"バックアップの復元中にエラーが発生しました: {str(e)}")

    def close_application(self):
        try:
            reply = QMessageBox.question(
                self,
                "確認",
                "アプリケーションを終了します\n検査画像をバックアップしますか？",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No
            )

            if reply == QMessageBox.StandardButton.Yes:
                total_copied, backup_path = self.perform_backup(delete_source=True)
                if total_copied > 0:
                    QMessageBox.information(self, "完了", "バックアップが完了しました")

            self.close()
            return True

        except (FileNotFoundError, PermissionError, OSError, shutil.Error) as e:
            QMessageBox.critical(self, "エラー", f"終了処理中にエラーが発生しました: {str(e)}")
            return False


def main():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == '__main__':
    main()

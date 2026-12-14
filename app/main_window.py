import logging
from collections.abc import Callable

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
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
from app.backup_manager import BackupManager
from app.button_styles import (
    DANGER_BUTTON_STYLE,
    PRIMARY_BUTTON_STYLE,
    SECONDARY_BUTTON_STYLE,
    SUCCESS_BUTTON_STYLE,
)
from service import csv_data_importer
from service import extraction_service
from service import image_management_service
from service import image_viewer
from utils.config_manager import ConfigManager
from utils.constants import FOLDER_CONFIG_KEYS


class MainWindow(QMainWindow):
    def __init__(self, config: ConfigManager) -> None:
        super().__init__()
        self.config_manager = config
        self.backup_manager = BackupManager(config)
        self.image_service = image_management_service.ImageManagementService(config)
        self.init_ui()
        self.connect_signals()

    def init_ui(self) -> None:
        self.setWindowTitle(f"ICLData v{__version__}")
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

    def _create_folder_button_grid(self, on_click: Callable[[str], None], min_height: int = 0) -> QGridLayout:
        """右眼・左眼 × Real・ICLSIZE の4つのボタンを並べ、押したフォルダの種類をon_clickに渡す"""
        grid = QGridLayout()
        for row, image_type in enumerate(('Real', 'ICLSIZE')):
            for column, (side, label) in enumerate((('Right', '右眼'), ('Left', '左眼'))):
                button = QPushButton(f"{label} {image_type}")
                button.setStyleSheet(PRIMARY_BUTTON_STYLE)
                button.setMinimumHeight(min_height)
                button.clicked.connect(lambda _checked, folder=f'{side}_{image_type}': on_click(folder))
                grid.addWidget(button, row, column)
        return grid

    def _create_import_section(self) -> QGroupBox:
        section = QGroupBox("デスクトップ上の画像取り込み")
        layout = QVBoxLayout()
        layout.addLayout(self._create_folder_button_grid(self.import_images, min_height=50))
        section.setLayout(layout)
        return section

    def _create_file_management_section(self) -> QGroupBox:
        section = QGroupBox("画像ファイル管理")
        layout = QHBoxLayout()

        self.return_desktop_btn = QPushButton("画像をデスクトップに戻す")
        self.open_folder_btn = QPushButton("画像フォルダを開く")

        self.return_desktop_btn.setStyleSheet(SECONDARY_BUTTON_STYLE)
        self.open_folder_btn.setStyleSheet(SECONDARY_BUTTON_STYLE)

        layout.addWidget(self.return_desktop_btn)
        layout.addWidget(self.open_folder_btn)
        section.setLayout(layout)
        return section

    def _create_data_processing_section(self) -> QGroupBox:
        section = QGroupBox("データ処理")
        layout = QVBoxLayout()

        self.extract_data_btn = QPushButton("検査データ抽出")
        self.generate_order_btn = QPushButton("計算用ファイル作成")

        self.extract_data_btn.setStyleSheet(SUCCESS_BUTTON_STYLE)
        self.generate_order_btn.setStyleSheet(SUCCESS_BUTTON_STYLE)

        layout.addWidget(self.extract_data_btn)
        layout.addWidget(self.generate_order_btn)
        section.setLayout(layout)
        return section

    def _create_image_viewer_section(self) -> QGroupBox:
        section = QGroupBox("検査画像表示")
        layout = QVBoxLayout()
        layout.addLayout(self._create_folder_button_grid(self.view_images))
        section.setLayout(layout)
        return section

    def _create_system_management_section(self) -> QGroupBox:
        section = QGroupBox("設定")
        layout = QVBoxLayout()
        h_layout = QHBoxLayout()

        self.delete_images_btn = QPushButton("検査画像削除")
        self.restore_backup_btn = QPushButton("バックアップ復元")

        self.delete_images_btn.setStyleSheet(SECONDARY_BUTTON_STYLE)
        self.restore_backup_btn.setStyleSheet(SECONDARY_BUTTON_STYLE)

        h_layout.addWidget(self.delete_images_btn)
        h_layout.addWidget(self.restore_backup_btn)
        layout.addLayout(h_layout)

        self.close_btn = QPushButton("終了")
        self.close_btn.setStyleSheet(DANGER_BUTTON_STYLE)
        layout.addWidget(self.close_btn)

        section.setLayout(layout)
        return section

    def connect_signals(self) -> None:
        self.return_desktop_btn.clicked.connect(self.return_to_desktop)
        self.open_folder_btn.clicked.connect(self.open_image_folder)
        self.extract_data_btn.clicked.connect(self.extract_data)
        self.generate_order_btn.clicked.connect(self.generate_order_form)
        self.delete_images_btn.clicked.connect(self.delete_images)
        self.restore_backup_btn.clicked.connect(self.restore_backup)
        self.close_btn.clicked.connect(self.close_application)

    def import_images(self, folder_type: str) -> None:
        try:
            moved_files = self.image_service.move_from_desktop(folder_type)
            QMessageBox.information(self, "完了", f"{moved_files}個の画像ファイルを{folder_type}フォルダに移動しました")
        except FileNotFoundError as e:
            QMessageBox.warning(self, "エラー", str(e))
        except OSError as e:
            QMessageBox.critical(self, "エラー", f"画像ファイルの移動中にエラーが発生しました: {str(e)}")

    def return_to_desktop(self) -> None:
        try:
            folder, ok = QInputDialog.getItem(
                self, "フォルダ選択",
                "デスクトップに戻す画像フォルダを選択してください：",
                list(FOLDER_CONFIG_KEYS.keys()),
                0, False
            )
            if not ok:
                return
            moved_files = self.image_service.return_to_desktop(folder)
            QMessageBox.information(self, "完了", f"{moved_files}個の画像ファイルをデスクトップに戻しました")
        except OSError as e:
            QMessageBox.critical(self, "エラー", f"画像ファイルの移動中にエラーが発生しました: {str(e)}")

    def open_image_folder(self) -> None:
        try:
            image_path = self.config_manager.get_path('ICLimage_path')
            self.image_service.open_folder(image_path)
        except FileNotFoundError as e:
            QMessageBox.warning(self, "警告", str(e))
        except OSError as e:
            QMessageBox.critical(self, "エラー", f"フォルダ操作中にエラーが発生しました: {str(e)}")

    def extract_data(self) -> None:
        try:
            self._run_extraction_with_progress()
        except Exception as e:
            QMessageBox.critical(self, "エラー", f"検査データ抽出中にエラーが発生しました: {str(e)}")
            return

        output_path = self.config_manager.get_path('output_path')
        QMessageBox.information(
            self,
            "処理完了",
            f"検査データの抽出が完了しました。\n保存先: {output_path}"
        )

    def _run_extraction_with_progress(self) -> None:
        progress = QProgressDialog("検査データを抽出中...", None, 0, 100, self)
        progress.setWindowModality(Qt.WindowModality.WindowModal)
        progress.setWindowTitle("処理中")
        progress.setMinimumDuration(0)

        def on_progress(pct: int, filename: str) -> None:
            progress.setLabelText(f"処理中: {filename}")
            progress.setValue(pct)

        try:
            extraction_service.ExtractionService(self.config_manager).run(on_progress)
        finally:
            progress.close()
            progress.deleteLater()

    def generate_order_form(self) -> None:
        try:
            csv_data_importer.import_data(self.config_manager)
            QMessageBox.information(self, "完了", "計算用ファイルを作成しました")
        except Exception as e:
            logging.exception("計算用ファイル作成中にエラーが発生しました")
            QMessageBox.critical(self, "エラー", f"計算用ファイル作成中にエラーが発生しました: {str(e)}")

    def view_images(self, folder_type: str) -> None:
        try:
            image_path = self.config_manager.get_path(f'{folder_type}_path')
            if not image_path.exists():
                QMessageBox.warning(self, "エラー", f"画像フォルダが存在しません: {image_path}")
                return

            self.viewer = image_viewer.ImageViewer(self.config_manager)
            self.viewer.show()
            self.viewer.load_images(image_path)

        except OSError as e:
            QMessageBox.critical(self, "エラー", f"画像表示中にエラーが発生しました: {str(e)}")

    def _show_failed_files(self, failed_files: list[str]) -> None:
        if failed_files:
            QMessageBox.warning(self, "警告", "次のファイルを処理できませんでした:\n" + "\n".join(failed_files))

    def _back_up_and_delete_images(self) -> int:
        """次の患者に前のデータが転記されないよう、抽出済みのCSVも画像とあわせて削除する"""
        # CSVが使用中で削除できないときに画像だけ消えないよう、先にCSVを削除する
        extraction_service.ExtractionService(self.config_manager).delete_csv_files()
        total_copied, failed_files = self.backup_manager.perform_backup(delete_source=True)
        self._show_failed_files(failed_files)
        return total_copied

    def delete_images(self) -> None:
        try:
            reply = QMessageBox.question(
                self,
                "確認",
                "画像ファイルを削除してもよろしいですか？\n(画像ファイルは自動的にバックアップされます。抽出済みのCSVも削除されます)",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )

            if reply != QMessageBox.StandardButton.Yes:
                return

            total_copied = self._back_up_and_delete_images()
            if total_copied > 0:
                QMessageBox.information(
                    self,
                    "完了",
                    f"画像ファイルを削除しバックアップを作成しました\nバックアップ保存先: {self.backup_manager.backup_path}"
                )

        except OSError as e:
            QMessageBox.critical(self, "エラー", f"画像ファイル削除中にエラーが発生しました: {str(e)}")

    def restore_backup(self) -> None:
        try:
            reply = QMessageBox.question(
                self,
                "確認",
                "バックアップから画像ファイルを復元しますか？\n(現在のフォルダ内の画像ファイルは上書きされます)",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )

            if reply != QMessageBox.StandardButton.Yes:
                return

            restored_count, failed_files = self.backup_manager.restore_from_backup()
            self._show_failed_files(failed_files)
            if restored_count > 0:
                QMessageBox.information(
                    self,
                    "完了",
                    f"バックアップから{restored_count}個の画像ファイルを復元しました"
                )
            elif not failed_files:
                QMessageBox.information(self, "情報", "復元可能な画像ファイルが見つかりませんでした")

        except OSError as e:
            QMessageBox.critical(self, "エラー", f"バックアップの復元中にエラーが発生しました: {str(e)}")

    def close_application(self) -> bool:
        try:
            reply = QMessageBox.question(
                self,
                "確認",
                "アプリケーションを終了します\n検査画像をバックアップしますか？",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No
            )

            if reply == QMessageBox.StandardButton.Yes:
                total_copied = self._back_up_and_delete_images()
                if total_copied > 0:
                    QMessageBox.information(self, "完了", "バックアップが完了しました")

            self.close()
            return True

        except OSError as e:
            QMessageBox.critical(self, "エラー", f"終了処理中にエラーが発生しました: {str(e)}")
            return False

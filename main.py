import sys
import os
from PyQt6.QtWidgets import (
    QApplication, 
    QMainWindow, 
    QWidget, 
    QVBoxLayout, 
    QPushButton,
    QMessageBox,
    QProgressDialog
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from pathlib import Path
from config_manager import ConfigManager
import ICLSIZE_data_extractor as iclsize
import Real_data_extractor as real

VERSION = "1.0.2"
LAST_UPDATED = "2024/11/07"

class DataExtractionWorker(QThread):
    progress = pyqtSignal(str)
    finished = pyqtSignal(bool, str)

    def run(self):
        try:
            config = ConfigManager()
            
            # ICLSIZE データの抽出
            self.progress.emit("ICLSIZEデータの抽出を開始します...")
            
            # 右眼ICLSIZE
            self.progress.emit("右眼ICLSIZEデータを処理中...")
            right_iclsize = iclsize.process_directory(
                config.config.get('Paths', 'Right_ICLSIZE_path'),
                '右',
                config
            )
            
            # 左眼ICLSIZE
            self.progress.emit("左眼ICLSIZEデータを処理中...")
            left_iclsize = iclsize.process_directory(
                config.config.get('Paths', 'Left_ICLSIZE_path'),
                '左',
                config
            )
            
            # ICLSIZEデータの保存
            if right_iclsize or left_iclsize:
                df_iclsize = iclsize.create_separated_dataframe(right_iclsize, left_iclsize)
                output_path_iclsize = str(Path(config.config.get('Paths', 'output_path')) / 'ICLSIZE_data.csv')
                df_iclsize.to_csv(output_path_iclsize, index=False, encoding='utf-8-sig')
            
            # Real データの抽出
            self.progress.emit("Realデータの抽出を開始します...")
            
            # 右眼Real
            self.progress.emit("右眼Realデータを処理中...")
            right_real = real.process_directory(
                config.config.get('Paths', 'Right_Real_path'),
                '右',
                config
            )
            
            # 左眼Real
            self.progress.emit("左眼Realデータを処理中...")
            left_real = real.process_directory(
                config.config.get('Paths', 'Left_Real_path'),
                '左',
                config
            )
            
            # Realデータの保存
            if right_real or left_real:
                df_real = real.create_separated_dataframe(right_real, left_real)
                output_path_real = str(Path(config.config.get('Paths', 'output_path')) / 'Real_data.csv')
                df_real.to_csv(output_path_real, index=False, encoding='utf-8-sig')
            
            total_files = len(right_iclsize) + len(left_iclsize) + len(right_real) + len(left_real)
            success_message = f"処理が完了しました。合計{total_files}件のファイルを処理しました。"
            self.finished.emit(True, success_message)
            
        except Exception as e:
            error_message = f"エラーが発生しました: {str(e)}"
            self.finished.emit(False, error_message)

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("ICLData v1.0.0")
        self.setFixedSize(300, 150)
        
        # メインウィジェットとレイアウトの設定
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        layout = QVBoxLayout()
        main_widget.setLayout(layout)
        
        # ボタンの作成
        self.extract_button = QPushButton("術前データ抽出")
        self.clear_button = QPushButton("抽出画像クリア")
        self.close_button = QPushButton("閉じる")
        
        # ボタンのスタイル設定
        for button in [self.extract_button, self.clear_button, self.close_button]:
            button.setFixedHeight(30)
            layout.addWidget(button)
        
        # シグナルとスロットの接続
        self.extract_button.clicked.connect(self.start_extraction)
        self.clear_button.clicked.connect(self.clear_processed_images)
        self.close_button.clicked.connect(self.close)
        
        # 進捗ダイアログの初期化
        self.progress_dialog = None
        self.worker = None

    def start_extraction(self):
        self.extract_button.setEnabled(False)
        self.progress_dialog = QProgressDialog("データを抽出中...", "キャンセル", 0, 0, self)
        self.progress_dialog.setWindowModality(Qt.WindowModality.WindowModal)
        self.progress_dialog.setAutoClose(False)
        self.progress_dialog.setAutoReset(False)
        self.progress_dialog.setMinimumDuration(0)
        self.progress_dialog.show()
        
        self.worker = DataExtractionWorker()
        self.worker.progress.connect(self.update_progress)
        self.worker.finished.connect(self.extraction_finished)
        self.worker.start()

    def update_progress(self, message):
        if self.progress_dialog:
            self.progress_dialog.setLabelText(message)

    def extraction_finished(self, success, message):
        self.extract_button.setEnabled(True)
        if self.progress_dialog:
            self.progress_dialog.close()
        
        if success:
            QMessageBox.information(self, "完了", message)
            # 生成されたCSVファイルを開く
            config = ConfigManager()
            output_path = config.config.get('Paths', 'output_path')
            for file_name in ['ICLSIZE_data.csv', 'Real_data.csv']:
                file_path = str(Path(output_path) / file_name)
                if os.path.exists(file_path):
                    os.startfile(file_path)
        else:
            QMessageBox.critical(self, "エラー", message)

    def clear_processed_images(self):
        try:
            processed_dir = Path('processed')
            if processed_dir.exists():
                for file in processed_dir.glob('*.*'):
                    file.unlink()
                processed_dir.rmdir()
                QMessageBox.information(self, "完了", "抽出画像を削除しました。")
            else:
                QMessageBox.information(self, "情報", "削除する抽出画像がありません。")
        except Exception as e:
            QMessageBox.critical(self, "エラー", f"画像の削除中にエラーが発生しました: {str(e)}")

def main():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())

if __name__ == '__main__':
    main()

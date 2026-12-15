from collections.abc import Callable
from pathlib import Path
from types import ModuleType

from service import iclsize_data_extractor, real_data_extractor
from utils.config_manager import ConfigManager
from utils.constants import FOLDER_CONFIG_KEYS
from utils.image_files import list_jpeg_files


class ExtractionService:
    def __init__(self, config: ConfigManager) -> None:
        self.config = config
        self.real_output = config.get_path('output_path') / 'Real_data.csv'
        self.iclsize_output = config.get_path('output_path') / 'ICLSIZE_data.csv'

    def delete_csv_files(self) -> None:
        self.real_output.unlink(missing_ok=True)
        self.iclsize_output.unlink(missing_ok=True)

    def run(self, progress_callback: Callable[[int, str], None]) -> None:
        self.real_output.parent.mkdir(parents=True, exist_ok=True)
        # 途中で失敗しても前の患者のデータが残らないよう、処理を始める前に削除する
        self.delete_csv_files()

        self._prepare_debug_dir()

        image_folders = [self.config.get_path(key) for key in FOLDER_CONFIG_KEYS.values()]
        total = sum(len(list_jpeg_files(folder)) for folder in image_folders if folder.exists())
        processed = 0

        def per_image(filename: str) -> None:
            nonlocal processed
            processed += 1
            pct = int(processed * 100 / total) if total > 0 else 0
            progress_callback(pct, filename)

        self._export_csv(real_data_extractor, 'Real', self.real_output, per_image)
        self._export_csv(iclsize_data_extractor, 'ICLSIZE', self.iclsize_output, per_image)

    def _export_csv(self, extractor: ModuleType, image_type: str, output_file: Path,
                    progress_callback: Callable[[str], None]) -> None:
        right, left = (
            extractor.process_directory(
                self.config.get_path(f'{side}_{image_type}_path'), side[0], self.config, progress_callback)
            for side in ('Right', 'Left')
        )
        if right or left:
            df = extractor.create_separated_dataframe(right, left)
            df.to_csv(output_file, index=False, encoding='utf-8-sig')

    def _prepare_debug_dir(self) -> None:
        """デバッグ用の前処理画像保存ディレクトリを空にする"""
        # フォルダごと削除すると、エクスプローラーで開いているときなどに WinError 5 になるため中身だけ消す
        debug_dir = self.config.get_path('processed_path')
        debug_dir.mkdir(exist_ok=True)
        for file_path in list_jpeg_files(debug_dir):
            file_path.unlink()

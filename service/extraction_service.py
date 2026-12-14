import shutil
from collections.abc import Callable
from pathlib import Path
from types import ModuleType

from service import ICLSIZE_data_extractor, Real_data_extractor
from utils.config_manager import ConfigManager
from utils.constants import FOLDER_CONFIG_KEYS, JPEG_EXTENSIONS


def _count_jpeg_files(directory: str) -> int:
    path = Path(directory)
    if not path.exists():
        return 0
    return sum(1 for f in path.iterdir() if f.suffix.lower() in JPEG_EXTENSIONS)


class ExtractionService:
    def __init__(self, config: ConfigManager):
        self.config = config

    def run(self, progress_callback: Callable[[int, str], None]) -> None:
        output_path = self.config.get_path('output_path')
        output_path.mkdir(parents=True, exist_ok=True)
        real_output = output_path / 'Real_data.csv'
        iclsize_output = output_path / 'ICLSIZE_data.csv'
        # 途中で失敗しても前の患者のデータが残らないよう、処理を始める前に両方とも削除する
        real_output.unlink(missing_ok=True)
        iclsize_output.unlink(missing_ok=True)

        self._prepare_debug_dir()

        total = sum(_count_jpeg_files(self.config.config.get('Paths', key)) for key in FOLDER_CONFIG_KEYS.values())
        processed = 0

        def per_image(filename: str) -> None:
            nonlocal processed
            processed += 1
            pct = int(processed * 100 / total) if total > 0 else 0
            progress_callback(pct, filename)

        self._export_csv(Real_data_extractor, 'Real', real_output, per_image)
        self._export_csv(ICLSIZE_data_extractor, 'ICLSIZE', iclsize_output, per_image)

    def _export_csv(self, extractor: ModuleType, image_type: str, output_file: Path,
                    progress_callback: Callable[[str], None]) -> None:
        right, left = (
            extractor.process_directory(
                self.config.config.get('Paths', f'{side}_{image_type}_path'), side[0], self.config, progress_callback)
            for side in ('Right', 'Left')
        )
        if right or left:
            df = extractor.create_separated_dataframe(right, left)
            df.to_csv(output_file, index=False, encoding='utf-8-sig')

    def _prepare_debug_dir(self) -> None:
        """デバッグ用の前処理画像保存ディレクトリを毎回リセットして再作成する"""
        debug_dir = Path(self.config.config.get('Paths', 'processed_path'))
        if debug_dir.exists():
            shutil.rmtree(debug_dir)
        debug_dir.mkdir(exist_ok=True)

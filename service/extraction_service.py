import shutil

from pathlib import Path
from typing import Callable

from service import ICLSIZE_data_extractor, Real_data_extractor
from utils.config_manager import ConfigManager
from utils.constants import JPEG_EXTENSIONS


def _count_jpeg_files(directory: str) -> int:
    path = Path(directory)
    if not path.exists():
        return 0
    return sum(1 for f in path.iterdir() if f.suffix.lower() in JPEG_EXTENSIONS)


class ExtractionService:
    def __init__(self, config: ConfigManager):
        self.config = config

    def run(self,
            progress_callback: Callable[[int, str],
            None]
            ) -> None:
        right_real = self.config.config.get('Paths', 'Right_Real_path')
        left_real = self.config.config.get('Paths', 'Left_Real_path')
        right_iclsize = self.config.config.get('Paths', 'Right_ICLSIZE_path')
        left_iclsize = self.config.config.get('Paths', 'Left_ICLSIZE_path')
        output_path = Path(self.config.config.get('Paths', 'output_path'))

        real_output = output_path / 'Real_data.csv'
        iclsize_output = output_path / 'ICLSIZE_data.csv'
        # 途中で失敗しても前の患者のデータが残らないよう、処理を始める前に両方とも削除する
        real_output.unlink(missing_ok=True)
        iclsize_output.unlink(missing_ok=True)

        self._prepare_debug_dir()

        total = sum(_count_jpeg_files(d) for d in [right_real, left_real, right_iclsize, left_iclsize])
        processed = 0

        def per_image(filename: str) -> None:
            nonlocal processed
            processed += 1
            pct = int(processed * 100 / total) if total > 0 else 0
            progress_callback(pct, filename)

        # Real データ処理
        right_real_data = Real_data_extractor.process_directory(right_real, 'R', self.config, per_image)
        left_real_data = Real_data_extractor.process_directory(left_real, 'L', self.config, per_image)

        if right_real_data or left_real_data:
            df_real = Real_data_extractor.create_separated_dataframe(right_real_data, left_real_data)
            output_path.mkdir(parents=True, exist_ok=True)
            df_real.to_csv(str(real_output), index=False, encoding='utf-8-sig')

        # ICLSIZE データ処理
        right_iclsize_data = ICLSIZE_data_extractor.process_directory(right_iclsize, 'R', self.config, per_image)
        left_iclsize_data = ICLSIZE_data_extractor.process_directory(left_iclsize, 'L', self.config, per_image)

        if right_iclsize_data or left_iclsize_data:
            df_iclsize = ICLSIZE_data_extractor.create_separated_dataframe(right_iclsize_data, left_iclsize_data)
            if not df_iclsize.empty:
                output_path.mkdir(parents=True, exist_ok=True)
                df_iclsize.to_csv(str(iclsize_output), index=False, encoding='utf-8-sig')

    def _prepare_debug_dir(self) -> None:
        """デバッグ用の前処理画像保存ディレクトリを毎回リセットして再作成する"""
        debug_dir = Path(self.config.config.get('Paths', 'processed_path'))
        if debug_dir.exists():
            shutil.rmtree(debug_dir)
        debug_dir.mkdir(exist_ok=True)

import logging
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np
import pandas as pd
import pytesseract

from utils.config_manager import ConfigManager
from utils.constants import JPEG_EXTENSIONS

# Realの測定値は文字列、ICLSIZEの測定値は数値で格納する
Measurements = dict[str, str | float | None]

# 列の順序がExcelへの転記位置を決める
COMMON_COLUMNS = ['ファイル名', '検査眼', '検査日']


def setup_tesseract(config: ConfigManager) -> None:
    pytesseract.pytesseract.tesseract_cmd = config.get_tesseract_path()


def build_measurement_dataframe(
    measurements: list[Measurements],
    measure_keys: list[str],
    units: dict[str, str],
) -> pd.DataFrame:
    """測定値リストを単位付き列名のDataFrameに変換する"""
    df = pd.DataFrame(measurements, columns=COMMON_COLUMNS + measure_keys)
    df.columns = COMMON_COLUMNS + [f"{key} ({units[key]})" for key in measure_keys]
    return df


def load_image(image_path: Path) -> np.ndarray:
    if not image_path.exists():
        raise FileNotFoundError(f"画像ファイルが見つかりません: {image_path}")
    image = cv2.imread(str(image_path))
    if image is None:
        raise ValueError(f"画像の読み込みに失敗しました: {image_path}")
    return image


def get_examination_date(image_path: Path) -> str:
    """画像ファイルの更新日時を検査日として返す"""
    return datetime.fromtimestamp(image_path.stat().st_mtime).strftime('%Y/%m/%d')


def crop_roi(image: np.ndarray, x1: float, y1: float, x2: float, y2: float) -> np.ndarray:
    """0〜1の比率で指定した領域を切り出す"""
    height, width = image.shape[:2]
    return image[int(height * y1):int(height * y2), int(width * x1):int(width * x2)]


def preprocess_image(roi: np.ndarray) -> np.ndarray:
    """ROI画像を拡大し二値化する"""
    scale_factor = 2
    height, width = roi.shape[:2]
    # 三次補間で拡大してピクセルの滲みを抑える
    enlarged = cv2.resize(roi, (width * scale_factor, height * scale_factor),
                          interpolation=cv2.INTER_CUBIC)
    gray = cv2.cvtColor(enlarged, cv2.COLOR_BGR2GRAY)
    # 大津法で最適な閾値を自動決定して二値化する
    _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return binary


def process_directory(
    directory_path: str,
    eye_side: str,
    config: ConfigManager,
    extract_fn: Callable[[str, str, ConfigManager], Measurements],
    measure_keys: list[str],
    progress_callback: Callable[[str], None] | None = None,
) -> list[Measurements]:
    measurements_list: list[Measurements] = []
    directory = Path(directory_path)

    if not directory.exists():
        logging.error(f"ディレクトリが存在しません: {directory_path}")
        return measurements_list

    for file_path in directory.glob('*.*'):
        if file_path.suffix.lower() in JPEG_EXTENSIONS:
            try:
                measurements = extract_fn(str(file_path), eye_side, config)
                # 全測定値が空の場合のみ警告
                if not any(measurements.get(k) for k in measure_keys):
                    logging.warning(f"測定値が取得できませんでした: {file_path.name}")
                measurements_list.append(measurements)
                if progress_callback:
                    progress_callback(file_path.name)
            except Exception as e:
                logging.error(f'エラー ({eye_side} - {file_path.name}): {str(e)}', exc_info=True)

    return measurements_list

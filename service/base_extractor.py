import cv2
import logging
import numpy as np
import pandas as pd
import pytesseract

from pathlib import Path
from typing import Callable, Dict, List, Mapping, Optional

from utils.config_manager import ConfigManager

JPEG_EXTENSIONS = {'.jpg', '.jpeg'}


def setup_tesseract(config: ConfigManager) -> None:
    pytesseract.pytesseract.tesseract_cmd = config.get_tesseract_path()


def build_measurement_dataframe(
    measurements: List[Dict],
    common_columns: List[str],
    measure_keys: List[str],
    units: Dict[str, str],
) -> pd.DataFrame:
    """測定値リストを単位付き列名のDataFrameに変換する"""
    # 列名を「CCT (μm)」のような単位付き表記にマッピング
    column_rename = {col: f"{col} ({units[col]})" for col in measure_keys}
    renamed_cols = common_columns + [f"{col} ({units[col]})" for col in measure_keys]
    if not measurements:
        return pd.DataFrame(columns=renamed_cols)
    df = pd.DataFrame(measurements)[common_columns + measure_keys]
    return df.rename(columns=column_rename)  # type: ignore[call-overload]


def preprocess_image(roi: np.ndarray) -> np.ndarray:
    """OCR精度向上のためROI画像を2倍拡大・二値化する"""
    scale_factor = 2
    height, width = roi.shape[:2]
    # 三次補間で拡大しピクセルの滲みを抑える
    enlarged = cv2.resize(roi, (width * scale_factor, height * scale_factor),
                          interpolation=cv2.INTER_CUBIC)
    gray = cv2.cvtColor(enlarged, cv2.COLOR_BGR2GRAY)
    # 大津法で最適な閾値を自動決定して二値化
    _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return binary


def print_measurements(measurements: Mapping[str, str | None], units: dict) -> None:
    print("\n=== 測定結果 ===")
    print("=" * 30)
    print(f"ファイル名: {measurements['ファイル名']}")
    print(f"検査眼: {measurements['検査眼']}")
    # キー名の最大長を求めて左揃えで桁を揃える
    max_key_length = max(len(key) for key in measurements.keys() if key not in ['ファイル名', '検査眼'])

    for key, value in measurements.items():
        if key in ['ファイル名', '検査眼']:
            continue
        formatted_key = f"{key:<{max_key_length}}"
        if value is not None:
            print(f"{formatted_key} : {value:>8} {units.get(key, '')}")
        else:
            print(f"{formatted_key} : データなし")
    print("=" * 30)


def process_directory(
    directory_path: str,
    eye_side: str,
    config: ConfigManager,
    extract_fn: Callable[[str, str, ConfigManager], Dict[str, Optional[str]]],
    units: dict,
    measure_keys: Optional[List[str]] = None,
    progress_callback: Optional[Callable[[str], None]] = None,
) -> List[Dict[str, Optional[str]]]:
    measurements_list = []
    directory = Path(directory_path)

    if not directory.exists():
        logging.error(f"ディレクトリが存在しません: {directory_path}")
        return measurements_list

    for file_path in directory.glob('*.*'):
        if file_path.suffix.lower() in JPEG_EXTENSIONS:
            try:
                print(f"\n処理中 ({eye_side}): {file_path.name}")
                measurements = extract_fn(str(file_path), eye_side, config)
                # 全測定キーがNoneの場合のみ警告（measure_keysが指定されている場合）
                if measure_keys and not any(measurements.get(k) for k in measure_keys):
                    logging.warning(f"測定値が取得できませんでした: {file_path.name}")
                measurements_list.append(measurements)
                print_measurements(measurements, units)
                if progress_callback:
                    progress_callback(file_path.name)
            except Exception as e:
                logging.error(f'エラー ({eye_side} - {file_path.name}): {str(e)}', exc_info=True)

    return measurements_list

import cv2
import logging
import pandas as pd
import pytesseract

from pathlib import Path
from typing import Callable, Dict, List, Optional, cast

from service.base_extractor import (
    build_measurement_dataframe,
    preprocess_image,
    process_directory as _process_directory,
)
from utils.config_manager import ConfigManager

logging.basicConfig(level=logging.INFO)

UNITS = {
    'CCT': 'μm',
    'WTW': 'mm',
    'ACW': 'mm',
    'CLR': 'μm',
    'ATA': 'mm',
    'ACD': 'mm',
}
MEASURE_KEYS = ['CCT', 'WTW', 'ACW', 'CLR', 'ATA', 'ACD']


def normalize_ocr_text(text: str) -> str:
    """OCR結果のハイフン正規化と不要文字除去"""
    normalized = text.strip()
    for hyphen in ['−', '‐', '‑', '‒', '–', '—', '―', 'ー', 'ｰ']:
        normalized = normalized.replace(hyphen, '-')
    return ''.join(filter(lambda x: x.isdigit() or x in ['.', '-'], normalized))


def parse_measurement_value(clean_text: str) -> Optional[float]:
    """正規化済みテキストを数値に変換"""
    if not clean_text:
        return None
    try:
        # 先頭が'-'の場合、float変換後に符号を付ける（OCRが'-'を誤読するケース対応）
        return -float(clean_text[1:]) if clean_text.startswith('-') else float(clean_text)
    except ValueError:
        return None


def extract_measurements(image_path: str, eye_side: str, config: ConfigManager) -> Dict[str, Optional[str]]:
    measurements: Dict[str, Optional[str]] = {
        'ファイル名': Path(image_path).name,
        '検査眼': eye_side,
        '検査日': None,
        'CCT': None,
        'WTW': None,
        'ACW': None,
        'CLR': None,
        'ATA': None,
        'ACD': None
    }

    try:
        image_path_obj = Path(image_path)
        if not image_path_obj.exists():
            raise FileNotFoundError(f"画像ファイルが見つかりません: {image_path}")

        modified_time = image_path_obj.stat().st_mtime
        measurements['検査日'] = pd.Timestamp.fromtimestamp(modified_time).strftime('%Y/%m/%d')

        image = cv2.imread(str(image_path_obj))
        if image is None:
            raise ValueError(f"画像の読み込みに失敗しました: {image_path}")

        height, width = image.shape[:2]
        debug_dir = Path(config.config.get('Paths', 'processed_path'))
        debug_dir.mkdir(exist_ok=True)
        # oem 3: LSTMエンジン、psm 7: 1行テキストとして認識、whitelist で数字と記号のみ許可
        custom_config = r'--oem 3 --psm 7 -c tessedit_char_whitelist=0123456789-−‐‑‒–—―ーｰ.'

        for label in MEASURE_KEYS:
            section = f'ICLSIZE_{label}'
            if not config.config.has_section(section):
                logging.error(f"設定セクションが見つかりません: {section}")
                continue

            # config.ini に保存されている正規化座標(0.0〜1.0)をピクセル座標に変換
            x1 = int(width  * float(config.config.get(section, 'x1')))
            y1 = int(height * float(config.config.get(section, 'y1')))
            x2 = int(width  * float(config.config.get(section, 'x2')))
            y2 = int(height * float(config.config.get(section, 'y2')))
            roi = image[y1:y2, x1:x2]

            if roi.size == 0:
                logging.warning(f"ROIが空です: {label} in {image_path_obj.name}")
                continue

            processed_roi = preprocess_image(roi)
            debug_output = debug_dir / f'processed_{image_path_obj.stem}_{label}.jpg'
            cv2.imwrite(str(debug_output), processed_roi)

            text = pytesseract.image_to_string(processed_roi, config=custom_config)
            clean = normalize_ocr_text(text)
            value = parse_measurement_value(clean)
            if value is not None:
                measurements[label] = value  # type: ignore[assignment]
            elif clean:
                logging.warning(f"数値変換失敗: {label} = '{clean}'")

    except Exception as e:
        logging.error(f"測定値抽出中にエラーが発生: {str(e)}")
        measurements['エラー'] = str(e)

    return measurements


def process_directory(
    directory_path: str,
    eye_side: str,
    config: ConfigManager,
    progress_callback: Optional[Callable[[str], None]] = None,
) -> List[Dict[str, Optional[str]]]:
    return _process_directory(
        directory_path, eye_side, config, extract_measurements, UNITS, MEASURE_KEYS, progress_callback
    )


def create_separated_dataframe(
    right_measurements: List[Dict], left_measurements: List[Dict]
) -> pd.DataFrame:
    """右眼・左眼の測定値リストを結合して単位付き列名のDataFrameを返す"""
    common_columns = ['ファイル名', '検査眼', '検査日']
    try:
        right_df = build_measurement_dataframe(right_measurements, common_columns, MEASURE_KEYS, UNITS)
        left_df = build_measurement_dataframe(left_measurements, common_columns, MEASURE_KEYS, UNITS)
        return cast(pd.DataFrame, pd.concat([right_df, left_df], ignore_index=True))
    except Exception as e:
        logging.error(f"データフレーム作成中にエラーが発生: {str(e)}")
        return pd.DataFrame(columns=common_columns + MEASURE_KEYS)

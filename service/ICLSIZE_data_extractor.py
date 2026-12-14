import logging
from collections.abc import Callable
from pathlib import Path

import cv2
import pandas as pd
import pytesseract

import service.base_extractor as base_extractor
from service.base_extractor import (
    Measurements,
    build_measurement_dataframe,
    crop_roi,
    get_examination_date,
    load_image,
    preprocess_image,
)
from utils.config_manager import ConfigManager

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
    """OCR結果のハイフンの正規化"""
    normalized = text.strip()
    for hyphen in ['−', '‐', '‑', '‒', '–', '—', '―', 'ー', 'ｰ']:
        normalized = normalized.replace(hyphen, '-')
    return ''.join(filter(lambda x: x.isdigit() or x in ['.', '-'], normalized))


def parse_measurement_value(clean_text: str) -> float | None:
    """正規化済みテキストを数値に変換"""
    if not clean_text:
        return None
    try:
        # 先頭が'-'の場合はfloat変換後に符号を付ける（OCRが'-'を誤読するケース対応）
        return -float(clean_text[1:]) if clean_text.startswith('-') else float(clean_text)
    except ValueError:
        return None


def extract_measurements(
        image_path: str,
        eye_side: str,
        config: ConfigManager
) -> Measurements:
    image_path_obj = Path(image_path)
    measurements: Measurements = {
        'ファイル名': image_path_obj.name,
        '検査眼': eye_side,
        '検査日': None,
    }
    measurements.update(dict.fromkeys(MEASURE_KEYS))

    try:
        measurements['検査日'] = get_examination_date(image_path_obj)
        image = load_image(image_path_obj)

        debug_dir = Path(config.config.get('Paths', 'processed_path'))
        debug_dir.mkdir(exist_ok=True)
        # psm 7: 1行テキストとして認識
        custom_config = r'--oem 3 --psm 7 -c tessedit_char_whitelist=0123456789-−‐‑‒–—―ーｰ.'

        for label in MEASURE_KEYS:
            section = f'ICLSIZE_{label}'
            if not config.config.has_section(section):
                logging.error(f"設定セクションが見つかりません: {section}")
                continue

            x1, y1, x2, y2 = (float(config.config.get(section, key)) for key in ('x1', 'y1', 'x2', 'y2'))
            roi = crop_roi(image, x1, y1, x2, y2)
            if roi.size == 0:
                logging.warning(f"ROIが空です: {label} in {image_path_obj.name}")
                continue

            processed_roi = preprocess_image(roi)
            cv2.imwrite(str(debug_dir / f'processed_{image_path_obj.stem}_{label}.jpg'), processed_roi)

            text = pytesseract.image_to_string(processed_roi, config=custom_config)
            clean = normalize_ocr_text(text)
            measurements[label] = parse_measurement_value(clean)
            if measurements[label] is None and clean:
                logging.warning(f"数値変換失敗: {label} = '{clean}'")

    except Exception as e:
        logging.error(f"測定値抽出中にエラーが発生: {str(e)}")
        measurements['エラー'] = str(e)

    return measurements


def process_directory(
    directory_path: str,
    eye_side: str,
    config: ConfigManager,
    progress_callback: Callable[[str], None] | None = None,
) -> list[Measurements]:
    return base_extractor.process_directory(
        directory_path, eye_side, config, extract_measurements, MEASURE_KEYS, progress_callback
    )


def create_separated_dataframe(
    right_measurements: list[Measurements], left_measurements: list[Measurements]
) -> pd.DataFrame:
    """右眼・左眼の測定値リストを結合して単位付き列名のDataFrameを返す"""
    return build_measurement_dataframe(right_measurements + left_measurements, MEASURE_KEYS, UNITS)

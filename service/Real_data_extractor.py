import logging
from collections.abc import Callable
from pathlib import Path

import cv2
import numpy as np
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
    'Ks': 'D',
    'Kf': 'D',
    'CYL': 'D',
    'Axis': '°',
    'AvgK': 'D',
    'AA': '％',
    'ACCP': 'D',
}
MEASURE_KEYS = ['Ks', 'Kf', 'CYL', 'Axis', 'AvgK', 'AA', 'ACCP']


def extract_measurement_region(image: np.ndarray, config: ConfigManager) -> tuple[np.ndarray, np.ndarray]:
    """正規化座標を使って測定値領域とAxis領域の2つのROI(関心領域)を切り出す"""
    def crop(*keys: str) -> np.ndarray:
        x1, y1, x2, y2 = (float(config.config.get('Real_Measurements', key)) for key in keys)
        return crop_roi(image, x1, y1, x2, y2)

    return crop('x1', 'y1', 'x2', 'y2'), crop('x3', 'y3', 'x4', 'y4')


def parse_numbers(ocr_text: str) -> list[str]:
    """OCR結果を行ごとに解析し有効な数値のみを順番に収集する"""
    numbers = []
    for line in ocr_text.split('\n'):
        clean_line = ''.join(char for char in line if char.isdigit() or char == '.')
        try:
            numbers.append(str(float(clean_line)))
        except ValueError:
            continue
    return numbers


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

        roi_measurements, roi_axis = extract_measurement_region(image, config)
        processed_measurements = preprocess_image(roi_measurements)
        processed_axis = preprocess_image(roi_axis)

        debug_output_dir = Path(config.config.get('Paths', 'processed_path'))
        debug_output_dir.mkdir(exist_ok=True)

        cv2.imwrite(str(debug_output_dir / f'processed_{image_path_obj.stem}.jpg'), processed_measurements)
        cv2.imwrite(str(debug_output_dir / f'processed_axis_{image_path_obj.stem}.jpg'), processed_axis)

        # psm 6: 均一なブロックテキストとして認識 psm 7: 1行のみ認識
        custom_config_measurements = r'--oem 3 --psm 6 -c tessedit_char_whitelist=0123456789.'
        custom_config_axis = r'--oem 3 --psm 7 -c tessedit_char_whitelist=0123456789'

        text_measurements = pytesseract.image_to_string(processed_measurements, config=custom_config_measurements)
        text_axis = pytesseract.image_to_string(processed_axis, config=custom_config_axis)

        # Axisは別ROIで取得するためリストから除外しOCR結果を順番にマッピング
        numbers = parse_numbers(text_measurements)
        measure_items = ['Ks', 'Kf', 'CYL', 'AvgK', 'AA', 'ACCP']
        if len(numbers) != len(measure_items):
            logging.warning(f"測定値の行数が想定と異なります: {image_path_obj.name} ({len(numbers)}行)")
        measurements.update(zip(measure_items, numbers))

        cyl = measurements['CYL']
        if cyl is not None and cyl != '0.0':
            # CYLは画像上では正値だが検査値としてはマイナス符号を付与して格納する
            measurements['CYL'] = str(-float(cyl))
            # Axisは1行のみで数字以外を除去して取得する
            measurements['Axis'] = ''.join(filter(str.isdigit, text_axis)) or None

    except Exception as e:
        logging.error(f"測定値抽出中にエラーが発生: {str(e)}")
        measurements['エラー'] = str(e)

    return measurements


def select_representative_row(df: pd.DataFrame) -> pd.Series | None:
    """AvgKの中央値に最も近い検査値を採用値として選択する"""
    avgk = pd.Series(pd.to_numeric(df['AvgK (D)'], errors='coerce'))
    cyl = pd.Series(pd.to_numeric(df['CYL (D)'], errors='coerce'))
    if avgk.isna().all():
        return None

    avgk_diff = (avgk - avgk.median()).abs()
    # AvgKが中央値と一致する行の中では、CYLが中央値に最も近い行を優先する
    cyl_diff = (cyl - cyl.median()).abs().loc[avgk_diff == 0]
    if cyl_diff.notna().any():
        return df.loc[cyl_diff.idxmin()]
    return df.loc[avgk_diff.idxmin()]


def process_directory(
    directory_path: str,
    eye_side: str,
    config: ConfigManager,
    progress_callback: Callable[[str], None] | None = None,
) -> list[Measurements]:
    return base_extractor.process_directory(
        directory_path,
        eye_side,
        config,
        extract_measurements,
        MEASURE_KEYS,
        progress_callback
    )


def create_separated_dataframe(
    right_measurements: list[Measurements],
    left_measurements: list[Measurements]
) -> pd.DataFrame:
    """右眼・左眼の元データと採用値を結合したDataFrameを生成する"""
    right_df = build_measurement_dataframe(right_measurements, MEASURE_KEYS, UNITS)
    left_df = build_measurement_dataframe(left_measurements, MEASURE_KEYS, UNITS)

    # 元データにラベルを付与する
    if not right_df.empty:
        right_df.insert(0, '種別', '元データ')
    if not left_df.empty:
        left_df.insert(0, '種別', '元データ')

    right_selected = select_representative_row(right_df)
    left_selected = select_representative_row(left_df)

    # 元データ → 採用値の順に右眼・左眼を並べる
    final_dfs = []
    if not right_df.empty:
        final_dfs.append(right_df)
    if right_selected is not None:
        right_selected_df = pd.DataFrame([right_selected])
        right_selected_df['種別'] = '採用値'
        final_dfs.append(right_selected_df)
    if not left_df.empty:
        final_dfs.append(left_df)
    if left_selected is not None:
        left_selected_df = pd.DataFrame([left_selected])
        left_selected_df['種別'] = '採用値'
        final_dfs.append(left_selected_df)

    if not final_dfs:
        return pd.DataFrame()

    combined_df_result = pd.concat(final_dfs, ignore_index=True)
    combined_df: pd.DataFrame = combined_df_result if isinstance(combined_df_result, pd.DataFrame) else pd.DataFrame()

    # 種別列を末尾へ移動する
    cols = combined_df.columns.tolist()
    if '種別' in cols:
        cols.remove('種別')
        cols.append('種別')
        combined_df = combined_df[cols]  # type: ignore

    return combined_df

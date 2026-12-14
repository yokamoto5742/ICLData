import cv2
import logging
import numpy as np
import pandas as pd
import pytesseract

from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

import service.base_extractor as base_extractor
from service.base_extractor import (
    build_measurement_dataframe,
    preprocess_image,
)
from utils.config_manager import ConfigManager

logging.basicConfig(level=logging.INFO)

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


def extract_measurement_region(image: np.ndarray, config: ConfigManager) -> Tuple[np.ndarray, np.ndarray]:
    """正規化座標を使って測定値領域とAxis領域の2つのROI(関心領域)を切り出す"""
    height, width = image.shape[:2]

    roi_coords = {
        'measurements': {
            'x1': float(config.config.get('Real_Measurements', 'x1', fallback='0.140')),
            'y1': float(config.config.get('Real_Measurements', 'y1', fallback='0.565')),
            'x2': float(config.config.get('Real_Measurements', 'x2', fallback='0.183')),
            'y2': float(config.config.get('Real_Measurements', 'y2', fallback='0.700'))
        },
        'axis': {
            'x1': float(config.config.get('Real_Measurements', 'x3', fallback='0.225')),
            'y1': float(config.config.get('Real_Measurements', 'y3', fallback='0.610')),
            'x2': float(config.config.get('Real_Measurements', 'x4', fallback='0.2485')),
            'y2': float(config.config.get('Real_Measurements', 'y4', fallback='0.633'))
        }
    }

    # 正規化座標をピクセル座標に変換して切り出し
    roi_measurements = image[
        int(height * roi_coords['measurements']['y1']):int(height * roi_coords['measurements']['y2']),
        int(width * roi_coords['measurements']['x1']):int(width * roi_coords['measurements']['x2'])
    ]
    roi_axis = image[
        int(height * roi_coords['axis']['y1']):int(height * roi_coords['axis']['y2']),
        int(width * roi_coords['axis']['x1']):int(width * roi_coords['axis']['x2'])
    ]

    return roi_measurements, roi_axis


def extract_measurements(
        image_path: str,
        eye_side: str,
        config: ConfigManager
) -> Dict[str, Optional[str]]:
    measurements: Dict[str, Optional[str]] = {
        'ファイル名': Path(image_path).name,
        '検査日': None,
        '検査眼': eye_side,
        'Ks': None,
        'Kf': None,
        'CYL': None,
        'Axis': None,
        'AvgK': None,
        'AA': None,
        'ACCP': None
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

        # OCR結果を行ごとに解析し有効な数値のみを順番に収集する
        numbers = []
        for line in text_measurements.split('\n'):
            clean_line = ''.join(filter(lambda x: x.isdigit() or x == '.', line.strip()))
            if clean_line:
                try:
                    numbers.append(str(float(clean_line)))
                except ValueError:
                    continue

        # Axisは1行のみで数字以外を除去して取得する
        axis_value = ''.join(filter(str.isdigit, text_axis)) or None

        # Axisは別ROIで取得するためリストから除外しOCR結果を順番にマッピング
        measure_items = ['Ks', 'Kf', 'CYL', 'AvgK', 'AA', 'ACCP']
        for i, label in enumerate(measure_items):
            if i < len(numbers):
                # CYLは画像上では正値だが検査値としてはマイナス符号を付与して格納する
                if label == 'CYL' and numbers[i] != '0.0':
                    measurements[label] = str(-float(numbers[i]))
                else:
                    measurements[label] = numbers[i]

        if measurements['CYL'] is not None and measurements['CYL'] != '0.0':
            measurements['Axis'] = axis_value

    except Exception as e:
        logging.error(f"測定値抽出中にエラーが発生: {str(e)}")
        measurements['エラー'] = str(e)

    return measurements


def select_representative_row(df: pd.DataFrame) -> Optional[pd.Series]:
    """AvgKの中央値に最も近い検査値を採用値として選択する"""
    if df.empty:
        return None
    df = df.copy()
    df['AvgK (D)'] = pd.to_numeric(df['AvgK (D)'], errors='coerce')
    df['CYL (D)'] = pd.to_numeric(df['CYL (D)'], errors='coerce')
    median_avgk = df['AvgK (D)'].median()
    # 中央値と完全一致する行を優先候補とする
    median_rows = df[df['AvgK (D)'] == median_avgk].copy()

    if median_rows.empty:
        # 完全一致がない場合は中央値との差が最小の行を選ぶ
        df['AvgK_diff'] = abs(df['AvgK (D)'] - median_avgk)
        min_idx_result: Any = df['AvgK_diff'].idxmin()
        min_idx = int(min_idx_result) if isinstance(min_idx_result, (int, np.integer)) else min_idx_result
        return df.loc[min_idx].drop('AvgK_diff')
    elif len(median_rows) > 1:
        # AvgKが同値で複数候補がある場合はCYLの中央値との差を基準にする
        median_cyl = df['CYL (D)'].median()
        median_rows['CYL_diff'] = abs(median_rows['CYL (D)'] - median_cyl)
        cyl_diff_series: pd.Series = median_rows['CYL_diff']  # type: ignore
        min_idx_result_2: Any = cyl_diff_series.idxmin()
        min_idx_2 = int(min_idx_result_2) if isinstance(min_idx_result_2, (int, np.integer)) else min_idx_result_2
        return median_rows.loc[min_idx_2].drop('CYL_diff')
    else:
        return median_rows.iloc[0]


def process_directory(
    directory_path: str,
    eye_side: str,
    config: ConfigManager,
    progress_callback: Optional[Callable[[str], None]] = None,
) -> List[Dict[str, Optional[str]]]:
    return base_extractor.process_directory(
        directory_path,
        eye_side,
        config,
        extract_measurements,
        UNITS,
        None,
        progress_callback
    )


def create_separated_dataframe(
    right_measurements: List[Dict[str, Optional[str]]],
    left_measurements: List[Dict[str, Optional[str]]]
) -> pd.DataFrame:
    """右眼・左眼の元データと採用値を結合したDataFrameを生成する"""
    common_columns = ['ファイル名', '検査眼', '検査日']

    right_df = build_measurement_dataframe(right_measurements, common_columns, MEASURE_KEYS, UNITS)
    left_df = build_measurement_dataframe(left_measurements, common_columns, MEASURE_KEYS, UNITS)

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

    # 計算用の一時列を除去する
    for temp_col in ('AvgK_diff', 'CYL_diff'):
        if temp_col in combined_df.columns:
            combined_df = combined_df.drop(columns=[temp_col])

    # 種別列を末尾へ移動する
    cols = combined_df.columns.tolist()
    if '種別' in cols:
        cols.remove('種別')
        cols.append('種別')
        combined_df = combined_df[cols]  # type: ignore

    return combined_df

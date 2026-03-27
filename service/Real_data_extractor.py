import cv2
import logging
import numpy as np
import pandas as pd
import pytesseract
from pathlib import Path
from typing import Dict, List, Optional, Tuple, cast
from service.base_extractor import preprocess_image, process_directory as _process_directory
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

    roi_measurements = image[
        int(height * roi_coords['measurements']['y1']):int(height * roi_coords['measurements']['y2']),
        int(width * roi_coords['measurements']['x1']):int(width * roi_coords['measurements']['x2'])
    ]
    roi_axis = image[
        int(height * roi_coords['axis']['y1']):int(height * roi_coords['axis']['y2']),
        int(width * roi_coords['axis']['x1']):int(width * roi_coords['axis']['x2'])
    ]

    return roi_measurements, roi_axis


def extract_measurements(image_path: str, eye_side: str, config: ConfigManager) -> Dict[str, Optional[str]]:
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

        pytesseract.pytesseract.tesseract_cmd = config.get_tesseract_path()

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

        custom_config = r'--oem 3 --psm 6 -c tessedit_char_whitelist=0123456789.'
        text_measurements = pytesseract.image_to_string(processed_measurements, config=custom_config)
        text_axis = pytesseract.image_to_string(processed_axis, config=custom_config)

        numbers = []
        for line in text_measurements.split('\n'):
            clean_line = ''.join(filter(lambda x: x.isdigit() or x == '.', line.strip()))
            if clean_line:
                try:
                    numbers.append(str(float(clean_line)))
                except ValueError:
                    continue

        axis_value = None
        for line in text_axis.split('\n'):
            clean_line = ''.join(filter(lambda x: x.isdigit(), line.strip()))
            if clean_line:
                axis_value = clean_line
                break

        measure_items = ['Ks', 'Kf', 'CYL', 'AvgK', 'AA', 'ACCP']
        for i, label in enumerate(measure_items):
            if i < len(numbers):
                if label == 'CYL' and numbers[i] != '0':
                    measurements[label] = str(-float(numbers[i]))
                else:
                    measurements[label] = numbers[i]

        if measurements['CYL'] is not None and measurements['CYL'] != '0':
            measurements['Axis'] = axis_value

    except Exception as e:
        logging.error(f"測定値抽出中にエラーが発生: {str(e)}")
        measurements['エラー'] = str(e)

    return measurements


def select_representative_row(df: pd.DataFrame) -> Optional[pd.Series]:
    """AvgKの中央値に最も近い行を採用値として選択する"""
    if df.empty:
        return None
    df = df.copy()
    df['AvgK (D)'] = pd.to_numeric(df['AvgK (D)'], errors='coerce')
    df['CYL (D)'] = pd.to_numeric(df['CYL (D)'], errors='coerce')
    median_avgk = df['AvgK (D)'].median()
    median_rows = df[df['AvgK (D)'] == median_avgk].copy()

    if median_rows.empty:
        df['AvgK_diff'] = abs(df['AvgK (D)'] - median_avgk)
        min_idx = df['AvgK_diff'].idxmin()  # type: ignore[union-attr]
        return df.loc[min_idx].drop('AvgK_diff')
    elif len(median_rows) > 1:
        median_cyl = df['CYL (D)'].median()
        median_rows['CYL_diff'] = abs(median_rows['CYL (D)'] - median_cyl)
        min_idx = median_rows['CYL_diff'].idxmin()  # type: ignore[union-attr]
        return median_rows.loc[min_idx].drop('CYL_diff')
    else:
        return median_rows.iloc[0]


def process_directory(directory_path: str, eye_side: str, config: ConfigManager) -> List[Dict[str, Optional[str]]]:
    return _process_directory(directory_path, eye_side, config, extract_measurements, UNITS)


def create_separated_dataframe(right_measurements: List[Dict], left_measurements: List[Dict]) -> pd.DataFrame:
    common_columns = ['ファイル名', '検査眼', '検査日']
    column_rename: Dict[str, str] = {col: f"{col} ({UNITS[col]})" for col in MEASURE_KEYS}

    right_df = pd.DataFrame(right_measurements)
    if not right_df.empty:
        right_df = right_df[common_columns + MEASURE_KEYS]
        right_df.insert(0, '種別', '元データ')
    else:
        right_df = pd.DataFrame(columns=common_columns + MEASURE_KEYS + ['種別'])

    left_df = pd.DataFrame(left_measurements)
    if not left_df.empty:
        left_df = left_df[common_columns + MEASURE_KEYS]
        left_df.insert(0, '種別', '元データ')
    else:
        left_df = pd.DataFrame(columns=common_columns + MEASURE_KEYS + ['種別'])

    right_df = right_df.rename(columns=column_rename)  # type: ignore[call-overload]
    left_df = left_df.rename(columns=column_rename)  # type: ignore[call-overload]

    right_selected = select_representative_row(right_df)
    left_selected = select_representative_row(left_df)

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

    if final_dfs:
        combined_df = cast(pd.DataFrame, pd.concat(final_dfs, ignore_index=True))
    else:
        combined_df = pd.DataFrame()

    for temp_col in ('AvgK_diff', 'CYL_diff'):
        if temp_col in combined_df.columns:
            combined_df = cast(pd.DataFrame, combined_df.drop(columns=[temp_col]))

    cols = combined_df.columns.tolist()
    if '種別' in cols:
        cols.remove('種別')
        cols.append('種別')
        combined_df = cast(pd.DataFrame, combined_df[cols])

    return combined_df


def main():
    config = ConfigManager()
    right_directory = config.config.get('Paths', 'Right_Real_path')
    left_directory = config.config.get('Paths', 'Left_Real_path')
    output_path = str(Path(config.config.get('Paths', 'output_path')) / 'Real_data.csv')

    try:
        output = Path(output_path)
        if output.exists():
            output.unlink()

        print("\n=== 右眼画像の処理を開始 ===")
        right_measurements = process_directory(right_directory, 'R', config)
        print(f"\n右眼の処理完了: {len(right_measurements)}件のファイルを処理しました")

        print("\n=== 左眼画像の処理を開始 ===")
        left_measurements = process_directory(left_directory, 'L', config)
        print(f"\n左眼の処理完了: {len(left_measurements)}件のファイルを処理しました")

        if right_measurements or left_measurements:
            df = create_separated_dataframe(right_measurements, left_measurements)
            output.parent.mkdir(parents=True, exist_ok=True)
            df.to_csv(output_path, index=False, encoding='utf-8-sig')
            print(f'\n処理完了: 合計{len(right_measurements) + len(left_measurements)}件のファイルを処理しました')
            print(f'出力ファイル: {output_path}')
        else:
            print('\nエラー: 処理可能な画像ファイルが見つかりませんでした')

    except OSError as e:
        logging.error(f'エラーが発生しました: {str(e)}')


if __name__ == '__main__':
    main()

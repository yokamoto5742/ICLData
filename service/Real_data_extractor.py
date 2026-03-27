import cv2
import logging
import os
import numpy as np
import pandas as pd
import pytesseract
from pathlib import Path
from typing import Dict, List, Mapping, Optional, Tuple, cast
from utils.config_manager import ConfigManager

logging.basicConfig(level=logging.INFO)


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

    # 通常の測定値領域
    roi_measurements = image[
        int(height * roi_coords['measurements']['y1']):int(height * roi_coords['measurements']['y2']),
        int(width * roi_coords['measurements']['x1']):int(width * roi_coords['measurements']['x2'])
    ]

    # Axis値の領域
    roi_axis = image[
        int(height * roi_coords['axis']['y1']):int(height * roi_coords['axis']['y2']),
        int(width * roi_coords['axis']['x1']):int(width * roi_coords['axis']['x2'])
    ]

    return roi_measurements, roi_axis

def preprocess_image(roi: np.ndarray) -> np.ndarray:
    scale_factor = 2
    height, width = roi.shape[:2]
    enlarged = cv2.resize(roi, (width * scale_factor, height * scale_factor),
                          interpolation=cv2.INTER_CUBIC)

    # グレースケール変換
    gray = cv2.cvtColor(enlarged, cv2.COLOR_BGR2GRAY)

    # 二値化処理（大津の方法）
    _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return binary


def extract_measurements(image_path: str, eye_side: str, config: ConfigManager) -> Dict[str, Optional[str]]:
    measurements = {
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

        cv2.imwrite(str(debug_output_dir / f'processed_{image_path_obj.stem}.jpg'),
                    processed_measurements)
        cv2.imwrite(str(debug_output_dir / f'processed_axis_{image_path_obj.stem}.jpg'), processed_axis)

        custom_config = r'--oem 3 --psm 6 -c tessedit_char_whitelist=0123456789.'
        text_measurements = pytesseract.image_to_string(processed_measurements, config=custom_config)

        # Axis値の抽出
        text_axis = pytesseract.image_to_string(processed_axis, config=custom_config)

        # 通常の測定値の処理
        numbers = []
        for line in text_measurements.split('\n'):
            clean_line = ''.join(filter(lambda x: x.isdigit() or x == '.', line.strip()))
            if clean_line:
                try:
                    num = float(clean_line)
                    numbers.append(str(num))
                except ValueError:
                    continue

        # Axis値の処理
        axis_value = None
        for line in text_axis.split('\n'):
            clean_line = ''.join(filter(lambda x: x.isdigit(), line.strip()))
            if clean_line:
                try:
                    axis_value = clean_line
                    break
                except ValueError:
                    continue

        measure_items = ['Ks', 'Kf', 'CYL', 'AvgK', 'AA', 'ACCP']
        for i, label in enumerate(measure_items):
            if i < len(numbers):
                if label == 'CYL' and numbers[i] != '0':
                    measurements[label] = str(-float(numbers[i]))
                else:
                    measurements[label] = numbers[i]

        # Axis値の設定（CYLが0でない場合のみ）
        if measurements['CYL'] is not None and measurements['CYL'] != '0':
            measurements['Axis'] = axis_value

    except Exception as e:
        logging.error(f"測定値抽出中にエラーが発生: {str(e)}")
        measurements['エラー'] = str(e)

    return measurements

def process_directory(directory_path: str, eye_side: str, config: ConfigManager) -> List[Dict[str, Optional[str]]]:
    extensions = ('.jpg', '.jpeg')
    measurements_list = []

    directory = Path(directory_path)
    if not directory.exists():
        logging.error(f"ディレクトリが存在しません: {directory_path}")
        return measurements_list

    for file_path in directory.glob('*.*'):
        if file_path.suffix.lower() in [ext.lower() for ext in extensions]:
            try:
                print(f"\n処理中 ({eye_side}): {file_path.name}")
                measurements = extract_measurements(str(file_path), eye_side, config)
                measurements_list.append(measurements)
                print_measurements(measurements)
            except Exception as e:
                logging.error(f'エラー ({eye_side} - {file_path.name}): {str(e)}')

    return measurements_list

def print_measurements(measurements: Mapping[str, str | None]) -> None:
    units = {
        'Ks': 'D',
        'Kf': 'D',
        'CYL': 'D',
        'Axis': '°',
        'AvgK': 'D',
        'AA': '％',
        'ACCP': 'D',
    }

    print("\n=== 測定結果 ===")
    print("=" * 30)
    print(f"ファイル名: {measurements['ファイル名']}")
    print(f"検査眼: {measurements['検査眼']}")
    max_key_length = max(len(key) for key in measurements.keys() if key not in ['ファイル名', '検査眼'])

    for key, value in measurements.items():
        if key in ['ファイル名', '検査眼']:
            continue
        if value is not None:
            formatted_key = f"{key:<{max_key_length}}"
            print(f"{formatted_key} : {value:>8} {units.get(key, '')}")
        else:
            formatted_key = f"{key:<{max_key_length}}"
            print(f"{formatted_key} : データなし")
    print("=" * 30)


def create_separated_dataframe(right_measurements: List[Dict], left_measurements: List[Dict]) -> pd.DataFrame:
    common_columns = ['ファイル名', '検査眼', '検査日']
    measure_columns = ['Ks', 'Kf', 'CYL', 'Axis', 'AvgK', 'AA', 'ACCP']
    units = {
        'Ks': 'D',
        'Kf': 'D',
        'CYL': 'D',
        'Axis': '°',
        'AvgK': 'D',
        'AA': '％',
        'ACCP': 'D',
    }

    # 右眼データの処理
    right_df = pd.DataFrame(right_measurements)
    if not right_df.empty:
        right_df = right_df[common_columns + measure_columns]
        right_df.insert(0, '種別', '元データ')
    else:
        right_df = pd.DataFrame(columns=common_columns + measure_columns + ['種別'])  # ここを修正

    # 左眼データの処理
    left_df = pd.DataFrame(left_measurements)
    if not left_df.empty:
        left_df = left_df[common_columns + measure_columns]
        left_df.insert(0, '種別', '元データ')
    else:
        left_df = pd.DataFrame(columns=common_columns + measure_columns + ['種別'])  # ここを修正

    # 列名に単位を追加
    column_rename: Dict[str, str] = {}
    for col in measure_columns:
        if col in units:
            column_rename[col] = f"{col} ({units[col]})"

    right_df = right_df.rename(columns=column_rename)  # type: ignore[call-overload]
    left_df = left_df.rename(columns=column_rename)  # type: ignore[call-overload]

    # 右眼の採用値を計算
    right_selected = None
    if not right_df.empty:
        right_df['AvgK (D)'] = pd.to_numeric(right_df['AvgK (D)'], errors='coerce')
        right_df['CYL (D)'] = pd.to_numeric(right_df['CYL (D)'], errors='coerce')
        median_avgk_right = right_df['AvgK (D)'].median()
        median_rows_right = right_df[right_df['AvgK (D)'] == median_avgk_right].copy()

        if median_rows_right.empty:
            # 偶数件数でAvgKの中央値がいずれの行とも一致しない場合、最近傍行を選択
            right_df['AvgK_diff'] = abs(right_df['AvgK (D)'] - median_avgk_right)
            min_idx = right_df['AvgK_diff'].idxmin()  # type: ignore[union-attr]
            right_selected = right_df.loc[min_idx].drop('AvgK_diff')
        elif len(median_rows_right) > 1:
            median_cyl_right = right_df['CYL (D)'].median()
            median_rows_right['CYL_diff'] = abs(median_rows_right['CYL (D)'] - median_cyl_right)
            min_idx = median_rows_right['CYL_diff'].idxmin()  # type: ignore[union-attr]
            right_selected = median_rows_right.loc[min_idx].drop('CYL_diff')
        else:
            right_selected = median_rows_right.iloc[0]

    # 左眼の採用値を計算
    left_selected = None
    if not left_df.empty:
        left_df['AvgK (D)'] = pd.to_numeric(left_df['AvgK (D)'], errors='coerce')
        left_df['CYL (D)'] = pd.to_numeric(left_df['CYL (D)'], errors='coerce')
        median_avgk_left = left_df['AvgK (D)'].median()
        median_rows_left = left_df[left_df['AvgK (D)'] == median_avgk_left].copy()

        if median_rows_left.empty:
            # 偶数件数でAvgKの中央値がいずれの行とも一致しない場合、最近傍行を選択
            left_df['AvgK_diff'] = abs(left_df['AvgK (D)'] - median_avgk_left)
            min_idx = left_df['AvgK_diff'].idxmin()  # type: ignore[union-attr]
            left_selected = left_df.loc[min_idx].drop('AvgK_diff')
        elif len(median_rows_left) > 1:
            median_cyl_left = left_df['CYL (D)'].median()
            median_rows_left['CYL_diff'] = abs(median_rows_left['CYL (D)'] - median_cyl_left)
            min_idx = median_rows_left['CYL_diff'].idxmin()  # type: ignore[union-attr]
            left_selected = median_rows_left.loc[min_idx].drop('CYL_diff')
        else:
            left_selected = median_rows_left.iloc[0]

    # データフレームを分割して結合
    final_dfs = []

    # 右眼の通常データ
    if not right_df.empty:
        final_dfs.append(right_df)

    # 右眼の採用値
    if right_selected is not None:
        right_selected_df = pd.DataFrame([right_selected])
        right_selected_df['種別'] = '採用値'
        final_dfs.append(right_selected_df)

    # 左眼の通常データ
    if not left_df.empty:
        final_dfs.append(left_df)

    # 左眼の採用値
    if left_selected is not None:
        left_selected_df = pd.DataFrame([left_selected])
        left_selected_df['種別'] = '採用値'
        final_dfs.append(left_selected_df)

    # 全てのデータフレームを結合
    if final_dfs:
        combined_df = cast(pd.DataFrame, pd.concat(final_dfs, ignore_index=True))
    else:
        combined_df = pd.DataFrame()

    # 計算用の一時列を削除
    if 'AvgK_diff' in combined_df.columns:
        combined_df = cast(pd.DataFrame, combined_df.drop(columns=['AvgK_diff']))
    if 'CYL_diff' in combined_df.columns:
        combined_df = cast(pd.DataFrame, combined_df.drop(columns=['CYL_diff']))

    # データ種別列を最後に移動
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
    output_base = config.config.get('Paths', 'output_path')
    output_path = str(Path(output_base) / 'Real_data.csv')

    try:
        if os.path.exists(output_path):
            os.remove(output_path)

        print("\n=== 右眼画像の処理を開始 ===")
        right_measurements = process_directory(right_directory, 'R', config)
        print(f"\n右眼の処理完了: {len(right_measurements)}件のファイルを処理しました")

        print("\n=== 左眼画像の処理を開始 ===")
        left_measurements = process_directory(left_directory, 'L', config)
        print(f"\n左眼の処理完了: {len(left_measurements)}件のファイルを処理しました")

        if right_measurements or left_measurements:
            df = create_separated_dataframe(right_measurements, left_measurements)
            Path(output_path).parent.mkdir(parents=True, exist_ok=True)
            df.to_csv(output_path, index=False, encoding='utf-8-sig')
            print(f'\n処理完了: 合計{len(right_measurements) + len(left_measurements)}件のファイルを処理しました')
            print(f'出力ファイル: {output_path}')
        else:
            print('\nエラー: 処理可能な画像ファイルが見つかりませんでした')

    except Exception as e:
        logging.error(f'エラーが発生しました: {str(e)}')


if __name__ == '__main__':
    main()

import cv2
import numpy as np
import pandas as pd
import pytesseract
from typing import Dict, List, Optional
from pathlib import Path
from utils.config_manager import ConfigManager
import logging
import os

logging.basicConfig(level=logging.INFO)


def extract_measurement_region(image: np.ndarray, config: ConfigManager) -> np.ndarray:
    height, width = image.shape[:2]
    measure_items = ['CCT', 'WTW', 'ACW', 'CLR', 'ATA', 'ACD']
    rois = []

    for item in measure_items:
        section = f'ICLSIZE_{item}'
        x1_val = float(config.config.get(section, 'x1', fallback='0.137'))
        y1_val = float(config.config.get(section, 'y1', fallback='0.460'))
        x2_val = float(config.config.get(section, 'x2', fallback='0.207'))
        y2_val = float(config.config.get(section, 'y2', fallback='0.650'))

        y1, y2 = int(height * y1_val), int(height * y2_val)
        x1, x2 = int(width * x1_val), int(width * x2_val)
        roi = image[y1:y2, x1:x2]
        if roi.size > 0:
            rois.append(roi)

    if not rois:
        return image

    # cv2.vconcat は横幅が完全一致必須のため、最大幅に揃える
    max_width = max(roi.shape[1] for roi in rois)
    padded_rois = []
    for roi in rois:
        h, w = roi.shape[:2]
        if w < max_width:
            padding = np.zeros((h, max_width - w, 3), dtype=roi.dtype)
            padded_rois.append(cv2.hconcat([roi, padding]))
        else:
            padded_rois.append(roi[:, :max_width])

    return cv2.vconcat(padded_rois)


def preprocess_image(roi: np.ndarray) -> np.ndarray:
    # 画像の拡大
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

        pytesseract.pytesseract.tesseract_cmd = config.get_tesseract_path()

        image = cv2.imread(str(image_path_obj))
        if image is None:
            raise ValueError(f"画像の読み込みに失敗しました: {image_path}")

        roi = extract_measurement_region(image, config)
        processed_roi = preprocess_image(roi)

        debug_output = Path(config.config.get('Paths', 'processed_path')) / f'processed_{image_path_obj.stem}.jpg'
        debug_output.parent.mkdir(exist_ok=True)
        cv2.imwrite(str(debug_output), processed_roi)
        custom_config = r'--oem 3 --psm 6 -c tessedit_char_whitelist=0123456789-−‐‑‒–—―ーｰ.'
        text = pytesseract.image_to_string(processed_roi, config=custom_config)

        numbers = []
        for line in text.split('\n'):
            # 様々な種類のハイフンを通常の'-'に統一
            normalized_line = line.strip()
            for hyphen in ['−', '‐', '‑', '‒', '–', '—', '―', 'ー', 'ｰ']:
                normalized_line = normalized_line.replace(hyphen, '-')

            clean_line = ''.join(filter(lambda x: x.isdigit() or x in ['.', '-'], normalized_line))
            if clean_line:
                try:
                    if clean_line.startswith('-'):
                        num = -float(clean_line[1:])
                    else:
                        num = float(clean_line)
                    numbers.append(num)  # 数値として保存
                except ValueError:
                    continue

        measure_items = ['CCT', 'WTW', 'ACW', 'CLR', 'ATA', 'ACD']
        for i, label in enumerate(measure_items):
            if i < len(numbers):
                measurements[label] = numbers[i]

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
                if not any(measurements.get(key) for key in ['CCT', 'WTW', 'ACW', 'CLR', 'ATA', 'ACD']):
                    logging.warning(f"測定値が取得できませんでした: {file_path.name}")
                measurements_list.append(measurements)
                print_measurements(measurements)
            except Exception as e:
                logging.error(f'エラー ({eye_side} - {file_path.name}): {str(e)}', exc_info=True)

    return measurements_list


def print_measurements(measurements: Dict[str, str]) -> None:
    units = {
        'CCT': 'μm',
        'WTW': 'mm',
        'ACW': 'mm',
        'CLR': 'μm',
        'ATA': 'mm',
        'ACD': 'mm',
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
    measure_columns = ['CCT', 'WTW', 'ACW', 'CLR', 'ATA', 'ACD']
    units = {
        'CCT': 'μm',
        'WTW': 'mm',
        'ACW': 'mm',
        'CLR': 'μm',
        'ATA': 'mm',
        'ACD': 'mm',
    }

    # データ型の定義
    dtypes = {
        'ファイル名': str,
        '検査眼': str,
        '検査日': str,
        'CCT': float,
        'WTW': float,
        'ACW': float,
        'CLR': float,
        'ATA': float,
        'ACD': float
    }

    try:
        # 右眼データの処理
        right_df = pd.DataFrame(right_measurements)
        if not right_df.empty:
            right_df = right_df[common_columns + measure_columns]
        else:
            right_df = pd.DataFrame(columns=common_columns + measure_columns)
            # データ型の変換
            for col, dtype in dtypes.items():
                if col in right_df.columns:
                    right_df[col] = pd.to_numeric(right_df[col], errors='coerce') if dtype == float else right_df[
                        col].astype(dtype)

        # 左眼データの処理
        left_df = pd.DataFrame(left_measurements)
        if not left_df.empty:
            left_df = left_df[common_columns + measure_columns]
        else:
            left_df = pd.DataFrame(columns=common_columns + measure_columns)
            # データ型の変換
            for col, dtype in dtypes.items():
                if col in left_df.columns:
                    left_df[col] = pd.to_numeric(left_df[col], errors='coerce') if dtype == float else left_df[
                        col].astype(dtype)

        # 列名に単位を追加
        column_rename = {}
        for col in measure_columns:
            if col in units:
                column_rename[col] = f"{col} ({units[col]})"

        right_df = right_df.rename(columns=column_rename)
        left_df = left_df.rename(columns=column_rename)

        # データの結合
        combined_df = pd.concat([right_df, left_df], ignore_index=True)

        return combined_df

    except Exception as e:
        logging.error(f"データフレーム作成中にエラーが発生: {str(e)}")
        return pd.DataFrame(columns=common_columns + measure_columns)


def main():
    config = ConfigManager()
    right_directory = config.config.get('Paths', 'Right_ICLSIZE_path')
    left_directory = config.config.get('Paths', 'Left_ICLSIZE_path')
    output_base = config.config.get('Paths', 'output_path')
    output_path = str(Path(output_base) / 'ICLSIZE_data.csv')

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

            if not df.empty:
                # CSVファイルのディレクトリが存在することを確認
                Path(output_path).parent.mkdir(parents=True, exist_ok=True)

                # CSVファイルへの出力
                df.to_csv(output_path, index=False, encoding='utf-8-sig')
                print(f'\n処理完了: 合計{len(right_measurements) + len(left_measurements)}件のファイルを処理しました')
                print(f'出力ファイル: {output_path}')
            else:
                logging.warning('データフレームが空のため、CSVファイルは作成されませんでした')
                print('警告: データが見つかりませんでした')
        else:
            logging.warning('処理可能な画像ファイルが見つかりませんでした')
            print('\nエラー: 処理可能な画像ファイルが見つかりませんでした')

    except Exception as e:
        logging.error(f'エラーが発生しました: {str(e)}')
        print(f'エラー: {str(e)}')


if __name__ == '__main__':
    main()

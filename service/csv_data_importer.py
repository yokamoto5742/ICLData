import logging
import subprocess
from datetime import datetime
from pathlib import Path

import pandas as pd
from openpyxl import load_workbook

from utils.config_manager import ConfigManager

logging.basicConfig(level=logging.INFO)


def write_data_to_worksheet(df,
                            worksheet,
                            eye_type,
                            start_row,
                            num_rows,
                            num_cols):
    """検査眼のデータをワークシートに書き込む"""
    filtered_df = df[df['検査眼'] == eye_type]
    # enumerateの第2引数でExcelの開始行を指定
    for i, row in enumerate(filtered_df.iloc[0:num_rows, 0:num_cols].values, start_row):
        for j, value in enumerate(row, 1):
            # openpyxl用にpd.Timestampをdatetimeに変換
            if isinstance(value, pd.Timestamp):
                worksheet.cell(row=i, column=j, value=value.to_pydatetime())
            else:
                worksheet.cell(row=i, column=j, value=value)


def import_data() -> bool:
    try:
        config_manager = ConfigManager()
        config_manager.load_config()

        output_path = Path(config_manager.config['Paths']['output_path'])
        excel_file = output_path / 'IPCL検査データ注文書.xlsm'

        workbook = load_workbook(filename=excel_file, keep_vba=True)
        worksheet = workbook['転記データ']

        iclsize_file = output_path / 'ICLSIZE_data.csv'
        if iclsize_file.exists():
            iclsize_df = pd.read_csv(iclsize_file, header=0, parse_dates=['検査日'])
            # ICLSIZEデータ: 右眼は2行目、左眼は11行目から
            write_data_to_worksheet(iclsize_df, worksheet, 'R', 2, 9, 9)
            write_data_to_worksheet(iclsize_df, worksheet, 'L', 11, 9, 9)

        real_file = output_path / 'Real_data.csv'
        if real_file.exists():
            real_df = pd.read_csv(real_file, header=0, parse_dates=['検査日'])
            # Realデータ: 右眼は22行目、左眼は26行目から
            write_data_to_worksheet(real_df, worksheet, 'R', 22, 4, 11)
            write_data_to_worksheet(real_df, worksheet, 'L', 26, 4, 11)

        # 保存後にExcelで開いたとき基本情報シートを最前面に表示
        workbook.active = workbook['基本情報']

        downloads_path = Path.home() / 'Downloads'
        current_date = datetime.now().strftime('%y%m%d%H%M')
        new_filepath = downloads_path / f'IPCL検査データ注文書{current_date}.xlsm'

        workbook.save(new_filepath)

        subprocess.Popen(['start', 'excel', str(new_filepath)], shell=True)
        subprocess.Popen(['explorer', str(downloads_path)], shell=True)

        return True

    except Exception as e:
        logging.error(f"エラーが発生しました: {str(e)}")
        return False

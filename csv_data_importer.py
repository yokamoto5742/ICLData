import os
import pandas as pd
from config_manager import ConfigManager
from pathlib import Path
from openpyxl import load_workbook
from datetime import datetime
import subprocess


def import_data():
    try:
        config_manager = ConfigManager()
        config_manager.load_config()

        output_path = config_manager.config['Paths']['output_path']
        excel_file = os.path.join(output_path, 'IPCL検査データ注文書.xlsm')

        workbook = load_workbook(filename=excel_file, keep_vba=True)
        worksheet = workbook['転記データ']

        # ICLSIZE_data.csvの処理
        iclsize_file = os.path.join(output_path, 'ICLSIZE_data.csv')
        if os.path.exists(iclsize_file):
            iclsize_df = pd.read_csv(iclsize_file, header=0, parse_dates=['検査日'])
            # 右眼データ (A2-A10)
            right_df = iclsize_df[iclsize_df['検査眼'] == 'R']
            for i, row in enumerate(right_df.iloc[0:9, 0:9].values, 2):
                for j, value in enumerate(row, 1):
                    if isinstance(value, pd.Timestamp):
                        worksheet.cell(row=i, column=j, value=value.to_pydatetime())
                    else:
                        worksheet.cell(row=i, column=j, value=value)
            # 左眼データ (A11-A19)
            left_df = iclsize_df[iclsize_df['検査眼'] == 'L']
            for i, row in enumerate(left_df.iloc[0:9, 0:9].values, 11):
                for j, value in enumerate(row, 1):
                    if isinstance(value, pd.Timestamp):
                        worksheet.cell(row=i, column=j, value=value.to_pydatetime())
                    else:
                        worksheet.cell(row=i, column=j, value=value)

        # Real_data.csvの処理
        real_file = os.path.join(output_path, 'Real_data.csv')
        if os.path.exists(real_file):
            real_df = pd.read_csv(real_file, header=0, parse_dates=['検査日'])
            # 右眼データ (A22-A25)
            right_df = real_df[real_df['検査眼'] == 'R']
            for i, row in enumerate(right_df.iloc[0:4, 0:11].values, 22):
                for j, value in enumerate(row, 1):
                    if isinstance(value, pd.Timestamp):
                        worksheet.cell(row=i, column=j, value=value.to_pydatetime())
                    else:
                        worksheet.cell(row=i, column=j, value=value)

            # 左眼データ (A26-A29)
            left_df = real_df[real_df['検査眼'] == 'L']
            for i, row in enumerate(left_df.iloc[0:4, 0:11].values, 26):
                for j, value in enumerate(row, 1):
                    if isinstance(value, pd.Timestamp):
                        worksheet.cell(row=i, column=j, value=value.to_pydatetime())
                    else:
                        worksheet.cell(row=i, column=j, value=value)

        workbook.active = workbook['基本情報']

        downloads_path = os.path.join(os.path.expanduser('~'), 'Downloads')
        current_date = datetime.now().strftime('%y%m%d%H%M')
        new_filename = f'IPCL検査データ注文書{current_date}.xlsm'
        new_filepath = os.path.join(downloads_path, new_filename)

        workbook.save(new_filepath)

        subprocess.Popen(['start', 'excel', new_filepath], shell=True)
        subprocess.Popen(['explorer', downloads_path], shell=True)

        return True

    except Exception as e:
        print(f"エラーが発生しました: {str(e)}")
        return False


if __name__ == '__main__':
    import_data()

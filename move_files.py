import os
import shutil
import re


def move_jpeg_files():
    # デスクトップのパスを取得
    desktop_path = os.path.join(os.path.expanduser('~'), 'Desktop')

    # 移動先のパス
    destination_path = r'C:\Shinseikai\ICLData\ICLimage\Right\ICLSIZE'

    print(f'移動元フォルダ: {desktop_path}')
    print(f'移動先フォルダ: {destination_path}')
    print('-' * 50)

    # 8桁の数字のパターン（.jpgまたは.jpeg）
    pattern = re.compile(r'^\d{8}\.jpe?g$', re.IGNORECASE)

    # 移動したファイルの数をカウント
    moved_files = 0

    # デスクトップ直下のファイルのみを処理（サブフォルダは無視）
    for filename in [f for f in os.listdir(desktop_path) if os.path.isfile(os.path.join(desktop_path, f))]:
        # 8桁の数字のJPEGファイルかチェック
        if pattern.match(filename):
            source_file = os.path.join(desktop_path, filename)
            destination_file = os.path.join(destination_path, filename)

            try:
                # ファイルを移動
                shutil.move(source_file, destination_file)
                print(f'移動成功: {filename}')
                moved_files += 1

            except Exception as e:
                print(f'エラー - {filename}: {str(e)}')

    print('-' * 50)
    print(f'合計 {moved_files} 個のファイルを移動しました。')
    print(f'移動元: {desktop_path}')
    print(f'移動先: {destination_path}')


if __name__ == '__main__':
    # 移動先のディレクトリが存在するか確認
    if not os.path.exists(r'C:\Shinseikai\ICLData\ICLimage\Right\ICLSIZE'):
        print('エラー: 移動先のディレクトリが存在しません。')
    else:
        move_jpeg_files()
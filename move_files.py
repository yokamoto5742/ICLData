import os
import shutil
import re
import configparser


def read_config():
    config = configparser.ConfigParser()
    config.read('config.ini')
    return config['Paths']


def get_prefix_from_path(path):
    parts = os.path.normpath(path).split(os.sep)
    return f"{parts[-2]}_{parts[-1]}_"


def move_to_destination():
    paths = read_config()
    destination_path = paths['Right_ICLSIZE_path']
    desktop_path = os.path.join(os.path.expanduser('~'), 'Desktop')

    print(f'移動元フォルダ: {desktop_path}')
    print(f'移動先フォルダ: {destination_path}')
    print('-' * 50)

    prefix = get_prefix_from_path(destination_path)
    pattern = re.compile(r'^\d{8}\.jpe?g$', re.IGNORECASE)
    moved_files = 0

    for filename in [f for f in os.listdir(desktop_path) if os.path.isfile(os.path.join(desktop_path, f))]:
        if pattern.match(filename):
            source_file = os.path.join(desktop_path, filename)
            new_filename = prefix + filename
            destination_file = os.path.join(destination_path, new_filename)

            try:
                shutil.move(source_file, destination_file)
                print(f'移動成功: {filename} → {new_filename}')
                moved_files += 1

            except Exception as e:
                print(f'エラー - {filename}: {str(e)}')

    print('-' * 50)
    print(f'合計 {moved_files} 個のファイルを移動しました。')
    print(f'移動元: {desktop_path}')
    print(f'移動先: {destination_path}')
    print(f'追加されたプレフィックス: {prefix}')


def select_source_folder():
    paths = read_config()
    folders = {
        '1': ('Right_ICLSIZE_path', '右眼 ICLSIZE'),
        '2': ('Left_ICLSIZE_path', '左眼 ICLSIZE'),
        '3': ('Right_Real_path', '右眼 Real'),
        '4': ('Left_Real_path', '左眼 Real')
    }

    print("\n復元元のフォルダを選択してください：")
    for key, (_, desc) in folders.items():
        folder_path = paths[folders[key][0]]
        print(f"{key}: {desc} ({folder_path})")

    while True:
        choice = input("選択 (1-4): ")
        if choice in folders:
            return paths[folders[choice][0]]
        print("無効な選択です。1-4の数字を入力してください。")


def move_back_to_desktop():
    source_path = select_source_folder()
    desktop_path = os.path.join(os.path.expanduser('~'), 'Desktop')

    print(f'移動元フォルダ: {source_path}')
    print(f'移動先フォルダ: {desktop_path}')
    print('-' * 50)

    prefix = get_prefix_from_path(source_path)
    pattern = re.compile(f'^{prefix}\d{{8}}\.jpe?g$', re.IGNORECASE)
    moved_files = 0

    for filename in os.listdir(source_path):
        if pattern.match(filename):
            source_file = os.path.join(source_path, filename)
            # プレフィックスを削除して元のファイル名に戻す
            original_filename = filename[len(prefix):]
            destination_file = os.path.join(desktop_path, original_filename)

            try:
                shutil.move(source_file, destination_file)
                print(f'移動成功: {filename} → {original_filename}')
                moved_files += 1

            except Exception as e:
                print(f'エラー - {filename}: {str(e)}')

    print('-' * 50)
    print(f'合計 {moved_files} 個のファイルをデスクトップに戻しました。')
    print(f'移動元: {source_path}')
    print(f'移動先: {desktop_path}')


if __name__ == '__main__':
    while True:
        print("\n実行したい操作を選択してください：")
        print("1: デスクトップのファイルを移動する")
        print("2: ファイルをデスクトップに戻す")
        print("3: 終了")

        choice = input("選択 (1-3): ")

        if choice == "1":
            try:
                paths = read_config()
                destination_path = paths['Right_ICLSIZE_path']

                if not os.path.exists(destination_path):
                    print(f'エラー: 移動先のディレクトリが存在しません: {destination_path}')
                else:
                    move_to_destination()
            except Exception as e:
                print(f'エラー: 設定ファイルの読み込みに失敗しました: {str(e)}')

        elif choice == "2":
            try:
                move_back_to_desktop()
            except Exception as e:
                print(f'エラー: {str(e)}')

        elif choice == "3":
            print("プログラムを終了します。")
            break

        else:
            print("無効な選択です。1-3の数字を入力してください。")

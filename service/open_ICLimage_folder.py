import os
import configparser


def open_image_folder(config_path='config.ini'):
    try:
        # ICLimageフォルダのパスを構築
        iclimage_path = r"C:\Shinseikai\ICLData\ICLimage"

        if os.path.exists(iclimage_path):
            os.startfile(iclimage_path)
            print(f"フォルダを開きました: {iclimage_path}")
        else:
            print(f"フォルダが見つかりません: {iclimage_path}")

    except Exception as e:
        print(f"エラーが発生しました: {str(e)}")


if __name__ == "__main__":
    open_iclimage_folder()

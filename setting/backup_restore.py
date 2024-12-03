import os
import shutil
import configparser
from datetime import datetime

def restore_examination_images(config_path='config.ini'):
    """
    バックアップから検査画像を復元する関数
    
    Args:
        config_path (str): 設定ファイルのパス
    """
    # 設定ファイルの読み込み
    config = configparser.ConfigParser()
    config.read(config_path)
    
    # パスの取得
    base_path = config['Paths']['output_path']
    backup_path = os.path.join(base_path, 'backup')
    
    # ICLimageフォルダのパスを構築
    iclimage_paths = [
        config['Paths']['Right_ICLSIZE_path'],
        config['Paths']['Left_ICLSIZE_path'],
        config['Paths']['Right_Real_path'],
        config['Paths']['Left_Real_path']
    ]
    
    try:
        # バックアップフォルダの存在確認
        if not os.path.exists(backup_path):
            raise FileNotFoundError(f"バックアップフォルダが見つかりません: {backup_path}")
            
        # 各ICLimageフォルダに対して処理を実行
        for path in iclimage_paths:
            if os.path.exists(path):
                # 既存のフォルダ内のファイルを削除
                for file in os.listdir(path):
                    file_path = os.path.join(path, file)
                    if os.path.isfile(file_path):
                        os.remove(file_path)
                
                # フォルダ名を取得
                folder_name = os.path.basename(os.path.dirname(path))
                subfolder_name = os.path.basename(path)
                
                # バックアップフォルダのパスを構築
                backup_subfolder = os.path.join(backup_path, folder_name, subfolder_name)
                
                # バックアップが存在する場合は復元
                if os.path.exists(backup_subfolder):
                    for file in os.listdir(backup_subfolder):
                        if file.lower().endswith(('.jpg', '.jpeg')):
                            src_file = os.path.join(backup_subfolder, file)
                            dst_file = os.path.join(path, file)
                            shutil.copy2(src_file, dst_file)
                
        print("復元が完了しました。")
        print(f"復元元フォルダ: {backup_path}")
        print("以下のフォルダに復元されました:")
        for path in iclimage_paths:
            print(f"- {path}")
            
    except Exception as e:
        print(f"エラーが発生しました: {str(e)}")

if __name__ == "__main__":
    restore_examination_images()

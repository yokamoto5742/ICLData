import os
import shutil
import configparser
from datetime import datetime

def cleanup_examination_images(config_path='config.ini'):
    """
    検査画像のバックアップを作成し、元のフォルダから画像を削除する関数
    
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
        # バックアップフォルダが存在する場合は中身を削除
        if os.path.exists(backup_path):
            shutil.rmtree(backup_path)
        
        # バックアップフォルダを作成
        os.makedirs(backup_path)
        
        # 各ICLimageフォルダに対して処理を実行
        for path in iclimage_paths:
            if os.path.exists(path):
                # フォルダ名を取得
                folder_name = os.path.basename(os.path.dirname(path))
                subfolder_name = os.path.basename(path)
                
                # バックアップ先のパスを作成
                backup_subfolder = os.path.join(backup_path, folder_name, subfolder_name)
                os.makedirs(backup_subfolder, exist_ok=True)
                
                # フォルダ内のJPEGファイルを処理
                for file in os.listdir(path):
                    if file.lower().endswith(('.jpg', '.jpeg')):
                        # ファイルをバックアップ
                        src_file = os.path.join(path, file)
                        dst_file = os.path.join(backup_subfolder, file)
                        shutil.copy2(src_file, dst_file)
                        
                        # 元のファイルを削除
                        os.remove(src_file)
                        
        print("処理が完了しました。")
        print(f"バックアップフォルダ: {backup_path}")
        
    except Exception as e:
        print(f"エラーが発生しました: {str(e)}")

if __name__ == "__main__":
    cleanup_examination_images()

import cv2
import os
import numpy as np

def verify_roi(image_path: str) -> None:

    image = cv2.imread(image_path)
    if image is None:
        raise ValueError("画像の読み込みに失敗しました")

    debug_image = image.copy()
    height, width = image.shape[:2]

    x1 = int(width * 0.225)
    y1 = int(height * 0.610)
    x2 = int(width * 0.2485)
    y2 = int(height * 0.633)

    cv2.rectangle(debug_image, (x1, y1), (x2, y2), (0, 0, 255), 2)

    # デバッグ画像を保存
    cv2.imwrite('debug_roi.png', debug_image)

    # 抽出された領域のみを保存
    roi = image[y1:y2, x1:x2]
    cv2.imwrite('debug_extracted_roi.png', roi)


def main():
    image_path = 'input_image.jpg'  # 入力画像のパス

    try:
        # 抽出領域の確認
        verify_roi(image_path)
        print('デバッグ画像が保存されました：')
        os.startfile('debug_roi.png')

    except Exception as e:
        print(f'エラーが発生しました: {str(e)}')


if __name__ == '__main__':
    main()
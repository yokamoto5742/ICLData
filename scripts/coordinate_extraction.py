import cv2


def main():
    # 読み込む画像ファイルのパスを指定してください
    image_path = r'C:\Users\yokam\PycharmProjects\ICLData\scripts\Right_ICLSIZE_27314231.jpeg'
    img = cv2.imread(image_path)

    if img is None:
        print("画像を読み込めませんでした。パスを確認してください。")
        return

    height, width = img.shape[:2]

    while True:
        print("\n画像ウィンドウ上でマウスをドラッグして範囲を選択し、[Enter]または[Space]キーを押してください。")
        print("終了する場合は [q]キー または [Esc]キー を押してください。")

        # マウスで矩形を選択するウィンドウを表示
        roi = cv2.selectROI("Select Region", img, showCrosshair=True, fromCenter=False)

        # 選択がキャンセルされた場合（全て0）は終了
        if roi == (0, 0, 0, 0):
            break

        # roi は (x, y, w, h) のタプル
        x, y, w, h = roi

        # 画像の幅・高さで割って相対座標（0.0〜1.0）を計算
        x1 = x / width
        y1 = y / height
        x2 = (x + w) / width
        y2 = (y + h) / height

        # config.ini にそのままコピペできる形で出力
        print("-" * 20)
        print("[ICLSIZE_NewItem]  <-- 項目名は適宜変更してください")
        print(f"x1 = {x1:.3f}")
        print(f"y1 = {y1:.3f}")
        print(f"x2 = {x2:.3f}")
        print(f"y2 = {y2:.3f}")
        print("-" * 20)

    cv2.destroyAllWindows()


if __name__ == '__main__':
    main()
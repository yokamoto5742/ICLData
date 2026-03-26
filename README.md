# ICLData

ICL（Implantable Collamer Lens）手術に向けた眼科検査画像を処理する Windows デスクトップアプリケーションです。検査画像から OCR で測定値を自動抽出し、Excel 注文書へ書き出します。

## 機能

- デスクトップ上の検査画像を所定フォルダへ取り込み（右眼・左眼 / ICLSIZE・Real の 4 種別）
- ファイルを `{親フォルダ}_{子フォルダ}_{元ファイル名}.jpg` の形式でリネーム（元に戻す操作にも対応）
- 画像の ROI 切り出し → 2 倍拡大 → グレースケール → Otsu 二値化 → Tesseract OCR で測定値を抽出
  - ICLSIZE: CCT, WTW, ACW, CLR, ATA, ACD
  - Real: Ks, Kf, CYL, Axis, AvgK, AA, ACCP
- 抽出結果を CSV 経由で `IPCL検査データ注文書.xlsm` へ書き込み
- 取り込んだ画像を前後ナビゲートできる画像ビューア
- データのバックアップ・リストア

## 動作環境

| 項目            | 内容                                          |
|---------------|---------------------------------------------|
| OS            | Windows 10 / 11                             |
| Python        | 3.11 以上                                     |
| Tesseract OCR | `C:\Shinseikai\Tesseract-OCR\tesseract.exe` |

Tesseract OCR は別途インストールが必要です。

## インストール

```bash
# リポジトリをクローン
git clone <repository-url>
cd ICLData

# 仮想環境を作成して有効化
python -m venv .venv
.venv\Scripts\activate

# 依存パッケージをインストール
pip install -r requirements.txt
```

## 使い方

```bash
python main.py
```

アプリケーションが起動すると、500×700px の固定サイズウィンドウが表示されます。

1. **画像取り込み** — デスクトップ上の画像を種別（右眼/左眼、ICLSIZE/Real）ごとにボタンで取り込む
2. **データ処理** — 取り込んだ画像から OCR で測定値を抽出し CSV に保存する
3. **Excel 出力** — CSV データを `IPCL検査データ注文書.xlsm` へ書き込む
4. **画像ビューア** — 取り込んだ画像を確認する
5. **システム管理** — バックアップ・リストアを実行する

## 設定

設定ファイル: `utils/config.ini`

| セクション                    | 内容                       |
|--------------------------|--------------------------|
| `[ICLSIZE_Measurements]` | ICLSIZE 画像の ROI 正規化座標    |
| `[Real_Measurements]`    | Real 画像の ROI 正規化座標       |
| `[ImageViewer]`          | 画像ビューアのウィンドウサイズ・位置       |
| `[Paths]`                | Tesseract パス、画像保存先、出力先など |

主要パスのデフォルト値:

```ini
[Paths]
tesseract_path = C:\Shinseikai\Tesseract-OCR\tesseract.exe
ICLimage_path  = C:\Shinseikai\ICLData\ICLimage
output_path    = C:\Shinseikai\ICLData
backup_path    = C:\Shinseikai\ICLData\backup
```

## テスト

```bash
# テストを実行
pytest tests/

# カバレッジ付きで実行
pytest tests/ --cov=app,service,utils
```

```bash
# 型チェック
pyright
```

## ビルド

Windows 実行ファイル（`.exe`）を生成します。実行するとバージョンが自動インクリメントされます。

```bash
python build.py
```

PyInstaller により `dist/ICLData.exe` が生成されます。`utils/config.ini` と `assets/ICLData.ico` が同梱されます。

## ディレクトリ構成

```
ICLData/
├── main.py                  # エントリポイント・MainWindow
├── build.py                 # ビルドスクリプト
├── requirements.txt
├── app/
│   └── __init__.py          # バージョン定義
├── service/
│   ├── ICLSIZE_data_extractor.py
│   ├── Real_data_extractor.py
│   ├── csv_data_importer.py
│   └── ImageViewer.py
├── utils/
│   ├── config.ini
│   └── config_manager.py
├── scripts/
│   └── version_manager.py
├── tests/
└── assets/
    └── ICLData.ico
```
## バージョン情報

- **現在のバージョン**: 1.0.0
- **最終更新日**: 2025年12月24日

## ライセンス

このプロジェクトのライセンス情報については、 [LICENSE](docs/LICENSE) を参照してください。

## 更新履歴

更新履歴は [CHANGELOG.md](./CHANGELOG.md) を参照してください。
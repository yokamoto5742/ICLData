# ICLData

ICL手術に向けた眼科検査画像から測定値を自動抽出し、Excel注文書へ出力するPyQt6デスクトップアプリケーション。

## 機能

- **画像取り込み** - デスクトップから検査画像を種別ごと（右眼/左眼、ICLSIZE/Real）に取り込み
- **自動測定値抽出** - OCRで眼科測定値を自動抽出（ROI切り出し→2倍拡大→グレースケール→二値化→Tesseract）
  - ICLSIZE: CCT, WTW, ACW, CLR, ATA, ACD
  - Real: Ks, Kf, CYL, Axis, AvgK, AA, ACCP
- **Excel出力** - 抽出データを`IPCL検査データ注文書.xlsm`へ書き込み
- **画像ビューア** - 前後ナビゲーション機能付きビューア
- **バックアップ・リストア** - システムデータの保全機能

## 動作環境

- **OS**: Windows 11
- **Python**: 3.11以上
- **Tesseract OCR**: `C:\Shinseikai\Tesseract-OCR\tesseract.exe`（別途インストール必須）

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

アプリケーションが起動すると、500×700pxの固定サイズウィンドウが表示されます。

### 基本フロー

1. **画像取り込み** - デスクトップ上の検査画像をボタンで取り込む
2. **データ処理** - 取り込んだ画像からOCRで測定値を抽出しCSVに保存
3. **Excel出力** - CSVデータを指定Excelワークブックへ書き込む
4. **画像確認** - ビューアで取り込み画像をナビゲート
5. **システム管理** - バックアップ・リストアを実行

## 設定

設定ファイル: `utils/config.ini`

### 主要パスのデフォルト

```ini
[Paths]
tesseract_path = C:\Shinseikai\Tesseract-OCR\tesseract.exe
ICLimage_path  = C:\Shinseikai\ICLData\ICLimage
output_path    = C:\Shinseikai\ICLData
backup_path    = C:\Shinseikai\ICLData\backup
```

### ROI設定

ICLSIZE/Real各セクションで画像の測定領域（ROI）座標を正規化float値（0.0～1.0）で指定してください。詳細は`utils/config.ini`を参照。

## プロジェクト構成

```
ICLData/
├── main.py                          # エントリポイント・MainWindow
├── build.py                         # ビルドスクリプト
├── requirements.txt
├── app/
│   ├── __init__.py                  # バージョン定義
│   ├── main_window.py               # UI主要ウィンドウ
│   ├── backup_manager.py            # バックアップ処理
│   └── styles.py                    # ボタンスタイル定数
├── service/
│   ├── base_extractor.py            # 測定値抽出の基底クラス
│   ├── ICLSIZE_data_extractor.py   # ICLSIZE測定値抽出
│   ├── Real_data_extractor.py      # Real測定値抽出
│   ├── csv_data_importer.py        # CSV→Excel出力
│   ├── ImageViewer.py              # 画像ビューア
│   └── image_management_service.py # 画像の移動とバックアップ
├── utils/
│   ├── config.ini                   # 設定ファイル
│   ├── config_manager.py            # 設定管理（UTF-8/cp932対応）
│   ├── constants.py                 # JPEG拡張子・フォルダ設定定数
│   └── log_rotation.py              # ログローテーション管理
├── scripts/
│   └── version_manager.py           # バージョン管理
├── tests/                           # ユニットテスト
├── assets/
│   └── ICLData.ico
└── docs/
    ├── CHANGELOG.md
    └── LICENSE
```

## データ抽出パイプライン

1. 画像は`C:\Shinseikai\ICLData\ICLimage\{Right|Left}\{ICLSIZE|Real}\`に保存
2. ファイルはリネーム: `{親フォルダ}_{子フォルダ}_{元ファイル名}.jpg`
3. 各extractorが以下の処理を実施
   - config.iniから正規化座標のROIを切り出し
   - 2倍に拡大
   - グレースケール変換
   - Otsu二値化
   - Tesseract OCRで測定値を抽出
4. 結果をCSV経由でExcelに書き込み

## 開発

### テスト実行

```bash
# 基本テスト
pytest tests/

# カバレッジ付き
pytest tests/ --cov=app,service,utils
```

### 型チェック

```bash
pyright
```

### ビルド

```bash
python build.py
```

PyInstallerで`dist/ICLData.exe`を生成します。

## トラブルシューティング

### Tesseract OCRが見つからない

`utils/config.ini`の`tesseract_path`がTesseractのインストール先を正しく指しているか確認してください。

### 画像が取り込まれない

- デスクトップに検査画像が存在するか確認
- 画像形式がJPGであるか確認
- フォルダ`C:\Shinseikai\ICLData\ICLimage\{Right|Left}\{ICLSIZE|Real}\`が存在し、書き込み権限があるか確認

### OCR結果が不正確

- 元の検査画像のコントラストと解像度を確認
- ROI座標が画像サイズに合致しているか再確認
- デバッグ用スクリプトで座標を視覚的に検証してください

### Excelへの書き込みに失敗

- `IPCL検査データ注文書.xlsm`がロックされていないか確認
- ファイルが正しいパスに存在するか確認（utils/config.iniの`output_path`参照）

## バージョン情報

- **現在のバージョン**: 1.0.2
- **最終更新日**: 2026年3月29日

## ライセンス

このプロジェクトのライセンス情報については、[LICENSE](docs/LICENSE)を参照してください。

## 更新履歴

更新履歴は[CHANGELOG.md](docs/CHANGELOG.md)を参照してください。

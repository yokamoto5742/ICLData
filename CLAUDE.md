# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## House Rules:
- 文章ではなくパッチの差分を返す。
- コードの変更範囲は最小限に抑える。
- コードの修正は直接適用する。
- Pythonのコーディング規約はPEP8に従います。
- KISSの原則に従い、できるだけシンプルなコードにします。
- 可読性を優先します。一度読んだだけで理解できるコードが最高のコードです。
- Pythonのコードのimport文は以下の適切な順序に並べ替えてください。
標準ライブラリ
サードパーティライブラリ
カスタムモジュール 
それぞれアルファベット順に並べます。importが先でfromは後です。

## クリーンコードガイドライン
- 関数のサイズ：関数は50行以下に抑えることを目標にしてください。関数の処理が多すぎる場合は、より小さな関数に分割してください。
- 単一責任：各関数とモジュールには明確な目的が1つあるようにします。無関係なロジックをまとめないでください。
- 命名：説明的な名前を使用してください。`tmp` 、`data`、`handleStuff`のような一般的な名前は避けてください。例えば、`doCalc`よりも`calculateInvoiceTotal` の方が適しています。
- DRY原則：コードを重複させないでください。類似のロジックが2箇所に存在する場合は、共有関数にリファクタリングしてください。それぞれに独自の実装が必要な場合はその理由を明確にしてください。
- コメント:分かりにくいロジックについては説明を加えます。説明不要のコードには過剰なコメントはつけないでください。
- コメントとdocstringは必要最小限に日本語で記述します。
- このアプリのUI画面で表示するメッセージはすべて日本語にします。

## Project Overview

ICLData is a PyQt6 desktop application for processing ophthalmic examination (ICL: Implantable Collamer Lens) image data. It extracts measurement values from eye exam images using OCR and exports them to Excel order forms.

## Commands

```bash
# Run the application
python main.py

# Run tests
pytest tests/

# Run tests with coverage
pytest tests/ --cov=app,service,utils

# Type checking
pyright

# Build Windows executable
python build.py
```

## Architecture

### Entry Point

`main.py` contains the entire `MainWindow` class (~600 lines) — a fixed 500×700px PyQt6 QMainWindow with 5 functional sections: image import, file management, data processing, image viewing, and system management (backup/restore).

### Data Extraction Pipeline

1. Images are imported from Desktop to `C:\Shinseikai\ICLData\ICLimage\{Right|Left}\{ICLSIZE|Real}\` during import
2. Files are renamed with prefix `{ParentFolder}_{ChildFolder}_originalname.jpg` to enable reverse operations
3. `service/ICLSIZE_data_extractor.py` and `service/Real_data_extractor.py` each:
   - Crop a specific ROI (normalized coordinates from `config.ini`)
   - Enlarge 2× → grayscale → Otsu threshold → pytesseract OCR
   - Return a dict of measurements (CCT, WTW, ACW, CLR, ATA, ACD for ICLSIZE; Ks, Kf, CYL, Axis, AvgK, AA, ACCP for Real)
4. `service/csv_data_importer.py` reads the output CSVs and writes right/left eye data into a specific Excel workbook (`IPCL検査データ注文書.xlsm`)

### Configuration

`utils/config_manager.py` (ConfigManager) lazy-loads `utils/config.ini`, handling both UTF-8 and cp932 (Shift-JIS) encoding. It supports both source and PyInstaller frozen environments. ROI coordinates are stored as normalized floats in `[ICLSIZE_Measurements]` and `[Real_Measurements]` sections; all file system paths under `[Paths]`.

### Key Paths (config.ini defaults)

- Tesseract OCR: `C:\Shinseikai\Tesseract-OCR\tesseract.exe`
- Image root: `C:\Shinseikai\ICLData\ICLimage\`
- Output Excel: `C:\Shinseikai\ICLData\` (`.xlsm` file)

### Image Viewer

`service/ImageViewer.py` is a separate `QMainWindow` launched from the main window. It browses JPG images in a directory with Previous/Next buttons and arrow-key navigation.

## Testing

Tests in `tests/` use pytest with mocking. Key test files map to modules: `test_service_ocr.py` → OCR extraction, `test_service_file.py` → file operations, `test_main.py` → version/window initialization.

## Build

`build.py` calls `scripts/version_manager.py` to auto-increment the version in `app/__init__.py`, then runs PyInstaller bundling `utils/config.ini` as embedded data and `assets/ICLData.ico` as the app icon.

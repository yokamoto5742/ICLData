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

## Commands

```bash
# Run application
python main.py

# Run tests
pytest tests/

# Run tests with coverage
pytest tests/ --cov=app,service,utils

# Run single test file
pytest tests/test_backup_manager.py

# Type checking
pyright

# Build executable (PyInstaller → dist/ICLData.exe)
python build.py
```

## Architecture

PyQt6 desktop app for extracting OCR measurements from ophthalmic images and writing to Excel.

**Entry point**: `main.py` → `app/main_window.py` (`MainWindow`)

**Layer structure**:
- `app/` — UI layer: `MainWindow` orchestrates all UI sections; `BackupManager` handles backup/restore; `styles.py` centralizes button style constants
- `service/` — Business logic: extractors inherit from the shared utilities in `base_extractor.py` (image preprocessing pipeline); `csv_data_importer.py` writes CSV data to the Excel `.xlsm` file; `ImageViewer.py` provides the image navigation widget
- `utils/` — Infrastructure: `ConfigManager` reads `config.ini` (UTF-8 with cp932 fallback for Japanese Windows systems)

**OCR pipeline** (in `base_extractor.py` → `ICLSIZE_data_extractor.py` / `Real_data_extractor.py`):
1. Crop ROI from image using normalized float coordinates from `config.ini`
2. 2× resize (cubic interpolation)
3. Grayscale → Otsu binarization
4. Tesseract OCR

**Config**: `utils/config.ini` — defines Tesseract path, image/output/backup directories, and per-measurement ROI coordinates. In PyInstaller builds, `config.ini` is bundled alongside the exe and located via `sys._MEIPASS`.

**Image storage convention**: `C:\Shinseikai\ICLData\ICLimage\{Right|Left}\{ICLSIZE|Real}\` — files are renamed `{parent}_{child}_{original}.jpg` on import.

**Two extractor types**:
- `ICLSIZE`: extracts CCT, WTW, ACW, CLR, ATA, ACD
- `Real`: extracts Ks, Kf, CYL, Axis, AvgK, AA, ACCP

## Key constraints

- Windows 11 only; Tesseract must be installed at the path in `config.ini` (default: `C:\Shinseikai\Tesseract-OCR\tesseract.exe`)
- Fixed window size: 500×700px
- Target Excel file: `IPCL検査データ注文書.xlsm`
- Python 3.11+

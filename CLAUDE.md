# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 概要

眼科検査装置の画面を保存した JPEG を Tesseract で OCR し、CSV を経由して ICL/IPCL レンズの Excel 注文書に転記する Windows 用 PyQt6 デスクトップアプリ。

1. `service/image_management_service.py`: デスクトップにある、ファイル名が数字のみの JPEG を `{Right|Left}/{Real|ICLSIZE}` フォルダへ移動する
2. `service/extraction_service.py`: `real_data_extractor` と `iclsize_data_extractor` で OCR し、`output_path` に `Real_data.csv` と `ICLSIZE_data.csv` を書き出す
3. `service/csv_data_importer.py`: CSV を `IPCL検査データ注文書.xlsm` に転記し、`~/Downloads` に別名で保存して Excel で開く

## コマンド

- 起動: `uv run python main.py`
- ビルド: `uv run python build.py`。PyInstaller が失敗すると例外で止まる。

## 依存関係とバージョン

- 依存関係は `pyproject.toml` と `uv.lock` 。
- バージョンを上げるときは次の4か所をそろえる。同期スクリプトはない。
  - `app/__init__.py` の `__version__`（ウィンドウタイトルに表示される）
  - `pyproject.toml`
  - `uv.lock`（`uv lock` で更新する）
  - `docs/CHANGELOG.md`

## モジュール間の暗黙の契約

- **CSV の列順 = Excel の列**: `csv_data_importer.py` は列名ではなく位置で転記する（ICLSIZE は先頭9列、Real は先頭11列）。抽出側の `MEASURE_KEYS` や `COMMON_COLUMNS` の順序を変えると注文書の列がずれる。
- **Excel の行数**: シート `転記データ` の開始行は固定で、片眼あたり ICLSIZE は9行、Real は4行まで。Real は各眼の最後に `採用値` の行が付くため、画像は片眼3枚まで。上限を超えると切り捨てずに `ValueError` を出し、注文書を作らない。
- **Real の値は OCR の行順で割り当てる**: `Ks, Kf, CYL, AvgK, AA, ACCP` の順。1行読み落とすと以降の値がすべてずれる。6行そろわないときは警告をログに出す。Axis は別の ROI から読む。
- **CYL の符号**: 画面上は正の値だが、負の値にして格納する。
- **検査日は画像ファイルの更新日時**: 画像をコピー・移動する処理では更新日時を保持する（`shutil.copy2` など）。
- **抽出エラーは画面に出ない**: 例外は `エラー` キーに入るが、CSV には出力されない。調査時はログを見る。

## 設定（`utils/config.ini`）

- exe では同梱された `config.ini` を読む（`sys._MEIPASS`）。`utils/config.ini` の変更は再ビルドするまで exe に反映されない。
- ROI 座標は画像の幅・高さに対する比率（0〜1）で、装置の画面レイアウトが固定であることを前提とする。
- `[Real_Measurements]` は x1〜y2 が測定値、x3〜y4 が Axis の領域。ICLSIZE の項目を追加するときは `[ICLSIZE_<項目名>]` セクションも必要。
- バックアップ先は `output_path/backup` で固定。

## 変更しない仕様

次の動作は意図したものなので、不具合として修正しない。

- バックアップは1世代のみで、実行時に以前のバックアップをすべて削除してから作成する。
- 終了時の確認で「はい」を選ぶと、バックアップ後に元画像も削除する。
- 画像の削除時（「検査画像削除」と終了時の「はい」）は抽出済みの CSV も削除する。注文書を作り直せるよう、転記後には削除しない。

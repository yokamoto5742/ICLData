# ICLData ユニットテスト戦略書

## 1. コード構造の分析結果

### 1.1 アーキテクチャ概要

| レイヤー | モジュール | 行数 | 責務 |
|----------|-----------|------|------|
| エントリポイント | `main.py` | 16 | アプリケーション起動 |
| UI層 | `app/main_window.py` | 377 | メインウィンドウ・イベント処理・サービス呼び出し |
| UI層 | `app/styles.py` | 58 | ボタンスタイル定数 |
| UI層 | `app/backup_manager.py` | 97 | バックアップ・復元操作 |
| サービス層 | `service/base_extractor.py` | 66 | OCR共通処理（前処理・ディレクトリ処理） |
| サービス層 | `service/Real_data_extractor.py` | 247 | 角膜屈折データ抽出（7測定値） |
| サービス層 | `service/ICLSIZE_data_extractor.py` | 196 | 前房データ抽出（6測定値） |
| サービス層 | `service/ImageViewer.py` | 175 | 画像閲覧ウィンドウ |
| サービス層 | `service/csv_data_importer.py` | 66 | CSV→Excelテンプレート書き込み |
| ユーティリティ | `utils/config_manager.py` | 62 | 設定ファイル管理 |
| ビルド | `scripts/version_manager.py` | 86 | バージョン・日付管理 |

**合計: 約1,769行（ソースコードのみ）**

### 1.2 依存関係グラフ

```
main.py
  └── app/main_window.py (MainWindow)
        ├── app/backup_manager.py (BackupManager)
        ├── app/styles.py (4スタイル定数)
        ├── service/Real_data_extractor.py → service/base_extractor.py
        ├── service/ICLSIZE_data_extractor.py → service/base_extractor.py
        ├── service/csv_data_importer.py
        ├── service/ImageViewer.py
        └── utils/config_manager.py ← 全モジュールが依存
```

**結合度の評価:**
- `ConfigManager`は全モジュールの共通依存（高結合だが設定管理として適切）
- `base_extractor.py`はReal/ICLSIZEの共通基盤（DRY原則に準拠）
- `main_window.py`はオーケストレーション層として全サービスを統合（ファサードパターン）
- 循環依存なし

### 1.3 エラーハンドリング実装状況

| パターン | 使用箇所 | 方式 |
|----------|---------|------|
| Try-Catch + QMessageBox | `main_window.py`, `backup_manager.py` | ユーザー通知型 |
| Try-Catch + logging | `Real_data_extractor.py`, `ICLSIZE_data_extractor.py` | ログ記録＋部分データ返却 |
| 事前バリデーション | 全モジュール | ファイル存在確認・画像読み込み検証 |
| エンコーディングフォールバック | `config_manager.py` | UTF-8 → cp932 → OSError |

**捕捉される例外:** `FileNotFoundError`, `PermissionError`, `OSError`, `shutil.Error`, `ValueError`, `UnicodeDecodeError`

### 1.4 既存テストの現状

| テストファイル | テスト数 | カバー対象 | 品質評価 |
|---------------|---------|-----------|---------|
| `test_main.py` | 4 | バージョン形式・エントリポイント | 低 |
| `test_app_window.py` | 7 | バージョン・ConfigManager・プレフィックス生成 | 低〜中 |
| `test_app_screen_capture.py` | 6 | ImageViewerナビゲーション・画像読込 | 中 |
| `test_service_file.py` | 5 | csv_data_importer | 中 |
| `test_service_ocr.py` | 8 | ICLSIZE前処理・抽出・ディレクトリ処理 | 低〜中 |
| `test_service_text.py` | 9 | テキスト正規化・数値パース・出力 | 中 |

**既存テスト合計: 39テスト**

**主要なギャップ:**
- `Real_data_extractor.py`のテストが存在しない
- `backup_manager.py`のテストが存在しない
- OCRパイプラインの統合テストがない
- `main_window.py`のイベントハンドラテストがほぼ皆無
- 異常系・境界値テストが不足

---

## 2. 優先度別テスト対象一覧

### 2.1 【最優先（P0）- 必須テスト】カバレッジ目標: 100%

#### P0-1: `service/ICLSIZE_data_extractor.py` — OCRデータ抽出（前房測定）

| 関数 | 行数 | 優先度理由 | テスト方針 |
|------|------|-----------|-----------|
| `normalize_ocr_text(text)` | 6 | OCR出力の正規化。ハイフン誤認がデータ破損に直結 | 正常系: 各ハイフン文字種の変換確認。異常系: 空文字、ASCII外文字、混合文字列 |
| `parse_measurement_value(clean_text)` | 8 | 測定値パース。数値変換の正確性が注文書の品質に直結 | 正常系: 正数・負数・小数。境界値: 0, 極大値, 極小値。異常系: 空文字、非数値、複数ドット |
| `extract_measurements(image_path, eye_side, config)` | 42 | コアビジネスロジック。6測定値(CCT,WTW,ACW,CLR,ATA,ACD)の抽出精度が医療データの正確性に直結 | 正常系: 有効画像での6値抽出。異常系: 存在しないファイル、読込失敗画像、OCR空結果。境界値: 極小画像、ROI範囲外座標 |
| `create_separated_dataframe(right, left)` | 40 | 右眼・左眼データの統合。データ構造の整合性がExcel出力に影響 | 正常系: 両眼データの統合確認。異常系: 片眼のみ空、両眼空、カラム不一致 |
| `main()` | 40 | パイプライン全体のオーケストレーション。CSV出力の正確性 | 正常系: ディレクトリ処理→CSV出力。異常系: 空ディレクトリ、出力先不在 |

**既存テストからの追加が必要なケース:**
- OCR結果のパース処理（`pytesseract`のモック使用）
- 6測定値それぞれのROI抽出と値取得
- 右眼('R')のテスト（既存は左眼'L'のみ）
- 検査日（タイムスタンプ）の正確な取得

#### P0-2: `service/Real_data_extractor.py` — OCRデータ抽出（角膜屈折）

| 関数 | 行数 | 優先度理由 | テスト方針 |
|------|------|-----------|-----------|
| `extract_measurement_region(image, config)` | 28 | 2つのROI領域抽出。座標計算の正確性が測定値に直結 | 正常系: 有効画像から2ROI取得。境界値: 画像サイズ境界のROI。異常系: config未設定セクション |
| `extract_measurements(image_path, eye_side, config)` | 58 | 7測定値(Ks,Kf,CYL,Axis,AvgK,AA,ACCP)の抽出。CYL符号反転ロジックが重要 | 正常系: 全7値の正常抽出。**特に重要: CYL≠0時のAxis設定、CYL=0時のAxis空白ロジック**。異常系: OCR誤認パターン |
| `select_representative_row(df)` | 21 | 代表値（採用値）の選定。AvgKの中央値に基づく行選択が臨床判断に影響 | 正常系: 奇数行・偶数行の中央値選定。境界値: 1行のみ、全行同値。異常系: 空DataFrame、AvgKカラム欠損 |
| `create_separated_dataframe(right, left)` | 50 | 右眼・左眼データの統合＋採用値行の付加。注文書のデータソース | 正常系: 両眼データ統合＋採用値行追加。異常系: 片眼データのみ |
| `main()` | 34 | パイプライン全体 | ICLSIZE_data_extractorと同様 |

**テストが存在しないため、全関数の新規作成が必要**

#### P0-3: `service/base_extractor.py` — 共通OCR処理基盤

| 関数 | 行数 | 優先度理由 | テスト方針 |
|------|------|-----------|-----------|
| `preprocess_image(roi)` | 8 | 画像前処理。2倍拡大→グレースケール→大津二値化。OCR精度の基盤 | 正常系: BGR画像の前処理確認。境界値: 1×1画像、極大画像。異常系: グレースケール入力、空配列 |
| `process_directory(directory_path, eye_side, config, extract_fn, units, measure_keys)` | 28 | ディレクトリ走査の共通ロジック。ファイル処理の網羅性 | 正常系: 複数JPEG処理。異常系: 存在しないディレクトリ、空ディレクトリ、非JPEG混在。境界値: 1ファイルのみ |

**既存テストの拡充が必要:**
- `preprocess_image`: 出力が二値画像であること、サイズ2倍の検証は既存あり。入力バリエーションの追加が必要
- `process_directory`: 空ディレクトリ/存在しないディレクトリは既存あり。正常系の追加が必要

#### P0-4: `service/csv_data_importer.py` — Excel注文書生成

| 関数 | 行数 | 優先度理由 | テスト方針 |
|------|------|-----------|-----------|
| `write_data_to_worksheet(df, ws, eye_type, start_row, num_rows, num_cols)` | 8 | データ書込。行・列マッピングの正確性が注文書に直結 | 正常系: 行数・列数の正確な書込。異常系: データ行不足、列数不一致。境界値: 0行データ、最大行データ |
| `import_data()` | 38 | Excel生成パイプライン全体。テンプレート読込→データ書込→ファイル保存 | 正常系: CSV→Excel変換の完全な流れ。異常系: テンプレート不在、CSV不在、書込権限なし |

**既存テストの拡充が必要:**
- 行マッピング（Right: 2-11行, Left: 11-20行など）の正確性テスト
- 複数行データの書込テスト
- 保存ファイル名のタイムスタンプ形式テスト

#### P0-5: `utils/config_manager.py` — 設定管理

| メソッド | 行数 | 優先度理由 | テスト方針 |
|---------|------|-----------|-----------|
| `load_config()` | 12 | 設定ファイルの読込。全モジュールの動作基盤 | 正常系: UTF-8読込。異常系: ファイル不在(FileNotFoundError)、文字化けファイル。境界値: 空ファイル |
| `get_path(key)` | 2 | パス取得。ファイルシステム操作の正確性に影響 | 正常系: 既存キーの取得。異常系: 存在しないキー |
| `get_tesseract_path()` | 3 | Tesseractパス取得。OCRが動作するかどうかに直結 | 正常系: 設定済みパス。異常系: 未設定時のフォールバック |
| `set_tesseract_path(path)` | 8 | パス設定＋バリデーション | 正常系: 有効なパス設定。異常系: 存在しないパス(FileNotFoundError) |

#### P0-6: `app/backup_manager.py` — バックアップ・復元

| メソッド | 行数 | 優先度理由 | テスト方針 |
|---------|------|-----------|-----------|
| `_backup_images(source, dest, delete_source)` | 14 | 画像ファイルのコピー・削除。データ損失リスクが最も高い処理 | 正常系: コピー＋元ファイル保持/削除。異常系: 権限エラー、ディスク容量不足。境界値: 0ファイル、大量ファイル |
| `perform_backup(delete_source)` | 22 | 4フォルダのバックアップ統合。全画像の安全性に関わる | 正常系: 4フォルダのバックアップ成功。異常系: 一部フォルダ欠損、途中エラー |
| `restore_from_backup()` | 23 | バックアップからの復元。復元の完全性がデータ回復に直結 | 正常系: 全フォルダ復元。異常系: バックアップ不在、部分的バックアップ |

**テストが存在しないため、全メソッドの新規作成が必要**

---

### 2.2 【高優先度（P1）- 推奨テスト】カバレッジ目標: 90%以上

#### P1-1: `app/main_window.py` — メインウィンドウ

| メソッド | 優先度理由 | テスト方針 |
|---------|-----------|-----------|
| `import_images(folder_type)` | ファイル移動＋リネーム。ユーザー操作の起点 | 正常系: デスクトップからの画像移動＋プレフィックス付きリネーム。異常系: デスクトップに画像なし、移動先不在 |
| `return_to_desktop()` | ファイル逆移動。プレフィックス除去ロジック | 正常系: プレフィックス除去＋デスクトップへの移動。異常系: プレフィックスなしファイル |
| `extract_data()` | データ抽出のオーケストレーション | 正常系: Real＋ICLSIZE抽出の順次実行。異常系: 抽出エラー時のユーザー通知 |
| `generate_order_form()` | 注文書生成のトリガー | 正常系: import_data()呼び出し成功。異常系: 生成失敗時のエラー表示 |
| `delete_images()` | 画像削除（バックアップ付き） | 正常系: 確認ダイアログ→バックアップ→削除。異常系: ユーザーキャンセル |
| `connect_signals()` | シグナル・スロット接続 | 全ボタンのクリックシグナルが正しいハンドラに接続されていることの確認 |

#### P1-2: `service/ImageViewer.py` — 画像ビューア

| メソッド | 優先度理由 | テスト方針 |
|---------|-----------|-----------|
| `load_images(path)` | 画像リスト構築。ユーザーが確認する画像の網羅性 | 正常系: JPG/JPEGファイルのリスト取得。異常系: 存在しないパス、権限エラー |
| `show_image(index)` | 画像表示。QImageReaderの使用 | 正常系: 有効インデックスでの表示。境界値: 最初・最後のインデックス。異常系: 破損画像 |
| `show_next_image()` / `show_previous_image()` | ナビゲーション | 正常系: インデックス増減。境界値: 先頭/末尾での動作 |
| `update_image_display()` | リサイズ時の画像表示更新 | 正常系: ウィンドウサイズに合わせたスケーリング |

#### P1-3: `scripts/version_manager.py` — バージョン管理

| 関数 | 優先度理由 | テスト方針 |
|------|-----------|-----------|
| `get_current_version()` | ビルドプロセスの入力値。パース失敗はビルド停止に直結 | 正常系: x.y.z形式のパース。異常系: 形式不正、ファイル不在 |
| `increment_version(version_str)` | バージョン番号の自動増分 | 正常系: 1.0.0→1.0.1。境界値: x.y.99→x.y.100, 0.0.0 |
| `update_version()` | ファイル書き換え。ビルド成果物のバージョン一貫性 | 正常系: バージョン＋日付の更新。異常系: 書込権限なし |

---

### 2.3 【中優先度（P2）- 可能であれば実施】カバレッジ目標: 80%以上

#### P2-1: `app/main_window.py` — UI構築メソッド

| メソッド | 優先度理由 | テスト方針 |
|---------|-----------|-----------|
| `init_ui()` | UI初期化。ウィジェット構成の正確性 | ウィンドウサイズ、タイトル、セクション数の確認 |
| `_create_*_section()` (5メソッド) | セクションごとのウィジェット構築 | 各セクションのボタン数・ラベル内容の確認 |
| `open_image_folder()` | エクスプローラ起動 | subprocess呼び出しの引数確認 |
| `view_images(folder_type)` | ImageViewer起動 | ImageViewerインスタンス生成＋load_images呼び出し確認 |
| `close_application()` | 終了処理 | 確認ダイアログ→バックアップ提案→終了の流れ |

#### P2-2: `service/base_extractor.py`

| 関数 | 優先度理由 | テスト方針 |
|------|-----------|-----------|
| `print_measurements(measurements, units)` | デバッグ出力。出力形式の確認 | 正常系: 全測定値出力。異常系: None値含むデータ |

#### P2-3: `utils/config_manager.py` — 補助メソッド

| メソッド | 優先度理由 | テスト方針 |
|---------|-----------|-----------|
| `save_config()` | 設定保存 | 正常系: UTF-8書込確認。異常系: 書込権限なし |
| `_ensure_section(section)` | セクション存在保証 | 正常系: 新規作成・既存時スキップ |

---

### 2.4 【低優先度（P3）- テスト不要またはオプション】

| 対象 | テスト不要の理由 |
|------|----------------|
| `app/__init__.py` | 定数定義のみ（`__version__`, `__date__`）。既存テストで形式チェック済み |
| `app/styles.py` | CSS文字列定数のみ。ビジネスロジックなし。視覚的テストはE2Eの範疇 |
| `main.py` | QApplication起動のみ（3行）。PyQt6フレームワークの薄いラッパー |
| `build.py` | PyInstallerコマンド実行のみ。ビルドパイプラインで検証される |
| `scripts/coordinate_extraction.py` | 開発者用インタラクティブツール。cv2.selectROI()はGUI操作が必要 |
| `scripts/project_structure.py` | 開発ユーティリティ。本番アプリケーションに影響しない |
| `scripts/testcode_structure.py` | 開発ユーティリティ。本番アプリケーションに影響しない |
| `service/ImageViewer.read_config()` | ConfigManagerの薄いラッパー（config.getint呼び出しのみ） |

---

## 3. テスト設計の詳細方針

### 3.1 モック戦略

| 外部依存 | モック方式 | 理由 |
|---------|-----------|------|
| `pytesseract.image_to_string()` | `unittest.mock.patch` | 外部バイナリ（Tesseract-OCR）への依存を排除 |
| `cv2.imread()` | `unittest.mock.patch` + `numpy`テスト配列 | 実画像ファイル不要。固定サイズのnumpy配列で代替 |
| `openpyxl.load_workbook()` | `unittest.mock.MagicMock` | Excelテンプレートファイル不要 |
| `subprocess.Popen()` | `unittest.mock.patch` | Excel/Explorer起動を抑制 |
| `shutil.copy2()` / `shutil.move()` | `unittest.mock.patch` または `tmp_path` | ファイルシステム操作の安全なテスト |
| `QMessageBox` | `unittest.mock.patch` | GUIダイアログ表示を抑制 |
| `QApplication` | `pytest-qt`のqtbotフィクスチャ、またはモック | イベントループ不要なテストではモック |
| `ConfigManager` | カスタムフィクスチャ | テスト用config.iniをtmp_pathに生成して使用 |

### 3.2 フィクスチャ設計

```
conftest.py (テスト共通)
├── mock_config_manager    — テスト用ConfigManagerインスタンス（tmp_path内config.ini使用）
├── sample_bgr_image       — 100×100 BGR numpy配列（cv2.imread()の代替）
├── sample_grayscale_image — 100×100 グレースケールnumpy配列
├── sample_iclsize_df      — ICLSIZE測定値のサンプルDataFrame
├── sample_real_df         — Real測定値のサンプルDataFrame
├── tmp_image_dirs         — tmp_path内に4フォルダ構造(Right/Left × Real/ICLSIZE)を構築
└── mock_tesseract_output  — pytesseractの固定出力文字列
```

### 3.3 テストファイル構成（推奨）

```
tests/
├── conftest.py                          — 共通フィクスチャ
├── test_main.py                         — エントリポイント（既存・拡充不要）
├── test_config_manager.py               — ConfigManager [P0]（既存テストから分離・拡充）
├── test_base_extractor.py               — base_extractor [P0]（既存test_service_ocr.pyから分離）
├── test_iclsize_data_extractor.py       — ICLSIZEデータ抽出 [P0]（大幅拡充）
├── test_real_data_extractor.py          — Realデータ抽出 [P0]（新規作成）
├── test_csv_data_importer.py            — CSV→Excel変換 [P0]（既存test_service_file.pyから分離）
├── test_backup_manager.py               — バックアップ管理 [P0]（新規作成）
├── test_main_window.py                  — メインウィンドウ [P1]（既存test_app_window.pyから拡充）
├── test_image_viewer.py                 — 画像ビューア [P1]（既存test_app_screen_capture.pyから拡充）
├── test_version_manager.py              — バージョン管理 [P1]（新規作成）
└── test_text_normalization.py           — テキスト正規化 [P0]（既存test_service_text.pyから分離）
```

### 3.4 重要なテストシナリオ

#### シナリオA: OCR測定値パース精度（P0）

Real_data_extractorの`extract_measurements()`において、CYLの符号反転ロジックは臨床データの正確性に直結する。

```
テストケース:
1. CYL > 0 の場合 → 符号反転して負値として記録、Axisに値を設定
2. CYL = 0 の場合 → CYL = 0、Axis = "" (空文字)
3. CYL < 0 の場合 → そのまま記録、Axisに値を設定
4. OCRがCYLを認識できない場合 → None として記録
```

#### シナリオB: 採用値（代表値）選定ロジック（P0）

`select_representative_row()`はAvgKの中央値に最も近い行を代表値として選定する。

```
テストケース:
1. 3行データ → 中央値の行を選定
2. 2行データ → 中央値に近い方を選定
3. 1行データ → その行を選定
4. 全行同値 → 先頭行を選定
5. 空DataFrame → 空DataFrameを返却
```

#### シナリオC: バックアップ→削除→復元の整合性（P0）

```
テストケース:
1. バックアップ（delete_source=False） → 元ファイル保持＋バックアップ存在
2. バックアップ（delete_source=True） → 元ファイル削除＋バックアップ存在
3. 復元 → バックアップから元フォルダへコピー
4. 削除→復元 → 削除前と同じファイルが復元されること
5. バックアップ不在での復元 → エラー処理の確認
```

#### シナリオD: ファイルリネーム規則（P1）

`import_images()`でのプレフィックス付与と`return_to_desktop()`でのプレフィックス除去の対称性。

```
テストケース:
1. "12345.jpg" → "Right_Real_12345.jpg"（インポート）
2. "Right_Real_12345.jpg" → "12345.jpg"（デスクトップ復帰）
3. 非数字ファイル名はスキップされること
4. 既存ファイルとの名前衝突時の動作
```

### 3.5 カバレッジ目標まとめ

| 優先度 | 対象モジュール | ライン目標 | ブランチ目標 | 推定テスト数 |
|--------|--------------|-----------|-------------|-------------|
| P0 | ICLSIZE_data_extractor | 100% | 100% | 20-25 |
| P0 | Real_data_extractor | 100% | 100% | 25-30 |
| P0 | base_extractor | 100% | 100% | 8-10 |
| P0 | csv_data_importer | 100% | 100% | 10-12 |
| P0 | config_manager | 100% | 100% | 10-12 |
| P0 | backup_manager | 100% | 100% | 12-15 |
| P1 | main_window | 90% | 85% | 15-20 |
| P1 | ImageViewer | 90% | 85% | 8-10 |
| P1 | version_manager | 90% | 85% | 8-10 |
| P2 | 上記以外 | 80% | 75% | 5-8 |
| **合計** | | | | **121-152** |

### 3.6 実行コマンド

```bash
# 全テスト実行
pytest tests/

# カバレッジ付き実行
pytest tests/ --cov=app,service,utils --cov-report=term-missing

# P0テストのみ実行（マーカー使用時）
pytest tests/ -m "p0"

# 特定モジュールのテスト
pytest tests/test_real_data_extractor.py -v
```

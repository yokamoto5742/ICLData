# Changelog

このプロジェクトのすべての重要な変更は、このファイルに記録されます。

このファイルのフォーマットは [Keep a Changelog](https://keepachangelog.com/ja/1.1.0/) に基づいており、バージョニングは [Semantic Versioning](https://semver.org/lang/ja/) に従います。

## [1.1.1] - 2026-12-15

### 修正

- **service/extraction_service.py**: 「計算用ファイル作成」で、エクスプローラーで前処理画像のフォルダを開いているときなどに、「[WinError 5] アクセスが拒否されました」で抽出が失敗する問題を修正した。フォルダごと削除して作り直すのをやめ、フォルダは残して中の JPEG だけを削除するようにした

## [1.1.0] - 2026-12-14

### 変更

- **app/main_window.py**: 画像の削除時に、抽出済みの Real_data.csv と ICLSIZE_data.csv も削除するようにした。対象は「検査画像削除」と、終了時の確認で「はい」を選んだときである。次の患者で抽出を押し忘れても、前の患者のデータが注文書に転記されない。注文書を作り直せるよう、転記後には削除しない
- **app/main_window.py**: CSVをExcelで開いているなどで削除できない場合は、エラーを表示し、画像も削除しないようにした。終了時ならアプリも終了しない

## [1.0.12] - 2026-12-14

### 変更

- **service**: モジュール名を PEP 8 に合わせて小文字に統一した。Real_data_extractor は real_data_extractor、ICLSIZE_data_extractor は iclsize_data_extractor、ImageViewer は image_viewer になった。アプリの動作は変わらない

## [1.0.11] - 2026-12-14

### 変更

- 各モジュール: 不足していた型ヒントを補った。動作は変わらない
- 開発用の依存関係から pytest-cov を削除した

### 修正

- **build.py**: PyInstaller が失敗したときに成功メッセージを出さず、エラーで止まるようにした

## [1.0.10] - 2026-12-14

### 変更

- **backup_manager**, **app/main_window.py**: バックアップや復元で失敗したファイルを、1枚ごとではなく最後に1つの警告へまとめて表示するようにした。一部のファイルが失敗しても残りの処理を続ける点は変わらない
- **app/main_window.py**: 終了時のバックアップ自体に失敗した場合は、エラーを表示してアプリを終了しないようにした。以前はエラー表示の後に終了していた
- **utils/image_files.py**: フォルダ内のJPEGを列挙する重複した処理を共通関数にまとめた

### 修正

- **ImageViewer**: 画像をファイル名順に表示するようにした。以前は .jpg の後に .jpeg が並んでいた

## [1.0.9] - 2026-12-14

### 変更

- **app/main_window.py**: 画像取り込みと検査画像表示の4つのボタンの作成を共通化し、重複していた例外の指定を整理した。画面の見た目と動作は変わらない

## [1.0.8] - 2026-12-14

### 変更

- **csv_data_importer**, **ImageViewer**: 注文書の作成と画像ビューアーの表示のたびに `config.ini` を読み直すのをやめ、起動時に読み込んだ設定を使うようにした。設定を変えたときはアプリの再起動が必要である
- **config_manager**: `config.ini` を cp932 で読み直す処理を削除した。`config.ini` は UTF-8 で保存する必要がある

## [1.0.7] - 2026-12-14

### 変更

- **Real_data_extractor**: 元データに採用値の行を付ける処理を片眼ごとの関数に整理し、左右の重複をなくした。CSVの内容と列順は変わらない

## [1.0.6] - 2026-12-14

### 変更

- **base_extractor**, **extraction_service**, **Real_data_extractor**, **ICLSIZE_data_extractor**: RealとICLSIZEで重複していた画像の読み込み、検査日の取得、領域の切り出し、CSVの書き出しを共通関数にまとめた。CSVの内容と列順は変わらない
- **Real_data_extractor**: Realの読み取り領域の座標を `config.ini` だけで管理するようにした。コード内の既定値はなくなったため、`[Real_Measurements]` の座標がないと、その画像の測定値は抽出できずログにエラーが残る

## [1.0.5] - 2026-12-14

### 変更

- **log_rotation**: ログ設定を簡素化した。保存日数を過ぎた古いログが、アプリの起動中にも自動で削除されるようになった。コンソールにログが二重に出力される問題もなくなった
- **log_rotation**: 過去のログのファイル名が `ICLData.log.2026-12-14` の形式に変わった。旧形式のファイルは自動では削除されないため、一度だけ手動で削除する必要がある

### 削除

- **config_manager**: どこからも呼ばれていない設定の保存機能を削除した
- **log_rotation**: どこからも呼ばれていないデバッグログ機能を削除した
- **base_extractor**: 測定値のコンソール出力を削除した
- **config.ini**: 使われていない `backup_path`、`debug_mode`、`project_name` を削除した。バックアップ先はこれまでどおり `output_path/backup` である

## [1.0.4] - 2026-12-14

### 変更

- **csv_data_importer**: CSVが2つともない場合や、転記行数の上限を超える場合は、注文書を作らず理由を画面に表示するようにした。上限はICLSIZEが片眼9行、Realが片眼4行である。注文書の作成に失敗したときも、原因を画面に表示するようにした
- **Real_data_extractor**: Realの測定値が1つも読めない場合や、6行そろわない場合に、警告をログに残すようにした

### 修正

- **extraction_service**: 片眼のReal画像すべてでAvgKを読めないと抽出が中断し、前回のICLSIZE_data.csvが残る不具合を修正した。古いCSVは処理開始前に2つとも削除する。採用値を決められない眼には、採用値の行を付けない
- **image_management_service**: 画像の取り込みとデスクトップへ戻す処理で、同名ファイルがあると警告なしで上書きされる不具合を修正した。1枚も移動せずエラーを表示する
- **app/main_window.py**: 抽出エラーの後も進捗ダイアログが残る不具合を修正した

## [1.0.3] - 2026-12-14

### 修正

- **Real_data_extractor**: Real画像でCYLが0のときに、CYLが -0.0 と出力され、本来空欄になるべきAxisにも値が入る不具合を修正した。CYLは0.0と出力され、Axisは空欄になる

## [1.0.2] - 2026-03-29

### 追加

- 定数管理ファイル `utils/constants.py` を新規作成し、プロジェクト全体の定数（JPEG拡張子、フォルダ設定など）を一元化

### 変更

- **base_extractor**: DataFrame生成時の型ヒントを追加し、コードの保守性を向上
- **Real_data_extractor**: データ結合ロジックを改善し、抽出精度を向上
- **log_rotation**: ログローテーション設定に型ヒントを追加
- **extraction_service**: 進行状況カウント機構を改善
- 定数ファイルの分離に伴い、重複コードを削除してコード品質を改善

### 修正

- **app/main_window.py**: UIテキストとエラーメッセージを修正
- **test_app_window**: `get_prefix_from_path` のインポート元を修正
- **test_main_window**: `ExtractionService` のインポート元を修正

### 削除

- `tests/scripts/test_version_manager.py` を削除

## [1.0.1] - 2026-03-27

### 追加

- ユニットテスト戦略書を追加
- バックアップ処理を管理するBackupManagerクラスを追加
- 包括的なユニットテストを追加：
  - `test_backup_manager.py` - バックアップ機能のテスト
  - `test_base_extractor.py` - データ抽出基盤クラスのテスト
  - `test_config_manager.py` - 設定マネージャーのテスト
  - `test_csv_data_importer.py` - CSV データ取り込み機能のテスト
  - `test_iclsize_data_extractor.py` - ICLサイズデータ抽出機能のテスト
  - `test_image_viewer.py` - 画像ビューアーのテスト
  - `test_main_window.py` - メインウィンドウのテスト
  - `test_real_data_extractor.py` - リアルデータ抽出機能のテスト
  - `test_version_manager.py` - バージョンマネージャーのテスト
  - `conftest.py` - pytest設定ファイル

### 変更

- UIのセクション構造とスタイルを改善
- UI要素のスタイル定義をstylesモジュールに分離してメインウィンドウの可読性を向上

## [1.0.0] - 2026-03-27
安定版初回リリース

### 追加

- **座標抽出機能**: `coordinate_extraction.py` スクリプトを新規作成し、画像からの自動座標抽出機能を追加
- **座標設定項目**: `config.ini` に ICLSIZE および Real 測定領域の座標設定項目を追加し、ROI抽出ロジックをカスタマイズ可能に
- **ユーザー入力クエリ生成**: ユーザー入力からクエリを生成する機能を実装
- **ICLSIZE測定領域拡張**: ICLSIZE測定領域の抽出ロジックを拡張し、より正確な測定値取得に対応

### 変更

- **画像パスとROI抽出ロジック修正**: 画像パスの処理とROI抽出ロジックを改善し、信頼性を向上
- **型ヒント追加**: `service/Real_data_extractor.py` に型ヒントと型キャストを追加し、コード品質を向上
- **CSVインポート処理改善**: `service/csv_data_importer.py` のCSVインポート処理を改善
- **列範囲修正**: A22-A29の列範囲を修正し、正確なExcelエクスポート対応
- **中央値選択ロジック改善**: `service/Real_data_extractor.py` の中央値選択ロジックを改善

### 修正

- **config.ini の設定値**: ICLSIZE_Measurements セクションの値を修正し、測定精度を向上
- **インポート文の整理**: プロジェクト全体のインポート構造を整理し、サービスモジュール参照を統一

[1.0.0]: https://github.com/yokam/ICLData/releases/tag/1.0.0

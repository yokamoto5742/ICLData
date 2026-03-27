# Changelog

このプロジェクトのすべての重要な変更は、このファイルに記録されます。

このファイルのフォーマットは [Keep a Changelog](https://keepachangelog.com/ja/1.1.0/) に基づいており、バージョニングは [Semantic Versioning](https://semver.org/lang/ja/) に従います。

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

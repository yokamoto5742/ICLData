# コードレビュー: ICLData

## 優先度1: コードの重複（DRY原則違反）

### 1-1. `ICLSIZE_data_extractor.py` と `Real_data_extractor.py` の重複

両ファイルに以下の関数がほぼ同一のコードで存在する:

- `preprocess_image()` — 完全に同一
- `process_directory()` — ほぼ同一（拡張子フィルタの書き方まで同じ）
- `print_measurements()` — 構造が同一（`units` 辞書の中身だけ異なる）
- `create_separated_dataframe()` — 右眼・左眼のデータ処理が同一パターン
- `main()` — パス取得とCSV出力の流れが同一

**改善案:** 共通処理を `service/base_extractor.py` に抽出し、各 extractor は差分（ROI座標、測定項目、単位）のみ定義する。

```python
# service/base_extractor.py
def preprocess_image(roi: np.ndarray) -> np.ndarray:
    ...

def process_directory(directory_path, eye_side, config, extract_fn):
    ...

def print_measurements(measurements, units):
    ...
```

### 1-2. `create_separated_dataframe()` 内の右眼・左眼処理の重複

`Real_data_extractor.py:195-317` で右眼と左眼の採用値計算ロジックが完全にコピーされている（変数名だけ `right_` → `left_`）。

**改善案:** 採用値選択を関数に抽出する。

```python
def select_representative_row(df: pd.DataFrame) -> Optional[pd.Series]:
    """AvgKの中央値に最も近い行を採用値として選択する"""
    if df.empty:
        return None
    df['AvgK (D)'] = pd.to_numeric(df['AvgK (D)'], errors='coerce')
    df['CYL (D)'] = pd.to_numeric(df['CYL (D)'], errors='coerce')
    median_avgk = df['AvgK (D)'].median()
    median_rows = df[df['AvgK (D)'] == median_avgk].copy()
    ...
```

### 1-3. `main.py` のボタンスタイル定義の重複

`main.py:64-79`（`primary_button_style`）、`main.py:103-114`（`secondary_button_style`）など、CSS文字列がメソッド内にインラインで定義されており、同じスタイルが別の場所で再利用しにくい。

**改善案:** スタイル定数をクラス変数またはモジュールレベル定数として定義する。

```python
# main.py の先頭付近
PRIMARY_STYLE = """
    QPushButton { background-color: #1976D2; ... }
"""
SECONDARY_STYLE = """
    QPushButton { background-color: #757575; ... }
"""
```

---

## 優先度2: 関数の責務が大きすぎる（単一責任の原則）

### 2-1. `MainWindow.init_ui()` が長すぎる（約170行）

5つのセクションのUI構築を1つのメソッドで行っている。CLAUDE.md の「関数は50行以下」ガイドラインを超過。

**改善案:** セクションごとにメソッドを分割する。

```python
def init_ui(self):
    main_widget = QWidget()
    self.setCentralWidget(main_widget)
    layout = QVBoxLayout()
    main_widget.setLayout(layout)

    layout.addWidget(self._create_import_section())
    layout.addWidget(self._create_file_management_section())
    layout.addWidget(self._create_data_processing_section())
    layout.addWidget(self._create_image_viewer_section())
    layout.addWidget(self._create_system_management_section())
```

### 2-2. `extract_measurements()` の責務過多

`ICLSIZE_data_extractor.py:29-97` の `extract_measurements()` が以下を全て行っている:
- ファイル存在チェック
- 検査日の取得
- Tesseractパス設定
- 画像読み込み
- ROI切り出し（ループ内）
- 前処理
- デバッグ画像出力
- OCR実行
- テキスト正規化
- 数値変換

**改善案:** OCRテキストの正規化・数値変換を別関数に抽出する。

```python
def normalize_ocr_text(text: str) -> str:
    """OCR結果のハイフン正規化と不要文字除去"""
    ...

def parse_measurement_value(clean_text: str) -> Optional[float]:
    """正規化済みテキストを数値に変換"""
    ...
```

---

## 優先度3: `os.path` と `pathlib.Path` の混在

### 3-1. モジュール全体での一貫性の欠如

`main.py` は全て `os.path` を使用、`ICLSIZE_data_extractor.py` は `Path` と `os.path` が混在、`csv_data_importer.py` は `os.path` のみ。

**改善案:** `pathlib.Path` に統一する。`os.path.join` → `/` 演算子、`os.path.exists` → `Path.exists()`。

```python
# Before
source_file = os.path.join(source_path, filename)
# After
source_file = Path(source_path) / filename
```

---

## 優先度4: `process_directory()` の拡張子フィルタが非効率

### 4-1. 毎ファイルでリスト内包表記を実行

`ICLSIZE_data_extractor.py:110` / `Real_data_extractor.py:155`:

```python
if file_path.suffix.lower() in [ext.lower() for ext in extensions]:
```

`extensions` はタプル定数なのにループごとにリストを生成している。

**改善案:**

```python
JPEG_EXTENSIONS = {'.jpg', '.jpeg'}
...
if file_path.suffix.lower() in JPEG_EXTENSIONS:
```

---

## 優先度5: エラーハンドリングの改善

### 5-1. `main.py` の全メソッドで `Exception` を広範にキャッチ

`import_images()`、`return_to_desktop()`、`delete_images()` など全てが `except Exception as e` で囲まれており、バグの原因を隠蔽する可能性がある。

**改善案:** 予期されるエラー（`FileNotFoundError`、`PermissionError`、`OSError`）のみキャッチし、想定外の例外はログ出力後にそのまま上げる。または最外周の1箇所でのみ包括キャッチする。

### 5-2. `csv_data_importer.py` のエラー情報が不十分

`import_data()` は `except Exception` で `print()` するのみで、`logging` を使っていない。他のモジュールは `logging` を使用しており、一貫性がない。

---

## 優先度6: 設定値へのアクセス方法の統一

### 6-1. `config.config.get()` の直接呼び出しが散在

各モジュールで `config.config.get('Paths', 'xxx')` を直接呼び出しており、設定キー名がハードコードされている。

**改善案:** `ConfigManager` に専用メソッドを追加する。

```python
class ConfigManager:
    def get_path(self, key: str) -> Path:
        return Path(self.config.get('Paths', key))
```

### 6-2. `ConfigManager` のインスタンス生成が複数箇所

`main.py`、`ICLSIZE_data_extractor.py`、`Real_data_extractor.py`、`csv_data_importer.py`、`ImageViewer.py` それぞれで `ConfigManager()` を生成している。

**改善案:** `main.py` の `MainWindow` が保持する1インスタンスを各サービスに渡す設計にする（依存性注入）。`csv_data_importer.py` と `ImageViewer.py` はすでに一部でこの問題を抱えている。

---

## 優先度7: 命名の改善

### 7-1. モジュール名の命名規約違反（PEP8）

- `service/ICLSIZE_data_extractor.py` → `service/iclsize_data_extractor.py`
- `service/Real_data_extractor.py` → `service/real_data_extractor.py`
- `service/ImageViewer.py` → `service/image_viewer.py`

PEP8ではモジュール名はすべて小文字のsnake_caseを推奨。

### 7-2. 変数名の改善

- `main.py:181` `h_layout2` → `system_button_layout`
- `main.py:52-55` `section1`〜`section5` → `import_section`、`file_management_section` など意味のある名前に

---

## 優先度8: `version_manager.py` の未使用パラメータ

### 8-1. `increment_type` パラメータが未使用

`version_manager.py:48` の `increment_version(version, increment_type="patch")` で `increment_type` が受け取られるが使用されていない。常に `patch` をインクリメントする。

**改善案:** パラメータを削除してシンプルにするか、`major`/`minor`/`patch` の切り替えを実装する。現在は未使用なので削除が妥当。

---

## 優先度9: `build.py` の `--add-data` セパレータ

### 9-1. Windows環境でのパス区切り文字

`build.py:13` で `"utils/config.ini:."` と `:` をセパレータに使っているが、WindowsのPyInstallerでは `;` が正しい。

```python
# Before
"--add-data", "utils/config.ini:.",
# After (Windows)
"--add-data", "utils/config.ini;.",
```

---

## 優先度10: テストの改善点

### 10-1. `test_app_screen_capture.py` のテストがモック過多

`TestImageViewerNavigation` の `test_show_next_image_increments_index` で8つの `patch` を使用しており、テストの意図が読みにくい。`__new__` を使った他のテストの方がシンプルで良い。

### 10-2. `test_service_file.py` の `test_returns_true_on_success` が不完全

`os.path.join` をモックしているため、テスト結果が不安定。`assert isinstance(result, bool)` は成功を検証していない。

---

## まとめ

| 優先度 | カテゴリ | 影響範囲 |
|--------|----------|----------|
| 1 | DRY原則違反（extractor重複） | service全体 |
| 2 | 関数サイズ超過 | main.py, extractors |
| 3 | os.path/pathlib混在 | 全モジュール |
| 4 | 非効率な拡張子フィルタ | extractors |
| 5 | エラーハンドリング | main.py, csv_data_importer |
| 6 | 設定アクセスの統一 | 全モジュール |
| 7 | 命名規約 | service/ |
| 8 | 未使用パラメータ | version_manager |
| 9 | ビルド設定 | build.py |
| 10 | テスト品質 | tests/ |

# コードレビュー 2026-12-14

- 対象: v1.0.3（コミット `31621b5`）の `main.py` / `build.py` / `app/` / `service/` / `utils/` と、`tests/` の構成
- 観点: 可読性、メンテナンス性、KISS
- 現状: pytest は204件すべて成功。Pyright はエラー9件（`service/base_extractor.py` 1件、テスト8件）

## 総評

`app` / `service` / `utils` の分割は規模に合っており、全体の構成を変える必要はない。主な課題は次の3つ。

1. OCR に失敗したとき、前の患者のデータが残ることがある（優先度 高）
2. Real と ICLSIZE の処理、例外処理、設定の読み込みに重複が多い（優先度 中）
3. 使われていないコードが残っている（優先度 中）

新しいクラスや抽象化の追加は勧めない。大半は削除と、既存関数への集約で改善できる。

「再現済み」は、一時フォルダとモックを使って実際に動作を確認した項目。それ以外はコードを読んで判断した。

| # | 優先度 | 内容 | 種別 |
|---|---|---|---|
| 1 | 高 | Real の OCR 失敗で抽出が中断し、前回の ICLSIZE データが残る | 不具合・再現済み |
| 2 | 高 | 同名の画像を取り込むと、既存の画像が警告なしで上書きされる | 不具合・再現済み |
| 3 | 高 | 読み取り漏れや転記漏れが利用者に伝わらない | エラー処理 |
| 4 | 高 | 抽出エラーの後も進捗ダイアログが残る | 不具合・再現済み |
| 5 | 中 | 使われていないコードの削除 | KISS |
| 6 | 中 | ログ設定が複雑で、標準機能の一部が働いていない | KISS・再現済み |
| 7 | 中 | Real と ICLSIZE の抽出処理の重複 | 重複 |
| 8 | 中 | 採用値の選択と DataFrame 結合が複雑 | 可読性 |
| 9 | 中 | 設定の読み込み方が統一されていない | 保守性 |
| 10 | 中 | `MainWindow` の繰り返しと冗長な例外指定 | 可読性 |
| 11 | 低 | `BackupManager` に UI 処理が混在 | 責務 |
| 12 | 低 | テストの構成と不足 | テスト |
| 13 | 低 | 型ヒント、命名、ビルドなど | 規約 |

---

## 優先度 高

### 1. Real の OCR 失敗で抽出が中断し、前回の ICLSIZE データが残る

**場所**: `service/Real_data_extractor.py:143-169`、`service/extraction_service.py:43-68`

片眼の Real 画像すべてで AvgK を読み取れないと、`select_representative_row` の `idxmin()` が `ValueError: Encountered all NA values` を出す。AvgK が同値の画像が複数あり、CYL をどれも読み取れない場合も同じ。

`ExtractionService.run` は「Real の CSV 削除 → Real の処理 → ICLSIZE の CSV 削除 → ICLSIZE の処理」の順に動く。Real の処理で例外が出ると ICLSIZE の CSV 削除に到達せず、**前回実行時の `ICLSIZE_data.csv` が残る**。エラー表示の後に「計算用ファイル作成」を押すと、前の患者のデータが注文書に転記されるおそれがある。

**改善案**: 両方を行う。

1. 古い CSV は、処理を始める前に2つとも削除する。

```python
real_output.unlink(missing_ok=True)
iclsize_output.unlink(missing_ok=True)
```

2. 採用値を決められない場合は `None` を返す（コードは項目8を参照）。

**関連する確認事項**: 画像を削除しても CSV は残る。そのため次の患者で「検査データ抽出」を押し忘れると、同じように前回のデータが転記される。転記後や画像削除時に CSV も消すかどうかは、運用に合わせて決める必要がある。

### 2. 同名の画像を取り込むと、既存の画像が警告なしで上書きされる

**場所**: `service/image_management_service.py:34, 50`

Windows の `shutil.move` は、移動先に同名ファイルがあると上書きする。`1.jpg` を「右眼 Real」に取り込んだ後、別の `1.jpg` を取り込むと、最初の画像は失われる。「画像をデスクトップに戻す」も同じ。

装置が出力するファイル名が重複しない運用なら発生しないが、検査画像が失われるため防いでおきたい。

**改善案**: 移動を共通関数にまとめ、同名ファイルがあれば移動せずエラーにする。`FileExistsError` は `OSError` の一種なので、画面側は既存の例外処理のままメッセージを表示できる。

```python
def _move_without_overwrite(source: Path, destination: Path) -> None:
    if destination.exists():
        raise FileExistsError(f"同名のファイルが既に存在します: {destination}")
    shutil.move(source, destination)
```

途中のファイルで止まると一部だけ移動した状態になる。これを避けるなら、移動を始める前に全件を確認する。

### 3. 読み取り漏れや転記漏れが利用者に伝わらない

次の場合でも、画面には完了メッセージが出る。

| 状況 | 場所 | 現在の動作 |
|---|---|---|
| Real の測定値が1つも読めない画像がある | `Real_data_extractor.py:184` | `measure_keys` に `None` を渡しているため、ログの警告も出ない |
| Real の数値が6行そろわない | `Real_data_extractor.py:123-131` | 行順で割り当てるため、以降の項目の値がずれる可能性がある |
| Real 画像が片眼4枚以上ある | `csv_data_importer.py:54-55` | `採用値` の行が切り捨てられる |
| ICLSIZE 画像が片眼10枚以上ある | `csv_data_importer.py:47-48` | 10枚目以降が切り捨てられる |
| CSV が2つともない | `csv_data_importer.py:43-55` | 検査データが空の注文書を作り、成功と表示する |

行順の割り当て、開始行、行数は既知の仕様なので変えなくてよい。問題は、その前提が崩れたときに気付けないこと。

**改善案**

- Real でも `MEASURE_KEYS` を渡す。
- 数値の個数が想定と違うときは警告をログに出す。

```python
if len(numbers) != len(measure_items):
    logging.warning(f"測定値の行数が想定と異なります: {image_path_obj.name} ({len(numbers)}行)")
```

- 注文書の作成では、CSV が両方ない場合や行数が上限を超える場合に `ValueError` を出し、理由を画面に表示する。

あわせて `import_data` の `except Exception: return False` をなくし、戻り値を `None` にする。現在は例外をすべて握りつぶすため、`MainWindow.generate_order_form` の `except` には到達せず、利用者には「エラーが発生しました」としか表示されない。例外をそのまま伝えれば、テンプレートがない、ファイルが使用中といった原因が画面に出る。ログが必要なら画面側の `except` で `logging.exception` を呼ぶ。

### 4. 抽出エラーの後も進捗ダイアログが残る

**場所**: `app/main_window.py:209-235`（`extract_data`）

`progress` が閉じるのは100%に達したときだけ。途中で例外が出ると、エラー表示の後もウィンドウモーダルのダイアログが残り、利用者が自分で閉じるまでメイン画面を操作できない。

**改善案**: `finally` で必ず閉じる。既定値と重複する `setAutoClose(True)`、`setAutoReset(True)`、`setCancelButton(None)` は削除できる。

```python
progress = QProgressDialog("検査データを抽出中...", None, 0, 100, self)
progress.setWindowTitle("処理中")
progress.setWindowModality(Qt.WindowModality.WindowModal)
progress.setMinimumDuration(0)
try:
    extraction_service.ExtractionService(self.config_manager).run(on_progress)
except Exception as e:
    ...
finally:
    progress.close()
    progress.deleteLater()
```

完了メッセージは、ダイアログを閉じた後に表示する。

---

## 優先度 中

### 5. 使われていないコードの削除

アプリ本体から呼ばれていないものは次のとおり。

| 場所 | 対象 | 備考 |
|---|---|---|
| `utils/log_rotation.py` | `setup_debug_logging`、`get_log_info` | 約67行。テストもない |
| `utils/config_manager.py` | `save_config`、`set_tesseract_path`、`_ensure_section` | テストからのみ使用 |
| `service/ImageViewer.py:17` | `read_config` の `image_path` | 参照されていない |
| `service/Real_data_extractor.py:229-232` | 一時列の除去 | `select_representative_row` 内で削除済み |
| `utils/config.ini` | `backup_path`、`debug_mode` | `debug_mode` は上記2関数を消すと不要になる |

設定の保存機能は将来使う予定があれば残してもよい。ただし exe では同梱ファイルを書き換える形になり、再ビルドで失われるため、現状のままでは使いにくい。

`print_measurements` と `process_directory` の `print` も、`--windowed` の exe では表示先がない。開発時に使っていなければ削除し、必要なら `logging.info` に置き換える。測定値をログに残すかどうかは、患者データの扱いとして判断する。

### 6. ログ設定が複雑で、標準機能の一部が働いていない

**場所**: `utils/log_rotation.py`、`service/csv_data_importer.py:11`、`service/Real_data_extractor.py:17`、`service/ICLSIZE_data_extractor.py:16`

- **古いログの自動削除が働いていない**: `file_handler.suffix` を `%Y-%m-%d.log` に変えたため、`TimedRotatingFileHandler` の `backupCount` が古いファイルを認識しない。それを補う `cleanup_old_logs` も起動時にしか動かない。
- **コンソールのログが二重に出る**: 3つのモジュールが import 時に `logging.basicConfig` を呼び、その後 `setup_logging` もコンソール用ハンドラーを追加する。
- **別アプリの名残がある**: `project_name` の既定値が `VoiceScribe` になっている。
- **例外の情報が減る**: `raise Exception(...)` で包み直しており、元の例外の種類が失われる。

**改善案**: `suffix` の変更、`cleanup_old_logs`、各モジュールの `basicConfig` を削除する。`ConfigParser` の `fallback` を使えば `get_config_value` も不要になり、ファイル全体を次の程度まで短くできる。

```python
def setup_logging(config: configparser.ConfigParser) -> None:
    log_directory = PROJECT_ROOT / config.get('LOGGING', 'log_directory', fallback='logs')
    log_directory.mkdir(parents=True, exist_ok=True)

    file_handler = TimedRotatingFileHandler(
        log_directory / 'ICLData.log',
        when='midnight',
        backupCount=config.getint('LOGGING', 'log_retention_days', fallback=7),
        encoding='utf-8',
    )
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.WARNING)

    logging.basicConfig(
        level=config.get('LOGGING', 'log_level', fallback='INFO'),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[file_handler, console_handler],
    )
```

`PROJECT_ROOT` は現在と同じく `utils` の親フォルダとする。`log_directory` が絶対パスなら、`Path` の結合で絶対パスが優先される。

変更後のログ名は `ICLData.log.2026-12-14` になる。旧形式のファイルは自動削除の対象外なので、一度だけ手動で消す。

### 7. Real と ICLSIZE の抽出処理の重複

**場所**: `service/Real_data_extractor.py`、`service/ICLSIZE_data_extractor.py`、`service/extraction_service.py`

両モジュールの `extract_measurements` は約70〜80行あり、ファイルの確認、検査日の取得、画像の読み込み、ROI の切り出し、デバッグ画像の保存が重複している。

**改善案**: 共通の手順だけを `base_extractor.py` の小さな関数に移す。OCR 結果の解釈は両者で異なるため、統合しない。基底クラスも不要。

```python
def load_image(image_path: Path) -> np.ndarray:
    if not image_path.exists():
        raise FileNotFoundError(f"画像ファイルが見つかりません: {image_path}")
    image = cv2.imread(str(image_path))
    if image is None:
        raise ValueError(f"画像の読み込みに失敗しました: {image_path}")
    return image


def get_examination_date(image_path: Path) -> str:
    """画像ファイルの更新日時を検査日として返す"""
    return datetime.fromtimestamp(image_path.stat().st_mtime).strftime('%Y/%m/%d')


def crop_roi(image: np.ndarray, x1: float, y1: float, x2: float, y2: float) -> np.ndarray:
    """0〜1の比率で指定した領域を切り出す"""
    height, width = image.shape[:2]
    return image[int(height * y1):int(height * y2), int(width * x1):int(width * x2)]
```

あわせて次も整理する。

- `extract_measurement_region` の `fallback` を削除する。ROI 座標が `config.ini` とコードの2か所にあり、片方だけ直すおそれがある。ICLSIZE 側にはもともと `fallback` がない。
- `common_columns` を `base_extractor.py` の定数にする。列順は Excel への転記位置を決めるため、1か所で管理したい。
- `ExtractionService.run` の同じ流れを関数にまとめる。関数にすれば、コールバックの型ヒントの不自然な改行も直せる。

```python
def _export_csv(self, extractor: ModuleType, image_type: str, output_file: Path,
                progress_callback: Callable[[str], None]) -> None:
    right, left = (
        extractor.process_directory(
            str(self.config.get_path(f'{side}_{image_type}_path')), side[0], self.config, progress_callback)
        for side in ('Right', 'Left')
    )
    if right or left:
        df = extractor.create_separated_dataframe(right, left)
        df.to_csv(output_file, index=False, encoding='utf-8-sig')
```

### 8. 採用値の選択と DataFrame 結合が複雑

**場所**: `service/Real_data_extractor.py:143-241`

一時列の追加と削除、`int(...)` への変換、`# type: ignore` が多く、「AvgK の中央値に最も近い行を選ぶ」という意図が読み取りにくい。

**改善案**

```python
def select_representative_row(df: pd.DataFrame) -> pd.Series | None:
    """AvgKの中央値に最も近い検査値を採用値として選択する"""
    avgk = pd.to_numeric(df['AvgK (D)'], errors='coerce')
    cyl = pd.to_numeric(df['CYL (D)'], errors='coerce')
    if avgk.isna().all():
        return None

    avgk_diff = (avgk - avgk.median()).abs()
    # AvgKが中央値と一致する行の中では、CYLが中央値に最も近い行を優先する
    cyl_diff = (cyl - cyl.median()).abs()[avgk_diff == 0]
    if cyl_diff.notna().any():
        return df.loc[cyl_diff.idxmin()]
    return df.loc[avgk_diff.idxmin()]
```

乱数で作った3,000件のデータで現在の実装と比較した。現在の実装が例外になる266件を除く2,734件で、選ばれる行はすべて一致した。項目1の例外も同時に解消する。

なお、空の DataFrame でも `all()` が `True` になるため、列がそろっていれば `None` を返す。戻り値の AvgK と CYL は数値への変換前の値になるため、型を確認している既存テストがあれば調整が必要。

`create_separated_dataframe` は、片眼分の処理を関数にすると左右の重複がなくなる。`種別` は最初から末尾に追加すれば、後で列を移動する処理も不要になる。

```python
def _build_eye_dataframe(measurements: list[dict[str, str | None]]) -> pd.DataFrame:
    df = build_measurement_dataframe(measurements, COMMON_COLUMNS, MEASURE_KEYS, UNITS)
    df['種別'] = '元データ'
    selected = select_representative_row(df)
    if selected is None:
        return df
    selected_df = selected.to_frame().T.assign(種別='採用値')
    return pd.concat([df, selected_df], ignore_index=True)
```

左右とも空の場合は、現在は列のない DataFrame を返すが、この案では列だけを持つ空の DataFrame になる。`ExtractionService` はデータがある場合だけ呼ぶので、アプリの動作には影響しない。

### 9. 設定の読み込み方が統一されていない

- `import_data` と `ImageViewer.read_config` は、`MainWindow` が持つ設定を使わず `ConfigManager` を作り直している。しかもコンストラクターで読み込んだ直後に `load_config()` を再度呼ぶため、1回の操作で2回読み込む。
- `ConfigManager.get_path` があるのに使われず、`Path(self.config.config.get('Paths', ...))` があちこちに書かれている。

**改善案**: `import_data(config)`、`ImageViewer(config)` のように `ConfigManager` を引数で渡す。パスの取得は `config.get_path('output_path')` に統一する。テストでモジュール内の `ConfigManager` を差し替える必要もなくなる。

`load_config` の cp932 での読み直しは、`config.ini` が UTF-8 で同梱される前提なら削除できる。

### 10. `MainWindow` の繰り返しと冗長な例外指定

**場所**: `app/main_window.py`

**例外の指定**: `FileNotFoundError`、`PermissionError`、`shutil.Error` はすべて `OSError` の一種なので、次の2つは同じ意味になる。`backup_manager.py` も同様。変更後は `main_window.py` の `import shutil` が不要になる。

```python
except (FileNotFoundError, PermissionError, OSError, shutil.Error) as e:
except OSError as e:
```

**4つのボタン**: 取り込みと画像表示のセクションは、ほぼ同じ2×2のボタンを作っている。作成とシグナルの接続を1か所にまとめると、`connect_signals` の8行と、ボタンを保持する8つの属性を減らせる。

```python
def _create_folder_button_grid(self, on_click: Callable[[str], None], min_height: int = 0) -> QGridLayout:
    grid = QGridLayout()
    for row, image_type in enumerate(('Real', 'ICLSIZE')):
        for column, (side, label) in enumerate((('Right', '右眼'), ('Left', '左眼'))):
            button = QPushButton(f"{label} {image_type}")
            button.setStyleSheet(PRIMARY_BUTTON_STYLE)
            button.setMinimumHeight(min_height)
            button.clicked.connect(lambda _checked, folder=f'{side}_{image_type}': on_click(folder))
            grid.addWidget(button, row, column)
    return grid
```

**確認ダイアログ**: `delete_images` と `restore_backup` は、「いいえ」なら早く `return` すると、ネストが1段浅くなる。

---

## 優先度 低

### 11. `BackupManager` に UI 処理が混在

**場所**: `app/backup_manager.py`

- ファイル操作の中で `QMessageBox` を表示しているため、処理と表示を分けてテストできない。また、`MainWindow` 側にも同じ例外処理がある。`BackupManager` は例外をそのまま伝え、表示は `MainWindow` に任せるとよい。
- ただし現在は、1枚のコピーに失敗しても残りの処理を続ける。この動作を残すなら、失敗したファイル名の一覧を返して最後にまとめて表示する。
- 「`Path` を `str` に変換して渡し、受け取った側で `Path` に戻す」処理が多い。引数と戻り値を `Path` に統一すると短くなる。
- 「フォルダ内の JPEG を列挙する」処理が `backup_manager`、`extraction_service`、`base_extractor`、`image_management_service` にある。次の関数を1つ用意すればまとめられる。`ImageViewer` の `glob` も置き換えられる。

```python
def list_jpeg_files(directory: Path) -> list[Path]:
    return sorted(path for path in directory.iterdir() if path.suffix.lower() in JPEG_EXTENSIONS)
```

### 12. テストの構成と不足

- **対象と名前が一致しない**: `test_app_screen_capture.py` の中身は `ImageViewer` のテスト。`test_service_file.py`、`test_service_ocr.py`、`test_service_text.py`、`test_app_window.py` も、対象モジュールの名前と合っていない。`testing.md` の配置ルールに沿って、対応するテストファイルに統合したい。
- **本体を検証していないテストがある**: `test_service_text.py` の `TestTextNormalization` は、テスト内に書き写した処理を確認しているだけで、本体が壊れても成功する。`normalize_ocr_text` と `parse_measurement_value` を直接呼ぶ形に直す。
- **不足しているテスト**: 次を優先して追加する。
  1. 片眼のすべての画像で AvgK を読み取れない場合（項目1）
  2. 抽出の途中で例外が出ても、古い CSV が残らないこと（項目1）
  3. 取り込み先に同名ファイルがある場合（項目2）
  4. `log_rotation.py`。現在はテストがない（項目6）

### 13. 型ヒント、命名、ビルドなど

- **型ヒント**: `main`、`write_data_to_worksheet`、`BackupManager` と `ImageViewer` の多くのメソッドにない。ICLSIZE の測定値は実際には `float` だが、型は `Optional[str]` で、`# type: ignore` で抑えている。Pyright のエラー9件も解消したい。
- **型の書き方**: `Dict` / `List` / `Optional` と `dict` / `str | None` が混在している。Python 3.13 以上が前提なので、後者に統一できる。
- **import 順**: 抽出モジュールなどで、標準ライブラリとサードパーティが混在している。
- **モジュール名**: `Real_data_extractor.py`、`ICLSIZE_data_extractor.py`、`ImageViewer.py` は PEP 8 の小文字の命名に合わない。改名は影響範囲が広いため、他の変更とは分けて行う。
- **転記位置**: `write_data_to_worksheet` に渡す `2, 9, 9` などは意味が分かりにくい。キーワード引数で渡せば、定数を増やさずに読みやすくなる。

```python
write_data_to_worksheet(real_df, worksheet, 'R', start_row=22, num_rows=4, num_cols=11)
```

- **ビルド**: `build.py` は失敗しても成功メッセージを出す。`subprocess.run([...], check=True)` にすれば、失敗した時点で止まる。
- **Excel の起動**: `subprocess.Popen(['start', 'excel', ...], shell=True)` は `os.startfile(new_filepath)` で置き換えられる。ただし `.xlsm` に関連付けられたアプリで開くようになるため、Excel 以外が関連付けられた端末では動作が変わる。
- **依存関係**: テスト用ルールは `pytest-cov` を依存に追加しないとしているが、`pyproject.toml` の `dev` に含まれている。どちらかに合わせる。

---

## 推奨する進め方

1. **項目1〜4**: 不具合の修正。先に再現するテストを追加し、項目8の `select_representative_row` の置き換えも同時に行う。
2. **項目5・6**: 不要なコードの削除とログ設定の簡素化。先に減らすと、以降の作業が楽になる。
3. **項目7〜10**: 重複の整理。項目ごとにコミットを分け、CSV の列順が変わらないことをテストで確認する。
4. **項目11〜13**: 関連するファイルを変更するときに、あわせて対応する。

## 指摘の対象外とした仕様

`CLAUDE.md` で意図した動作とされているため、次は改善点に含めていない。

- バックアップが1世代のみで、実行時に以前のものをすべて削除すること
- 終了時に「はい」を選ぶと、バックアップ後に元画像も削除すること

参考として、この2つが組み合わさると、「検査画像削除」の後に終了時の確認で「はい」を選んだ場合、画像が0枚のままバックアップが作り直され、直前のバックアップも消える。この動作も意図どおり。

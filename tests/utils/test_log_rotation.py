import configparser
import logging
from collections.abc import Iterator
from contextlib import contextmanager
from logging.handlers import TimedRotatingFileHandler
from pathlib import Path

import pytest

from utils.log_rotation import setup_logging


@contextmanager
def configured_logging(config: configparser.ConfigParser) -> Iterator[list[logging.Handler]]:
    """pytestのハンドラーを外した状態でログを設定し、終了時に元へ戻す"""
    root = logging.getLogger()
    original_handlers, original_level = root.handlers, root.level
    root.handlers = []
    try:
        setup_logging(config)
        yield root.handlers
    finally:
        for handler in root.handlers:
            handler.close()
        root.handlers = original_handlers
        root.setLevel(original_level)


@pytest.fixture
def config(tmp_path: Path) -> configparser.ConfigParser:
    parser = configparser.ConfigParser()
    parser['LOGGING'] = {
        'log_directory': str(tmp_path / 'logs'),
        'log_retention_days': '2',
        'log_level': 'INFO',
    }
    return parser


def test_writes_to_log_file(config: configparser.ConfigParser, tmp_path: Path) -> None:
    """設定したレベル以上のログがファイルに書かれることを確認"""
    with configured_logging(config):
        logging.info('記録されるログ')
        logging.debug('記録されないログ')

    content = (tmp_path / 'logs' / 'ICLData.log').read_text(encoding='utf-8')
    assert '記録されるログ' in content
    assert '記録されないログ' not in content


def test_console_shows_only_warnings(
        config: configparser.ConfigParser, capsys: pytest.CaptureFixture[str]) -> None:
    """コンソールには警告以上だけが1回ずつ出ることを確認"""
    with configured_logging(config):
        logging.info('情報')
        logging.warning('警告')

    console = capsys.readouterr().err
    assert '情報' not in console
    assert console.count('警告') == 1


def test_old_logs_are_deleted_on_rollover(
        config: configparser.ConfigParser, tmp_path: Path) -> None:
    """日付の切り替え時に、保存日数を超えた古いログが削除されることを確認"""
    log_directory = tmp_path / 'logs'
    log_directory.mkdir()
    for day in (1, 2, 3):
        (log_directory / f'ICLData.log.2026-01-0{day}').touch()

    with configured_logging(config) as handlers:
        logging.info('今日のログ')
        file_handler = next(h for h in handlers if isinstance(h, TimedRotatingFileHandler))
        file_handler.doRollover()

    rotated = sorted(p.name for p in log_directory.glob('ICLData.log.*'))
    assert len(rotated) == 2
    assert 'ICLData.log.2026-01-03' in rotated

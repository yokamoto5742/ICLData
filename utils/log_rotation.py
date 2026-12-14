import configparser
import logging
from logging.handlers import TimedRotatingFileHandler
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def setup_logging(config: configparser.ConfigParser) -> None:
    """日付ごとに切り替わるログファイルと、警告以上を出すコンソールを設定する"""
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

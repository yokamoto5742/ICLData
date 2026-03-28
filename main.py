import sys

from PyQt6.QtWidgets import QApplication

from app.main_window import MainWindow, get_prefix_from_path  # noqa: F401
from service import base_extractor
from utils.config_manager import ConfigManager
from utils.log_rotation import setup_logging


def main():
    app = QApplication(sys.argv)
    config = ConfigManager()
    setup_logging(config.config)
    base_extractor.setup_tesseract(config)
    window = MainWindow(config)
    window.show()
    sys.exit(app.exec())


if __name__ == '__main__':
    main()

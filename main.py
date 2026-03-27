import sys

from PyQt6.QtWidgets import QApplication

from app.main_window import MainWindow, get_prefix_from_path  # noqa: F401


def main():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == '__main__':
    main()

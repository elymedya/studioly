import sys
from PySide6.QtWidgets import QApplication
from ui.main_window import StudiolyMainWindow


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Studioly Pro")
    win = StudiolyMainWindow()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()

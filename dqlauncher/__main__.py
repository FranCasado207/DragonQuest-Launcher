import sys

from PySide6.QtWidgets import QApplication

from .window import Window


def main() -> int:
    application = QApplication(sys.argv)
    application.setApplicationName("Dragon Quest Launcher")
    window = Window()
    window.show()
    return application.exec()


if __name__ == "__main__":
    sys.exit(main())

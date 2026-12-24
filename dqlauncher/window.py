"""The launcher's window: the games on the left, the chosen one on the right."""

import shutil
from pathlib import Path

from PySide6.QtCore import QProcess, QProcessEnvironment, QSize, Qt, QUrl
from PySide6.QtGui import QDesktopServices, QIcon, QPainter, QPixmap
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest
from PySide6.QtWidgets import (QFileDialog, QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QMainWindow,
                               QMessageBox, QPlainTextEdit, QPushButton, QVBoxLayout, QWidget)

from . import art, rom
from .games import GAMES, WINDOWS, Game
from .library import Library, play_environment

STYLE = """
QWidget { color: #ece8da; font-size: 14px; }
QMainWindow, #sidebar { background: #0a0c16; }
#sidebar QListWidget { background: transparent; border: none; outline: none; }
#sidebar QListWidget::item { padding: 10px; margin: 3px 8px; border-radius: 8px; border: 2px solid transparent; }
#sidebar QListWidget::item:hover { background: #171b2e; }
#sidebar QListWidget::item:selected { background: #1d2440; border-color: #c9a85c; color: #ffffff; }
#heading { font-family: serif; font-size: 18px; font-weight: bold; color: #c9a85c; padding: 16px; }
#title { font-family: serif; font-size: 40px; font-weight: bold; }
#subtitle { font-family: serif; font-size: 20px; font-style: italic; color: #d9d3bd; }
#status { font-size: 15px; }
QPushButton { background: rgba(16, 20, 40, 215); border: 2px solid #8d8a7c; border-radius: 8px; padding: 9px 18px; }
QPushButton:hover { border-color: #ffffff; }
QPushButton:disabled { color: #6e6b62; border-color: #44423c; }
QPushButton#primary { background: #c9a85c; border-color: #f3dc9a; color: #171309; font-weight: bold;
                      font-size: 18px; padding: 12px 36px; }
QPushButton#primary:disabled { background: #57502f; color: #928a6a; }
QPlainTextEdit { background: rgba(4, 5, 10, 225); border: 1px solid #3a3c50; font-family: monospace; font-size: 12px; }
"""


class Scene(QWidget):
    """The right-hand page's painted background, with a framed picture of the game."""

    def __init__(self) -> None:
        super().__init__()
        self.game = GAMES[0]
        self.picture: QPixmap | None = None

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.drawPixmap(0, 0, art.backdrop(self.game, self.width(), self.height()))
        if self.picture and self.width() > 640:
            shot = self.picture.scaledToWidth(int(self.width() * 0.34), Qt.SmoothTransformation)
            x, y = self.width() - shot.width() - 28, 24
            painter.fillRect(x - 4, y - 4, shot.width() + 8, shot.height() + 8, Qt.white)
            painter.drawPixmap(x, y, shot)


class Window(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.library = Library()
        self.queue: list[list[str]] = []
        self.process: QProcess | None = None
        self.running: Game | None = None
        self.network = QNetworkAccessManager(self)
        self.setWindowTitle("Dragon Quest Launcher")
        self.setStyleSheet(STYLE)
        self.resize(1100, 700)

        sidebar = QWidget(objectName="sidebar")
        sidebar.setAttribute(Qt.WA_StyledBackground)
        sidebar.setFixedWidth(270)
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(0, 0, 0, 8)
        side.addWidget(QLabel("Adventures", objectName="heading"))
        self.games = QListWidget()
        self.games.setIconSize(QSize(48, 48))
        self.games.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        for game in GAMES:
            self.games.addItem(QListWidgetItem(f"{game.title}\n{game.subtitle}"))
        side.addWidget(self.games)

        self.scene = Scene()
        page = QVBoxLayout(self.scene)
        page.setContentsMargins(36, 28, 36, 24)
        page.addStretch(1)
        self.title = QLabel(objectName="title")
        self.subtitle = QLabel(objectName="subtitle")
        self.status = QLabel(objectName="status")
        self.status.setWordWrap(True)
        for label in (self.title, self.subtitle, self.status):
            page.addWidget(label)

        buttons = QHBoxLayout()
        self.primary = QPushButton(objectName="primary")
        self.rom_button = QPushButton("Choose ROM…")
        self.sound_button = QPushButton("Add HD sound…")
        self.update_button = QPushButton("Update")
        self.folder_button = QPushButton()
        self.page_button = QPushButton("Project page")
        for button in (self.primary, self.rom_button, self.sound_button, self.update_button,
                       self.folder_button, self.page_button):
            buttons.addWidget(button)
        buttons.addStretch(1)
        page.addLayout(buttons)

        self.log = QPlainTextEdit(readOnly=True)
        self.log.setMaximumBlockCount(3000)
        self.log.setFixedHeight(170)
        self.log.hide()
        page.addWidget(self.log)

        central = QWidget()
        layout = QHBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(sidebar)
        layout.addWidget(self.scene, 1)
        self.setCentralWidget(central)

        self.games.currentRowChanged.connect(lambda _row: self.refresh())
        self.primary.clicked.connect(self.act)
        self.rom_button.clicked.connect(self.choose_rom)
        self.sound_button.clicked.connect(self.choose_sound)
        self.update_button.clicked.connect(self.install)
        self.folder_button.clicked.connect(self.choose_location)
        self.page_button.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(self.game.url)))
        self.games.setCurrentRow(0)

    @property
    def game(self) -> Game:
        return GAMES[max(self.games.currentRow(), 0)]

    # What the page shows.

    def icon_for(self, game: Game) -> QIcon:
        found = self.library.rom(game)
        if found and found.suffix.lower() == ".nds":
            if pixels := rom.banner_icon(found):
                return QIcon(art.from_rgba(pixels, 48))
        own = self.library.checkout(game) / "icon" / f"{game.program}.png"
        return QIcon(str(own)) if own.is_file() else QIcon(art.emblem(game))

    def refresh(self) -> None:
        game = self.game
        for row, each in enumerate(GAMES):
            self.games.item(row).setIcon(self.icon_for(each))
        self.title.setText(game.title)
        self.subtitle.setText(game.subtitle)

        shot = self.library.checkout(game) / "docs" / "images" / "town.jpg"
        self.scene.game = game
        self.scene.picture = QPixmap(str(shot)) if shot.is_file() else None
        self.scene.update()

        busy = self.running is not None
        program = self.library.program(game)
        windows_installer = WINDOWS and game.installer is not None
        if busy:
            action, text = "Working…", f"Working on {self.running.title}. The first build takes a few minutes."
        elif program:
            action, text = "Play", "Ready to play."
        elif windows_installer:
            action, text = "Get installer", "Downloads the project's official installer. It asks for your ROM."
        elif not self.library.downloaded(game):
            action, text = "Download", f"Not on this computer yet. Source: github.com/{game.repository}"
        elif not (self.library.rom(game) or self.library.has_data(game)):
            action, text = "Install", f"Choose your European ROM ({game.rom_code}) first. No game data is included."
        else:
            action, text = "Install", "Ready to build from your ROM."
        self.status.setText(text)
        self.primary.setText(action)
        ready_to_install = (not self.library.downloaded(game) or windows_installer or program
                            or self.library.rom(game) or self.library.has_data(game))
        self.primary.setEnabled(not busy and bool(ready_to_install))
        source_based = not windows_installer
        self.rom_button.setVisible(source_based)
        self.sound_button.setVisible(source_based)
        self.update_button.setVisible(source_based and self.library.downloaded(game))
        self.folder_button.setText("Locate game…" if windows_installer else "Use existing folder…")
        for button in (self.rom_button, self.sound_button):
            button.setEnabled(not busy and self.library.downloaded(game))
        for button in (self.update_button, self.folder_button):
            button.setEnabled(not busy)

    # What the buttons do.

    def act(self) -> None:
        game = self.game
        if self.library.program(game):
            self.play()
        elif WINDOWS and game.installer:
            self.fetch_installer()
        elif not self.library.downloaded(game):
            self.start(self.library.download_commands(game))
        else:
            self.install()

    def play(self) -> None:
        program = self.library.program(self.game)
        process = QProcess()
        process.setProgram(str(program))
        process.setWorkingDirectory(str(program.parent))
        environment = QProcessEnvironment.systemEnvironment()
        for name, value in play_environment().items():
            environment.insert(name, value)
        process.setProcessEnvironment(environment)
        started, _pid = process.startDetached()
        if not started:
            QMessageBox.warning(self, "Cannot start the game", str(program))

    def install(self) -> None:
        commands = self.library.download_commands(self.game)
        if self.library.rom(self.game) or self.library.has_data(self.game):
            commands.append(self.library.build_command(self.game))
        self.start(commands)

    def choose_rom(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Your European ROM", str(Path.home()), "DS ROM (*.nds *.zip)")
        if not path:
            return
        try:
            rom.import_rom(Path(path), self.library.inbox(self.game), self.game.rom_code)
        except (rom.RomError, OSError) as error:
            QMessageBox.warning(self, "ROM refused", str(error))
        self.refresh()

    def choose_sound(self) -> None:
        paths, _ = QFileDialog.getOpenFileNames(self, "Android data files (main and patch)", str(Path.home()),
                                                "Android data (*.obb)")
        if not paths:
            return
        inbox = self.library.inbox(self.game)
        try:
            inbox.mkdir(parents=True, exist_ok=True)
            for path in paths:
                shutil.copyfile(path, inbox / Path(path).name)
        except OSError as error:
            QMessageBox.warning(self, "Cannot copy the files", str(error))
            return
        self.status.setText("HD sound added: press Update to build it into the game.")

    def choose_location(self) -> None:
        game = self.game
        if WINDOWS and game.installer:
            path, _ = QFileDialog.getOpenFileName(self, "The installed game", str(Path.home()), "Program (*.exe)")
            if path:
                self.library.use_program(game, Path(path))
        else:
            folder = QFileDialog.getExistingDirectory(self, f"A copy of {game.project}", str(Path.home()))
            if folder and (Path(folder) / "CMakeLists.txt").is_file():
                self.library.use_folder(game, Path(folder))
            elif folder:
                QMessageBox.warning(self, "Not the project", "That folder has no CMakeLists.txt.")
        self.refresh()

    # Long tasks.

    def fetch_installer(self) -> None:
        game = self.game
        self.running = game
        self.refresh()
        request = QNetworkRequest(QUrl(self.library.installer_url(game)))
        reply = self.network.get(request)
        reply.finished.connect(lambda: self.installer_arrived(game, reply))

    def installer_arrived(self, game: Game, reply: QNetworkReply) -> None:
        self.running = None
        reply.deleteLater()
        try:
            if reply.error() != QNetworkReply.NoError:
                raise OSError(reply.errorString())
            archive = self.library.root / game.installer
            archive.write_bytes(bytes(reply.readAll()))
            setup = self.library.unpack_installer(archive)
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(setup)))
            QMessageBox.information(self, "Installer started",
                                    "When it has finished, press “Locate game…” and choose the installed program.")
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, "Download failed", str(error))
        self.refresh()

    def start(self, commands: list[list[str]]) -> None:
        if missing := self.library.missing_tools():
            QMessageBox.warning(self, "Missing tools", "Install these first: " + ", ".join(missing))
            return
        self.queue = list(commands)
        self.running = self.game
        self.log.clear()
        self.log.show()
        self.next_command()

    def next_command(self) -> None:
        command = self.queue.pop(0)
        self.log.appendPlainText("$ " + " ".join(command))
        self.process = QProcess(self)
        self.process.setProcessChannelMode(QProcess.MergedChannels)
        self.process.readyReadStandardOutput.connect(self.read_output)
        self.process.finished.connect(self.command_finished)
        self.process.errorOccurred.connect(self.command_failed)
        self.process.start(command[0], command[1:])
        self.process.closeWriteChannel()  # nothing to type: scripts must not wait
        self.refresh()

    def read_output(self) -> None:
        text = bytes(self.process.readAllStandardOutput()).decode("utf-8", "replace")
        self.log.appendPlainText(text.rstrip("\n"))

    def command_failed(self, error: QProcess.ProcessError) -> None:
        if error == QProcess.FailedToStart:
            self.finish("Could not start: " + self.process.program())

    def command_finished(self, code: int, status: QProcess.ExitStatus) -> None:
        if code or status != QProcess.NormalExit:
            self.finish("It failed: see the log below.")
        elif self.queue:
            self.next_command()
        else:
            self.finish(None)

    def finish(self, error: str | None) -> None:
        self.queue = []
        self.running = None
        self.refresh()
        if error:
            self.status.setText(error)

    def closeEvent(self, event) -> None:
        if self.process and self.process.state() != QProcess.NotRunning:
            answer = QMessageBox.question(self, "Still working", "Stop the download or build and quit?")
            if answer != QMessageBox.Yes:
                event.ignore()
                return
            self.queue = []
            self.process.finished.disconnect()
            self.process.kill()
            self.process.waitForFinished(3000)
        event.accept()

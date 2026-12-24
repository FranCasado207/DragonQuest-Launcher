"""Where each game lives on this computer, and the commands that act on it."""

import json
import os
import shutil
import zipfile
from pathlib import Path

from .games import WINDOWS, Game


def data_dir() -> Path:
    if custom := os.environ.get("DQLAUNCHER_HOME"):
        return Path(custom)
    if WINDOWS:
        return Path(os.environ.get("LOCALAPPDATA", Path.home())) / "DQLauncher"
    return Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share")) / "dq-launcher"


class Library:
    def __init__(self) -> None:
        self.root = data_dir()
        self.root.mkdir(parents=True, exist_ok=True)
        self._file = self.root / "launcher.json"
        try:
            self._settings = json.loads(self._file.read_text("utf-8"))
        except (OSError, ValueError):
            self._settings = {}

    def _entry(self, game: Game) -> dict:
        return self._settings.setdefault(game.key, {})

    def _save(self) -> None:
        self._file.write_text(json.dumps(self._settings, indent=2), "utf-8")

    def checkout(self, game: Game) -> Path:
        """The project's folder: downloaded by the launcher, or one the player pointed at."""
        chosen = self._entry(game).get("folder")
        return Path(chosen) if chosen else self.root / "games" / game.project

    def use_folder(self, game: Game, folder: Path) -> None:
        self._entry(game)["folder"] = str(folder)
        self._save()

    def use_program(self, game: Game, program: Path) -> None:
        """A game installed elsewhere (by the Windows installer)."""
        self._entry(game)["program"] = str(program)
        self._save()

    def program(self, game: Game) -> Path | None:
        chosen = self._entry(game).get("program")
        for candidate in ([Path(chosen)] if chosen else []) + [game.executable(self.checkout(game))]:
            if candidate.is_file():
                return candidate
        return None

    def downloaded(self, game: Game) -> bool:
        return (self.checkout(game) / "CMakeLists.txt").is_file()

    def inbox(self, game: Game) -> Path:
        return self.checkout(game) / "ROMandOBBfileHere"

    def rom(self, game: Game) -> Path | None:
        inbox = self.inbox(game)
        if not inbox.is_dir():
            return None
        return next((p for p in sorted(inbox.iterdir()) if p.suffix.lower() in (".nds", ".zip")), None)

    def has_data(self, game: Game) -> bool:
        return (self.checkout(game) / "assets" / "data").is_dir()

    def download_commands(self, game: Game) -> list[list[str]]:
        checkout = self.checkout(game)
        if self.downloaded(game):
            return [["git", "-C", str(checkout), "pull", "--ff-only"]]
        checkout.parent.mkdir(parents=True, exist_ok=True)
        return [["git", "clone", "--depth", "1", game.url + ".git", str(checkout)]]

    def build_command(self, game: Game) -> list[str]:
        checkout = self.checkout(game)
        if WINDOWS:
            return ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(checkout / "build.ps1")]
        return ["bash", str(checkout / "build.sh")]

    def missing_tools(self) -> list[str]:
        needed = ["git"] if WINDOWS else ["git", "cmake", "ninja", "g++"]
        return [tool for tool in needed if not shutil.which(tool)]

    def installer_url(self, game: Game) -> str:
        return f"{game.url}/releases/latest/download/{game.installer}"

    def unpack_installer(self, archive: Path) -> Path:
        folder = self.root / "installers" / archive.stem
        shutil.rmtree(folder, ignore_errors=True)
        with zipfile.ZipFile(archive) as zipped:
            zipped.extractall(folder)
        setup = next(folder.rglob("*.exe"), None)
        if setup is None:
            raise OSError("The downloaded archive holds no installer.")
        return setup


def play_environment() -> dict[str, str]:
    """What a game needs in its environment on this computer."""
    extra = {}
    # 32-bit programs often find no NVIDIA driver on Wayland and fall back to
    # software rendering (slow, with crackling sound); X11 uses the card.
    if (not WINDOWS and os.environ.get("XDG_SESSION_TYPE") == "wayland" and os.environ.get("DISPLAY")
            and Path("/proc/driver/nvidia").exists() and "SDL_VIDEODRIVER" not in os.environ):
        extra["SDL_VIDEODRIVER"] = "x11"
    return extra

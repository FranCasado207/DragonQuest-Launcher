"""The games the launcher knows, and where each system gets them from."""

import sys
from dataclasses import dataclass
from pathlib import Path

WINDOWS = sys.platform == "win32"

UPSTREAM = "GoldieLeGenie"  # the original projects (Windows)
LINUX_FORKS = "FranCasado207"  # the forks with the Linux build


@dataclass(frozen=True)
class Game:
    key: str
    numeral: str
    title: str
    subtitle: str
    project: str  # upstream repository name
    rom_code: str  # European DS game code
    program: str  # executable name, without extension
    installer: str | None  # Windows release asset that installs without a compiler
    sky: tuple[str, str, str]  # backdrop gradient, top to horizon
    accent: str

    @property
    def repository(self) -> str:
        if WINDOWS:
            return f"{UPSTREAM}/{self.project}"
        return f"{LINUX_FORKS}/{self.project}-linux"

    @property
    def url(self) -> str:
        return f"https://github.com/{self.repository}"

    def executable(self, checkout: Path) -> Path:
        return checkout / "dist" / (self.program + (".exe" if WINDOWS else ""))


GAMES = (
    Game(
        key="dq4",
        numeral="IV",
        title="Dragon Quest IV",
        subtitle="Chapters of the Chosen",
        project="DQIV-Recompiled",
        rom_code="YIVP",
        program="DragonQuestIV",
        installer=None,
        sky=("#0b1026", "#2b2a5e", "#c2694f"),
        accent="#e8a04c",
    ),
    Game(
        key="dq5",
        numeral="V",
        title="Dragon Quest V",
        subtitle="Hand of the Heavenly Bride",
        project="DQV-Recompiled",
        rom_code="YV5P",
        program="DragonQuestV",
        installer="DQV-PC-Setup.zip",
        sky=("#06152b", "#12486b", "#7fc2b6"),
        accent="#79d0e0",
    ),
)

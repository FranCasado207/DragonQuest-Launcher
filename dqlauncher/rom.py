"""Reads the player's own DS ROM: its game code and its menu icon."""

import shutil
import struct
import zipfile
from pathlib import Path


class RomError(Exception):
    pass


def _nds_member(archive: zipfile.ZipFile) -> zipfile.ZipInfo:
    for info in archive.infolist():
        if info.filename.lower().endswith(".nds"):
            return info
    raise RomError("This .zip holds no .nds ROM.")


def game_code(path: Path) -> str:
    try:
        if path.suffix.lower() == ".zip":
            with zipfile.ZipFile(path) as archive, archive.open(_nds_member(archive)) as rom:
                header = rom.read(16)
        else:
            with path.open("rb") as rom:
                header = rom.read(16)
    except (OSError, zipfile.BadZipFile) as error:
        raise RomError(f"Cannot read the file: {error}") from error
    return header[12:16].decode("ascii", "replace")


def import_rom(source: Path, inbox: Path, expected: str) -> Path:
    """Checks the ROM is the right game and copies it into the project's inbox."""
    if source.suffix.lower() not in (".nds", ".zip"):
        raise RomError("Choose a .nds ROM, or a .zip holding one (extract .7z files first).")
    code = game_code(source)
    if code != expected:
        raise RomError(f"This is game {code!r}; the European ROM ({expected}) is required.")
    inbox.mkdir(parents=True, exist_ok=True)
    target = inbox / f"{expected}.nds"
    if source.suffix.lower() == ".zip":
        with zipfile.ZipFile(source) as archive, archive.open(_nds_member(archive)) as rom:
            with target.open("wb") as out:
                shutil.copyfileobj(rom, out)
    elif source.resolve() != target.resolve():
        shutil.copyfile(source, target)
    return target


def banner_icon(path: Path) -> bytes | None:
    """The 32x32 icon of the ROM's menu banner, as RGBA bytes."""
    try:
        with path.open("rb") as rom:
            rom.seek(0x68)
            offset = struct.unpack("<I", rom.read(4))[0]
            if not offset:
                return None
            rom.seek(offset + 0x20)
            tiles = rom.read(0x200)
            palette = struct.unpack("<16H", rom.read(0x20))
    except (OSError, struct.error):
        return None
    if len(tiles) != 0x200:
        return None
    pixels = bytearray(32 * 32 * 4)
    for index in range(32 * 32):
        tile, inside = divmod(index, 64)
        colour = (tiles[tile * 32 + inside // 2] >> (4 * (inside & 1))) & 15
        x = (tile % 4) * 8 + inside % 8
        y = (tile // 4) * 8 + inside // 8
        value = palette[colour]
        channels = [((value >> shift) & 31) * 255 // 31 for shift in (0, 5, 10)]
        at = (y * 32 + x) * 4
        pixels[at : at + 4] = bytes(channels + [255 if colour else 0])
    return bytes(pixels)

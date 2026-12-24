"""The launcher's artwork.

The scenes are original and painted here. Pictures of the games themselves are
never shipped with the launcher: they are read from the player's ROM, or from
the project once it has been downloaded.
"""

import random

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QLinearGradient, QPainter, QPainterPath, QPixmap, QRadialGradient

from .games import Game


def _ridge(painter: QPainter, width: float, height: float, base: float, rough: float,
           colour: QColor, seed: int) -> None:
    chance = random.Random(seed)
    path = QPainterPath(QPointF(0, height))
    steps = 14
    for step in range(steps + 1):
        path.lineTo(width * step / steps, height * (base + chance.uniform(-rough, rough)))
    path.lineTo(width, height)
    painter.fillPath(path, colour)


def _castle(painter: QPainter, x: float, ground: float, unit: float, colour: QColor) -> None:
    painter.setPen(Qt.NoPen)
    painter.setBrush(colour)
    painter.drawRect(QRectF(x - 3 * unit, ground - 2.4 * unit, 6 * unit, 3.6 * unit))
    for offset, tall, wide in ((-3.6, 4.2, 1.3), (-1.7, 3.6, 1.0), (0, 6.0, 1.6), (1.8, 3.9, 1.0), (3.5, 4.6, 1.3)):
        left = x + (offset - wide / 2) * unit
        top = ground - tall * unit
        painter.drawRect(QRectF(left, top, wide * unit, (tall + 1.2) * unit))
        roof = QPainterPath(QPointF(left - 0.2 * unit, top))
        roof.lineTo(left + wide * unit / 2, top - 1.7 * unit)
        roof.lineTo(left + (wide + 0.2) * unit, top)
        painter.drawPath(roof)
    painter.setBrush(QColor(255, 214, 130, 220))
    for offset, high in ((-3.6, 3.0), (0, 4.6), (0, 3.2), (3.5, 3.4), (1.8, 2.6)):
        painter.drawRect(QRectF(x + (offset - 0.12) * unit, ground - high * unit, 0.24 * unit, 0.5 * unit))


def backdrop(game: Game, width: int, height: int) -> QPixmap:
    picture = QPixmap(width, height)
    painter = QPainter(picture)
    painter.setRenderHint(QPainter.Antialiasing)

    sky = QLinearGradient(0, 0, 0, height)
    for stop, colour in zip((0.0, 0.55, 0.92), game.sky):
        sky.setColorAt(stop, QColor(colour))
    painter.fillRect(0, 0, width, height, sky)

    chance = random.Random(game.key)
    painter.setPen(Qt.NoPen)
    for _ in range(140):
        painter.setBrush(QColor(255, 255, 240, chance.randint(40, 200)))
        size = chance.uniform(0.6, 2.2)
        painter.drawEllipse(QPointF(chance.uniform(0, width), chance.uniform(0, height * 0.55)), size, size)

    moon = QPointF(width * 0.8, height * 0.22)
    glow = QRadialGradient(moon, height * 0.3)
    glow.setColorAt(0.0, QColor(255, 244, 214, 150))
    glow.setColorAt(1.0, QColor(255, 244, 214, 0))
    painter.setBrush(glow)
    painter.drawEllipse(moon, height * 0.3, height * 0.3)
    painter.setBrush(QColor("#fff2d0"))
    painter.drawEllipse(moon, height * 0.07, height * 0.07)

    horizon = QColor(game.sky[2])
    _ridge(painter, width, height, 0.66, 0.08, horizon.darker(170), 1 + len(game.key))
    _castle(painter, width * 0.72, height * 0.70, height * 0.033, QColor("#141226"))
    _ridge(painter, width, height, 0.76, 0.04, horizon.darker(300), 7)
    _ridge(painter, width, height, 0.88, 0.03, QColor("#090a12"), 11)

    # Room for the text on the left.
    shade = QLinearGradient(0, 0, width, 0)
    shade.setColorAt(0.0, QColor(5, 6, 14, 190))
    shade.setColorAt(0.6, QColor(5, 6, 14, 0))
    painter.fillRect(0, 0, width, height, shade)
    painter.end()
    return picture


def emblem(game: Game, size: int = 64) -> QPixmap:
    """Stands for a game whose pictures are not on this computer yet."""
    picture = QPixmap(size, size)
    picture.fill(Qt.transparent)
    painter = QPainter(picture)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setPen(Qt.NoPen)
    painter.setBrush(QColor(game.sky[1]))
    painter.drawRoundedRect(QRectF(0, 0, size, size), size * 0.2, size * 0.2)
    painter.setPen(QColor(game.accent))
    font = painter.font()
    font.setFamily("serif")
    font.setBold(True)
    font.setPixelSize(int(size * 0.46))
    painter.setFont(font)
    painter.drawText(picture.rect(), Qt.AlignCenter, game.numeral)
    painter.end()
    return picture


def from_rgba(pixels: bytes, size: int) -> QPixmap:
    image = QImage(pixels, 32, 32, 128, QImage.Format_RGBA8888).copy()
    return QPixmap.fromImage(image).scaled(size, size, Qt.KeepAspectRatio, Qt.FastTransformation)

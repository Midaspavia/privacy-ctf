"""The captcha that tops up the webshop balance (docs/shop-entscheide.md, sections 5 and 14).

    captchas = CaptchaStore()
    captcha_id, svg = captchas.new(code, challenge_id)    # the frontend shows the svg
    captchas.check(code, challenge_id, captcha_id, "K7MX4R")   # True once, then it is gone

The characters are drawn as strokes of a small font of our own, not as <text>. An SVG is text:
with <text>K</text> the solution could be read straight from the source. Here the source only
holds coordinates. Every character is rotated, sheared, scaled and its points are moved a little,
and curves and dots of the same colour and width run across it. Every stroke gets its own colour
and width and all strokes are shuffled, so the source does not tell which strokes belong to one
character (without that, a script read 1000 of 1000 captchas from the source).

The solution never leaves the backend and is not written to disk (not to game.db either): it is
kept in memory until it is checked or expires. After a restart the player simply gets a new one.

Limit: the backend runs on the player's computer. A script can read the solution from the memory
of the process, a script that compares the strokes near each position with GLYPHS still reads most
captchas, and an LLM that reads images solves many. The captcha slows down blind buying, it does
not stop it (like the waiting time, docs/backend-entscheide.md section 24).
"""

from __future__ import annotations

import hmac
import math
import random
import secrets
import threading
import time
from dataclasses import dataclass

# No characters that look alike: no 0/O/D/Q, 1/I/L, 2/Z, 5/S, 8/B, G/6.
ALPHABET = "ACEFHJKMNPRTUVWXY34679"
LENGTH = 6
LIFETIME_SECONDS = 10 * 60

WIDTH, HEIGHT = 260, 90

# Strokes of every character on a grid 4 wide and 6 high (y goes down). One list per stroke.
GLYPHS: dict[str, list[list[tuple[float, float]]]] = {
    "A": [[(0, 6), (2, 0), (4, 6)], [(0.8, 3.8), (3.2, 3.8)]],
    "C": [[(4, 1), (3, 0), (1, 0), (0, 1), (0, 5), (1, 6), (3, 6), (4, 5)]],
    "E": [[(4, 0), (0, 0), (0, 6), (4, 6)], [(0, 3), (3, 3)]],
    "F": [[(4, 0), (0, 0), (0, 6)], [(0, 3), (3, 3)]],
    "H": [[(0, 0), (0, 6)], [(4, 0), (4, 6)], [(0, 3), (4, 3)]],
    "J": [[(1, 0), (4, 0)], [(3, 0), (3, 5), (2, 6), (1, 6), (0, 5)]],
    "K": [[(0, 0), (0, 6)], [(4, 0), (0, 3.5)], [(1.2, 2.8), (4, 6)]],
    "M": [[(0, 6), (0, 0), (2, 3), (4, 0), (4, 6)]],
    "N": [[(0, 6), (0, 0), (4, 6), (4, 0)]],
    "P": [[(0, 6), (0, 0), (3, 0), (4, 1), (4, 2), (3, 3), (0, 3)]],
    "R": [[(0, 6), (0, 0), (3, 0), (4, 1), (4, 2), (3, 3), (0, 3)], [(2, 3), (4, 6)]],
    "T": [[(0, 0), (4, 0)], [(2, 0), (2, 6)]],
    "U": [[(0, 0), (0, 5), (1, 6), (3, 6), (4, 5), (4, 0)]],
    "V": [[(0, 0), (2, 6), (4, 0)]],
    "W": [[(0, 0), (1, 6), (2, 2.5), (3, 6), (4, 0)]],
    "X": [[(0, 0), (4, 6)], [(4, 0), (0, 6)]],
    "Y": [[(0, 0), (2, 3), (4, 0)], [(2, 3), (2, 6)]],
    "3": [
        [(0, 1), (1, 0), (3, 0), (4, 1), (4, 2), (3, 3), (1.5, 3)],
        [(3, 3), (4, 4), (4, 5), (3, 6), (1, 6), (0, 5)],
    ],
    "4": [[(3, 6), (3, 0), (0, 4), (4, 4)]],
    "6": [[(3.5, 0.5), (2.5, 0), (1, 0), (0, 1.5), (0, 5), (1, 6), (3, 6), (4, 5), (4, 4), (3, 3), (1, 3), (0, 4)]],
    "7": [[(0, 0), (4, 0), (1.5, 6)]],
    "9": [[(4, 2), (3, 3), (1, 3), (0, 2), (0, 1), (1, 0), (3, 0), (4, 1), (4, 4.5), (3, 6), (1, 6), (0.5, 5.5)]],
}
assert set(GLYPHS) == set(ALPHABET)


@dataclass(frozen=True)
class _Pending:
    captcha_id: str
    solution: str
    expires: float  # time.monotonic()


class CaptchaStore:
    """The open captchas, in memory. One per player and challenge: a new one replaces the old."""

    def __init__(self, lifetime: float = LIFETIME_SECONDS):
        self.lifetime = lifetime
        self._pending: dict[tuple[str, str], _Pending] = {}
        self._lock = threading.Lock()

    def new(self, code: str, challenge_id: str) -> tuple[str, str]:
        """A new captcha: (captcha id, svg)."""
        solution = "".join(secrets.choice(ALPHABET) for _ in range(LENGTH))
        pending = _Pending(secrets.token_hex(8), solution, time.monotonic() + self.lifetime)
        with self._lock:
            self._pending[(code, challenge_id)] = pending
        return pending.captcha_id, draw(solution)

    def check(self, code: str, challenge_id: str, captcha_id: str, answer: str) -> bool:
        """True if the answer solves the open captcha. Every check uses it up, right or wrong,
        so one captcha cannot be guessed many times."""
        with self._lock:
            pending = self._pending.pop((code, challenge_id), None)
        if pending is None or pending.captcha_id != captcha_id or time.monotonic() > pending.expires:
            return False
        typed = "".join(answer.split()).upper()
        return hmac.compare_digest(typed.encode(), pending.solution.encode())


def draw(solution: str, rng: random.Random | None = None) -> str:
    """The SVG of a solution: strokes only, no text."""
    rng = rng or random.Random(secrets.randbits(64))
    paths = []
    cell = (WIDTH - 30) / len(solution)
    for i, char in enumerate(solution):
        center = (15 + cell * (i + 0.5) + rng.uniform(-3, 3), HEIGHT / 2 + rng.uniform(-8, 8))
        transform = _random_transform(rng)
        for stroke in GLYPHS[char]:  # every stroke its own colour and width, like the noise
            points = [_place(p, transform, center, rng) for p in stroke]
            paths.append(_path(points, _colour(rng), _width(rng)))
    for _ in range(3):  # curves across the whole captcha, as thick as the characters
        paths.append(_curve(rng))
    for _ in range(4):  # short strokes that look like parts of characters
        x, y = rng.uniform(10, WIDTH - 10), rng.uniform(15, HEIGHT - 15)
        a = rng.uniform(0, math.pi)
        length = rng.uniform(10, 22)
        end = (x + math.cos(a) * length, y + math.sin(a) * length)
        paths.append(_path([(x, y), end], _colour(rng), _width(rng)))
    rng.shuffle(paths)  # the order in the source says nothing about the characters
    dots = "".join(
        f'<circle cx="{rng.uniform(0, WIDTH):.1f}" cy="{rng.uniform(0, HEIGHT):.1f}" '
        f'r="{rng.uniform(0.8, 2.2):.1f}" fill="{_colour(rng)}"/>'
        for _ in range(45)
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" '
        f'viewBox="0 0 {WIDTH} {HEIGHT}">'
        f'<rect width="{WIDTH}" height="{HEIGHT}" fill="#f4f1ea"/>'
        f'{dots}{"".join(paths)}</svg>'
    )


# -- drawing helpers --


def _random_transform(rng: random.Random) -> tuple[float, float, float, float]:
    """A 2x2 matrix: scale, rotation (up to 30 degrees) and shear."""
    scale_x, scale_y = rng.uniform(5.2, 6.6), rng.uniform(5.6, 7.4)
    angle = math.radians(rng.uniform(-30, 30))
    shear = rng.uniform(-0.35, 0.35)
    cos, sin = math.cos(angle), math.sin(angle)
    # rotation * shear * scale
    a, b = scale_x, shear * scale_y
    c, d = 0.0, scale_y
    return (cos * a - sin * c, cos * b - sin * d, sin * a + cos * c, sin * b + cos * d)


def _place(point, transform, center, rng) -> tuple[float, float]:
    x = point[0] - 2 + rng.uniform(-0.3, 0.3)  # the glyph centred, every point moved a little
    y = point[1] - 3 + rng.uniform(-0.3, 0.3)
    m00, m01, m10, m11 = transform
    return center[0] + m00 * x + m01 * y, center[1] + m10 * x + m11 * y


def _path(points, colour: str, width: float) -> str:
    d = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in points)
    return (
        f'<path d="{d}" fill="none" stroke="{colour}" stroke-width="{width:.1f}" '
        'stroke-linecap="round" stroke-linejoin="round"/>'
    )


def _curve(rng: random.Random) -> str:
    y = [rng.uniform(10, HEIGHT - 10) for _ in range(4)]
    d = (
        f"M0 {y[0]:.1f} C{WIDTH / 3:.1f} {y[1]:.1f} {2 * WIDTH / 3:.1f} {y[2]:.1f} "
        f"{WIDTH:.1f} {y[3]:.1f}"
    )
    return (
        f'<path d="{d}" fill="none" stroke="{_colour(rng)}" '
        f'stroke-width="{_width(rng):.1f}" stroke-linecap="round"/>'
    )


def _colour(rng: random.Random) -> str:
    """A dark colour, so characters and noise look the same."""
    return "#{:02x}{:02x}{:02x}".format(*(rng.randint(20, 110) for _ in range(3)))


def _width(rng: random.Random) -> float:
    """A stroke width, the same range for characters and noise."""
    return rng.uniform(2.4, 3.4)

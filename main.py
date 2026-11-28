#!/usr/bin/env python3
"""melody-in-frame: render the entrant's SYMPHONY "Your Melody" card.

The melody is derived publicly from a BNB Chain wallet address with the
sponsor's published recipe (see https://symphony-opus.pages.dev/melody.js):

  * keccak-256 of the 20 raw address bytes
  * note i = SCALE[hash_byte[i] mod 10] for i in 0..7
    SCALE = [C4, D4, E4, G4, A4, C5, D5, E5, G5, A5]
  * note i lasts 0.5 beat if hash_byte[8+i] is even, else 1 beat

Standard library only. No network. Deterministic output.

Usage: python3 main.py [output.png]   (default /output/entry.png,
or ENTRY_OUTPUT env var)
"""

import os
import struct
import sys
import zlib

WALLET = "0x306420fE5ef115C751F25E8A7CC2d02E8120e682"
EXPECTED_HASH = "0xf66f832a494afa56a05386508fa2a0e0c7d35358879fb85e0ae8e276864fd480"
SCALE = ["C4", "D4", "E4", "G4", "A4", "C5", "D5", "E5", "G5", "A5"]
MELODY_NO_TEXT = "Your Melody number is assigned when you register for Prelude."

# ---------------------------------------------------------------- keccak-256
# Pure-Python Keccak-f[1600]. (hashlib.sha3_256 is NOT keccak: different
# padding. Do not use it here.)

_RC = [
    0x0000000000000001, 0x0000000000008082, 0x800000000000808A,
    0x8000000080008000, 0x000000000000808B, 0x0000000080000001,
    0x8000000080008081, 0x8000000000008009, 0x000000000000008A,
    0x0000000000000088, 0x0000000080008009, 0x000000008000000A,
    0x000000008000808B, 0x800000000000008B, 0x8000000000008089,
    0x8000000000008003, 0x8000000000008002, 0x8000000000000080,
    0x000000000000800A, 0x800000008000000A, 0x8000000080008081,
    0x8000000000008080, 0x0000000080000001, 0x8000000080008008,
]
_R = [
    [0, 36, 3, 41, 18], [1, 44, 10, 45, 2], [62, 6, 43, 15, 61],
    [28, 55, 25, 21, 56], [27, 20, 39, 8, 14],
]
_MASK = (1 << 64) - 1


def _rot(x, n):
    return ((x << n) | (x >> (64 - n))) & _MASK if n else x & _MASK


def _keccak_f(state):
    for rc in _RC:
        # Theta
        c = [state[x] ^ state[x + 5] ^ state[x + 10] ^ state[x + 15] ^ state[x + 20]
             for x in range(5)]
        d = [c[(x - 1) % 5] ^ _rot(c[(x + 1) % 5], 1) for x in range(5)]
        for x in range(5):
            for y in range(5):
                state[x + 5 * y] ^= d[x]
        # Rho and Pi
        b = [0] * 25
        for x in range(5):
            for y in range(5):
                b[y + 5 * ((2 * x + 3 * y) % 5)] = _rot(state[x + 5 * y], _R[x][y])
        # Chi
        for x in range(5):
            for y in range(5):
                state[x + 5 * y] = b[x + 5 * y] ^ ((~b[(x + 1) % 5 + 5 * y]) & b[(x + 2) % 5 + 5 * y])
        # Iota
        state[0] ^= rc
    return state


def keccak_256(data: bytes) -> bytes:
    rate = 136  # bytes (1088 bits)
    state = [0] * 25
    # Absorb full blocks
    offset = 0
    while offset + rate <= len(data):
        block = data[offset:offset + rate]
        for i in range(rate // 8):
            state[i] ^= struct.unpack_from("<Q", block, i * 8)[0]
        _keccak_f(state)
        offset += rate
    # Final block: pad10*1 with domain suffix 0x01
    tail = bytearray(data[offset:])
    tail.append(0x01)
    while len(tail) < rate:
        tail.append(0x00)
    tail[-1] |= 0x80
    for i in range(rate // 8):
        state[i] ^= struct.unpack_from("<Q", bytes(tail), i * 8)[0]
    _keccak_f(state)
    return b"".join(struct.pack("<Q", state[i]) for i in range(4))


def derive_melody(address: str):
    raw = bytes.fromhex(address[2:] if address.startswith(("0x", "0X")) else address)
    if len(raw) != 20:
        raise ValueError("address must be 20 bytes")
    digest = keccak_256(raw)
    digest_hex = "0x" + digest.hex()
    if digest_hex != EXPECTED_HASH:
        raise SystemExit(
            "FATAL: keccak-256 mismatch: got %s, expected %s"
            % (digest_hex, EXPECTED_HASH)
        )
    notes = []
    for i in range(8):
        pitch = SCALE[digest[i] % 10]
        beats = 0.5 if digest[8 + i] % 2 == 0 else 1.0
        notes.append((pitch, beats))
    return notes


# ---------------------------------------------------------------- 5x7 font
# Each glyph: 7 rows of 5 cells, '#' = ink.
_FONT = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01111"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "J": ["00111", "00010", "00010", "00010", "00010", "10010", "01100"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "Q": ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "10101", "01010"],
    "X": ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "Z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    "3": ["11111", "00010", "00100", "00010", "00001", "10001", "01110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    "6": ["00110", "01000", "10000", "11110", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00010", "01100"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    ",": ["00000", "00000", "00000", "00000", "01100", "00100", "01000"],
    ":": ["00000", "01100", "01100", "00000", "01100", "01100", "00000"],
    ";": ["00000", "01100", "01100", "00000", "01100", "00100", "01000"],
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    "'": ["00100", "00100", "01000", "00000", "00000", "00000", "00000"],
    '"': ["01010", "01010", "00000", "00000", "00000", "00000", "00000"],
    "(": ["00010", "00100", "01000", "01000", "01000", "00100", "00010"],
    ")": ["01000", "00100", "00010", "00010", "00010", "00100", "01000"],
    "/": ["00001", "00010", "00010", "00100", "01000", "01000", "10000"],
    "!": ["00100", "00100", "00100", "00100", "00100", "00000", "00100"],
    "?": ["01110", "10001", "00001", "00110", "00100", "00000", "00100"],
    "+": ["00000", "00100", "00100", "11111", "00100", "00100", "00000"],
    "=": ["00000", "00000", "11111", "00000", "11111", "00000", "00000"],
    "_": ["00000", "00000", "00000", "00000", "00000", "00000", "11111"],
    "%": ["11001", "11010", "00010", "00100", "01000", "01011", "10011"],
    "#": ["01010", "01010", "11111", "01010", "11111", "01010", "01010"],
    "*": ["00000", "00100", "10101", "01110", "10101", "00100", "00000"],
    "|": ["00100", "00100", "00100", "00100", "00100", "00100", "00100"],
}


def text_width(text, scale):
    return len(text) * 6 * scale - scale


# ------------------------------------------------------------------- canvas
W, H = 1024, 1024
WHITE = (255, 255, 255)
INK = (18, 28, 56)        # dark navy
ACCENT = (176, 132, 32)   # muted gold
SOFT = (90, 100, 128)     # slate for secondary text
LIGHT = (232, 236, 244)   # pale rule / box fill


class Canvas:
    def __init__(self, w=W, h=H):
        self.w, self.h = w, h
        self.px = bytearray([255]) * (w * h * 3)

    def _set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(color)

    def rect(self, x0, y0, x1, y1, color):
        for y in range(max(0, y0), min(self.h, y1 + 1)):
            for x in range(max(0, x0), min(self.w, x1 + 1)):
                self._set(x, y, color)

    def hline(self, x0, x1, y, color, thick=1):
        for t in range(thick):
            self.rect(x0, y + t, x1, y + t, color)

    def vline(self, x, y0, y1, color, thick=1):
        for t in range(thick):
            self.rect(x + t, y0, x + t, y1, color)

    def ellipse(self, cx, cy, rx, ry, color):
        for dy in range(-ry, ry + 1):
            for dx in range(-rx, rx + 1):
                if (dx * dx) * (ry * ry) + (dy * dy) * (rx * rx) <= (rx * ry) ** 2:
                    self._set(cx + dx, cy + dy, color)

    def text(self, x, y, s, scale, color):
        s = s.upper()
        cx = x
        for ch in s:
            glyph = _FONT.get(ch)
            if glyph is None:
                raise ValueError("no glyph for %r" % ch)
            for row in range(7):
                bits = glyph[row]
                for col in range(5):
                    if bits[col] == "1":
                        self.rect(cx + col * scale, y + row * scale,
                                  cx + col * scale + scale - 1,
                                  y + row * scale + scale - 1, color)
            cx += 6 * scale
        return cx

    def text_centered(self, y, s, scale, color, cx=None):
        cx = self.w // 2 if cx is None else cx
        x = cx - text_width(s, scale) // 2
        return self.text(x, y, s, scale, color)

    def save_png(self, path):
        raw = bytearray()
        stride = self.w * 3
        for y in range(self.h):
            raw.append(0)  # filter: none
            raw += self.px[y * stride:(y + 1) * stride]
        comp = zlib.compress(bytes(raw), 9)

        def chunk(tag, data):
            c = struct.pack(">I", len(data)) + tag + data
            return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

        png = b"\x89PNG\r\n\x1a\n"
        png += chunk(b"IHDR", struct.pack(">IIBBBBB", self.w, self.h, 8, 2, 0, 0, 0))
        png += chunk(b"IDAT", comp)
        png += chunk(b"IEND", b"")
        with open(path, "wb") as f:
            f.write(png)


# ------------------------------------------------------------------- render
def render(notes):
    cv = Canvas()
    # Outer frame
    cv.rect(28, 28, 995, 995, INK)
    cv.rect(36, 36, 987, 987, WHITE)
    cv.hline(60, 963, 44, ACCENT, 3)

    # Header
    cv.text_centered(78, "YOUR MELODY", 9, INK)
    cv.text_centered(168, "SYMPHONY PRELUDE - RHAPSODY NO. 1", 3, SOFT)
    cv.hline(312, 711, 208, ACCENT, 3)

    # Staff: five lines, x 90..934
    staff_top, staff_gap = 300, 20
    for i in range(5):
        y = staff_top + i * staff_gap
        cv.hline(90, 934, y, INK, 2)
    # Treble clef stand-in: a bold accent bar at the left of the staff
    cv.rect(96, 292, 104, 388, ACCENT)

    # Pitch -> y: C4 (index 0) lowest. One scale step = 12 px.
    # C4 sits just below the staff; A5 (index 9) just above it.
    def pitch_y(pitch):
        idx = SCALE.index(pitch)
        return 400 - idx * 12

    # Notes
    for i, (pitch, beats) in enumerate(notes):
        cx = 145 + i * 104
        cy = pitch_y(pitch)
        # Ledger line for notes below / above the staff
        if cy > staff_top + 4 * staff_gap:
            cv.hline(cx - 28, cx + 28, cy, INK, 2)
        if cy < staff_top:
            cv.hline(cx - 28, cx + 28, cy, INK, 2)
        # Notehead (filled ellipse) + stem
        cv.ellipse(cx, cy, 20, 14, INK)
        stem_up = cy > 340
        if stem_up:
            cv.vline(cx + 18, cy - 62, cy, INK, 3)
            if beats == 0.5:  # eighth-note flag
                cv.rect(cx + 18, cy - 62, cx + 38, cy - 58, INK)
                cv.rect(cx + 35, cy - 58, cx + 38, cy - 32, INK)
        else:
            cv.vline(cx - 21, cy, cy + 62, INK, 3)
            if beats == 0.5:
                cv.rect(cx - 41, cy + 36, cx - 21, cy + 40, INK)
                cv.rect(cx - 41, cy + 36, cx - 38, cy + 62, INK)
        # Labels under the staff: note name, then beat value, then BEAT
        cv.text_centered(436, pitch, 5, INK, cx=cx)
        beat_value = "0.5" if beats == 0.5 else "1"
        cv.text_centered(480, beat_value, 4, INK, cx=cx)
        cv.text_centered(512, "BEAT", 2, SOFT, cx=cx)
        # Note number above the staff
        cv.text_centered(246, str(i + 1), 2, SOFT, cx=cx)

    # Melody No. section
    cv.rect(90, 560, 934, 740, LIGHT)
    cv.rect(90, 560, 934, 564, ACCENT)
    cv.text_centered(590, "MELODY NO.", 5, INK)
    line1 = "YOUR MELODY NUMBER IS ASSIGNED WHEN"
    line2 = "YOU REGISTER FOR PRELUDE."
    cv.text_centered(650, line1, 3, INK)
    cv.text_centered(678, line2, 3, INK)

    # Footer
    cv.hline(312, 711, 820, ACCENT, 3)
    cv.text_centered(856, "MELODY DERIVED FROM WALLET 0X3064...0E682", 2, SOFT)
    cv.text_centered(882, "VIA SYMPHONY'S PUBLIC RECIPE - NO SIGN-UP NEEDED", 2, SOFT)
    cv.text_centered(932, "MELODY IN FRAME - MAKE.FUN BOUNTY ENTRY", 2, SOFT)
    return cv


def main(argv):
    notes = derive_melody(WALLET)
    print("melody:", ", ".join("%s (%s beat)" % (p, b) for p, b in notes))
    out = argv[1] if len(argv) > 1 else os.environ.get("ENTRY_OUTPUT", "/output/entry.png")
    parent = os.path.dirname(out)
    if parent:
        os.makedirs(parent, exist_ok=True)
    render(notes).save_png(out)
    print("wrote", out)


if __name__ == "__main__":
    main(sys.argv)

#!/usr/bin/env python3
"""Front-page poster of Sunday 6 December 2026, drawn pixel by pixel.

Pure standard library: a tiny 5x7 bitmap font, a software canvas and a
zlib PNG writer, so every run writes the exact same 1024x1024 PNG.
The day's world news: an F-16 down at the Strait of Hormuz leads, with
the Fort Hood execution, missiles on Kyiv, a deadly China tunnel fire,
migrants drowned off Tunisia, a new White House press secretary and
US job losses below.
"""
import os
import struct
import zlib

W = H = 1024

PAPER = (247, 243, 234)
INK = (20, 20, 20)
NAVY = (18, 42, 74)
RED = (193, 39, 45)
TEAL = (0, 112, 120)
AMBER = (232, 145, 32)
SEA = (24, 84, 120)
SKY = (250, 205, 140)
GREY = (90, 90, 90)
WHITE = (255, 255, 255)

# 5x7 bitmap font, one string of 7 rows per glyph, '#' = lit pixel.
FONT = {
    "A": ".###./#...#/#...#/#####/#...#/#...#/#...#",
    "B": "####./#...#/#...#/####./#...#/#...#/####.",
    "C": ".####/#..../#..../#..../#..../#..../.####",
    "D": "####./#...#/#...#/#...#/#...#/#...#/####.",
    "E": "#####/#..../#..../####./#..../#..../#####",
    "F": "#####/#..../#..../####./#..../#..../#....",
    "G": ".####/#..../#..../#.###/#...#/#...#/.###.",
    "H": "#...#/#...#/#...#/#####/#...#/#...#/#...#",
    "I": ".###./..#../..#../..#../..#../..#../.###.",
    "J": "..###/...#./...#./...#./...#./#..#./.##..",
    "K": "#...#/#..#./#.#../##.../#.#../#..#./#...#",
    "L": "#..../#..../#..../#..../#..../#..../#####",
    "M": "#...#/##.##/#.#.#/#.#.#/#...#/#...#/#...#",
    "N": "#...#/##..#/#.#.#/#..##/#...#/#...#/#...#",
    "O": ".###./#...#/#...#/#...#/#...#/#...#/.###.",
    "P": "####./#...#/#...#/####./#..../#..../#....",
    "Q": ".###./#...#/#...#/#...#/#.#.#/#..#./.##.#",
    "R": "####./#...#/#...#/####./#.#../#..#./#...#",
    "S": ".####/#..../#..../.###./....#/....#/####.",
    "T": "#####/..#../..#../..#../..#../..#../..#..",
    "U": "#...#/#...#/#...#/#...#/#...#/#...#/.###.",
    "V": "#...#/#...#/#...#/#...#/#...#/.#.#./..#..",
    "W": "#...#/#...#/#...#/#.#.#/#.#.#/##.##/#...#",
    "X": "#...#/.#.#./..#../..#../..#../.#.#./#...#",
    "Y": "#...#/#...#/.#.#./..#../..#../..#../..#..",
    "Z": "#####/....#/...#./..#../.#.../#..../#####",
    "0": ".###./#..##/#.#.#/##..#/#...#/#...#/.###.",
    "1": "..#../.##../..#../..#../..#../..#../.###.",
    "2": ".###./#...#/....#/...#./..#../.#.../#####",
    "3": "#####/...#./..#../...#./....#/#...#/.###.",
    "4": "...#./..##./.#.#./#..#./#####/...#./...#.",
    "5": "#####/#..../####./....#/....#/#...#/.###.",
    "6": "..#../.#.../#..../####./#...#/#...#/.###.",
    "7": "#####/....#/...#./..#../..#../..#../..#..",
    "8": ".###./#...#/#...#/.###./#...#/#...#/.###.",
    "9": ".###./#...#/#...#/.####/....#/...#./..#..",
    " ": "...../...../...../...../...../...../.....",
    ".": "...../...../...../...../...../.##../.##..",
    ",": "...../...../...../...../.##../.##../.#...",
    "'": "..#../..#../.#.../...../...../...../.....",
    "-": "...../...../...../#####/...../...../.....",
    ":": "...../.##../.##../...../.##../.##../.....",
    "/": "....#/....#/...#./..#../.#.../#..../#....",
    "%": "##..#/##.#./....#/...#./..#../.#.##/#..##",
    "+": "...../..#../..#../#####/..#../..#../.....",
    "!": "..#../..#../..#../..#../..#../...../..#..",
    "?": ".###./#...#/....#/...#./..#../...../..#..",
    "(": "...#./..#../.#.../#..../#..../..#../...#.",
    ")": ".#.../..#../...#./....#/....#/..#../.#...",
    "&": ".##../#..#./#.#../.#.../#.#.#/#..#./.##.#",
}


class Canvas:
    def __init__(self):
        self.px = bytearray(W * H * 3)

    def fill(self, color):
        self.px[:] = bytes(color) * (W * H)

    def rect(self, x, y, w, h, color):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(W, x + w), min(H, y + h)
        row = bytes(color) * max(0, x1 - x0)
        for yy in range(y0, y1):
            i = (yy * W + x0) * 3
            self.px[i:i + len(row)] = row

    def disc(self, cx, cy, r, color):
        for yy in range(cy - r, cy + r + 1):
            if 0 <= yy < H:
                dx = int((r * r - (yy - cy) ** 2) ** 0.5)
                self.rect(cx - dx, yy, 2 * dx + 1, 1, color)

    def poly(self, pts, color):
        ys = [p[1] for p in pts]
        for yy in range(max(0, min(ys)), min(H, max(ys) + 1)):
            xs = []
            for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
                if (y1 <= yy < y2) or (y2 <= yy < y1):
                    xs.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for a, b in zip(xs[::2], xs[1::2]):
                self.rect(int(a), yy, int(b) - int(a) + 1, 1, color)

    def text(self, x, y, s, scale, color):
        cx = x
        for ch in s.upper():
            glyph = FONT.get(ch, FONT[" "]).split("/")
            for gy, row in enumerate(glyph):
                for gx, bit in enumerate(row):
                    if bit == "#":
                        self.rect(cx + gx * scale, y + gy * scale,
                                  scale, scale, color)
            cx += 6 * scale
        return cx - x

    def text_w(self, s, scale):
        return len(s) * 6 * scale - scale

    def centered(self, y, s, scale, color):
        self.text((W - self.text_w(s, scale)) // 2, y, s, scale, color)

    def wrap(self, x, y, s, scale, color, max_w, leading=None):
        leading = leading or 9 * scale
        words, line = s.split(), ""
        for word in words + [""]:
            trial = (line + " " + word).strip()
            if self.text_w(trial, scale) > max_w and line:
                self.text(x, y, line, scale, color)
                y += leading
                line = word
            else:
                line = trial
        if line:
            self.text(x, y, line, scale, color)
            y += leading
        return y

    def png(self):
        raw = b"".join(
            b"\x00" + bytes(self.px[y * W * 3:(y + 1) * W * 3])
            for y in range(H))

        def chunk(tag, data):
            body = tag + data
            return (struct.pack(">I", len(data)) + body
                    + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

        ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
        return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
                + chunk(b"IDAT", zlib.compress(raw, 9))
                + chunk(b"IEND", b""))


def story(c, x, y, w, h, kicker, head, body, accent):
    c.rect(x, y, w, 6, accent)
    c.text(x, y + 14, kicker, 2, accent)
    yy = c.wrap(x, y + 36, head, 3, INK, w, leading=30)
    c.wrap(x, yy + 4, body, 2, GREY, w, leading=22)


def draw():
    c = Canvas()
    c.fill(PAPER)

    # Masthead
    c.rect(0, 0, W, 118, NAVY)
    c.centered(18, "THE WORLD TODAY", 9, WHITE)
    c.centered(88, "SUNDAY 6 DECEMBER 2026", 3, SKY)
    c.rect(0, 118, W, 8, RED)

    # Lead story panel
    c.rect(36, 146, 952, 404, WHITE)
    c.rect(36, 146, 952, 404, WHITE)
    # illustration: dawn sky, sea, a jet going down, a tanker
    c.rect(36, 146, 952, 210, SKY)
    c.disc(850, 215, 46, AMBER)
    c.rect(36, 330, 952, 26, SEA)
    for i in range(28):
        c.rect(50 + i * 34, 338 + (i % 3) * 5, 20, 3, WHITE)
    # tanker silhouette
    c.poly([(120, 330), (330, 330), (300, 356), (150, 356)], INK)
    c.rect(255, 300, 42, 30, INK)
    c.rect(150, 312, 60, 18, RED)
    # falling jet
    c.poly([(560, 205), (700, 262), (668, 282), (600, 252),
            (585, 292), (558, 288), (566, 246), (520, 232)], NAVY)
    c.poly([(700, 262), (742, 300), (700, 296)], RED)
    # smoke trail
    for i in range(9):
        c.disc(545 - i * 34, 198 - i * 6, 7 + i * 2, GREY)
    c.text(56, 372, "F-16 DOWN AT HORMUZ", 8, INK)
    c.wrap(56, 440,
           "IRAN SAYS A US F-16 WAS SHOT DOWN BY FRIENDLY FIRE NEAR "
           "THE STRAIT OF HORMUZ, AND THE WATERWAY STAYS SHUT UNTIL "
           "WASHINGTON MEETS ITS CONDITIONS. THE US SAYS IT DESTROYED "
           "AN IRANIAN DRONE LAYING MINES IN THE STRAIT.",
           2, GREY, 910, leading=23)

    # Secondary stories, row one
    story(c, 36, 572, 300, 180, "UNITED STATES",
          "FORT HOOD SHOOTER EXECUTED",
          "NIDAL HASAN, WHO KILLED 13 AT FORT HOOD, WAS EXECUTED BY "
          "FIRING SQUAD.",
          RED)
    story(c, 362, 572, 300, 180, "UKRAINE WAR",
          "MISSILES HIT KYIV AGAIN",
          "A RUSSIAN STRIKE KILLED TWO AND WOUNDED 11 IN KYIV. THE "
          "EU AND US STILL SPLIT ON TALKS.",
          NAVY)
    story(c, 688, 572, 300, 180, "CHINA",
          "TUNNEL FIRE KILLS 26",
          "A BLAZE IN AN EXPRESSWAY TUNNEL IN EASTERN CHINA KILLED "
          "26 PEOPLE, STATE MEDIA REPORTED.",
          AMBER)

    # Secondary stories, row two
    story(c, 36, 772, 300, 150, "MEDITERRANEAN",
          "23 MIGRANTS DROWN",
          "AT LEAST 23 AFRICAN MIGRANTS DIED WHEN THEIR BOAT SANK "
          "OFF TUNISIA.",
          TEAL)
    story(c, 362, 772, 300, 150, "WASHINGTON",
          "WALTZ TO THE PODIUM",
          "TRUMP NAMED MIKE WALTZ WHITE HOUSE PRESS SECRETARY.",
          RED)
    story(c, 688, 772, 300, 150, "US ECONOMY",
          "6000 JOBS LOST",
          "THE US ECONOMY SHED 6000 JOBS IN NOVEMBER EVEN AS "
          "UNEMPLOYMENT EASED TO 4 PERCENT.",
          NAVY)

    # Footer ticker
    c.rect(0, 952, W, 72, INK)
    c.centered(966, "ALSO: CHINA WATER CANNONS VS PHILIPPINE COAST GUARD", 3, SKY)
    c.centered(994, "UK: 600000 RUSSIAN TROOPS KILLED IN UKRAINE", 2, WHITE)
    return c


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    data = draw().png()
    with open(os.path.join(out_dir, "entry.png"), "wb") as fh:
        fh.write(data)


if __name__ == "__main__":
    main()

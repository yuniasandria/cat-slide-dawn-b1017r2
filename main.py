"""World's worst alarm clock: it cranks the bed into a slide, and the
orange cat just slides down still asleep, hugging its pillow.

Stdlib-only, deterministic. Writes /output/entry.png (1024x1024).
Robust output: tries several locations, never crashes on one bad path.
"""
import math
import os
import struct
import sys
import zlib

S = 2            # supersample factor
W = 1024 * S
H = 1024 * S


def C(hexs):
    return (int(hexs[0:2], 16), int(hexs[2:4], 16), int(hexs[4:6], 16))


class Canvas:
    def __init__(self):
        self.px = bytearray(W * H * 3)

    def span(self, y, x0, x1, col):
        if y < 0 or y >= H:
            return
        x0 = max(0, int(x0))
        x1 = min(W - 1, int(x1))
        if x1 < x0:
            return
        i = (y * W + x0) * 3
        n = x1 - x0 + 1
        self.px[i:i + n * 3] = bytes(col) * n

    def vgrad(self, y0, y1, top, bot, band=16):
        y0, y1 = int(y0 * S), int(y1 * S)
        for y in range(y0, y1, band):
            t = (y - y0) / max(1, y1 - y0)
            col = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
            for yy in range(y, min(y + band, y1)):
                self.span(yy, 0, W - 1, col)

    def ellipse(self, cx, cy, rx, ry, col, rot=0.0):
        cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
        a = math.radians(rot)
        ca, sa = math.cos(a), math.sin(a)
        ext = math.sqrt((rx * ca) ** 2 + (ry * sa) ** 2)
        exty = math.sqrt((rx * sa) ** 2 + (ry * ca) ** 2)
        # quadratic coefficients for rotated ellipse, solved per scanline
        A = (ca / rx) ** 2 + (sa / ry) ** 2
        B = 2 * ca * sa * (1 / rx ** 2 - 1 / ry ** 2)
        Cc = (sa / rx) ** 2 + (ca / ry) ** 2
        for y in range(int(cy - exty), int(cy + exty) + 1):
            dy = y - cy
            # A dx^2 + B dx dy + Cc dy^2 = 1
            b = B * dy
            c = Cc * dy * dy - 1
            disc = b * b - 4 * A * c
            if disc < 0:
                continue
            r = math.sqrt(disc)
            self.span(y, cx + (-b - r) / (2 * A), cx + (-b + r) / (2 * A), col)

    def circle(self, cx, cy, r, col):
        self.ellipse(cx, cy, r, r, col)

    def ring(self, cx, cy, r, wdt, col, a0=0, a1=360):
        steps = max(24, int(abs(a1 - a0) * 1.2))
        for i in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * i / steps)
            self.circle(cx + r * math.cos(a), cy + r * math.sin(a), wdt / 2, col)

    def poly(self, pts, col):
        pts = [(x * S, y * S) for x, y in pts]
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.span(y, xs[i], xs[i + 1], col)

    def capsule(self, p1, p2, wdt, col):
        x1, y1 = p1[0] * S, p1[1] * S
        x2, y2 = p2[0] * S, p2[1] * S
        r = wdt * S / 2
        dx, dy = x2 - x1, y2 - y1
        ln = math.hypot(dx, dy) or 1
        steps = max(2, int(ln / max(1, r * 0.7)))
        for i in range(steps + 1):
            t = i / steps
            self.ellipse((x1 + dx * t) / S, (y1 + dy * t) / S, r / S, r / S, col)

    def curve(self, pts, wdt, col):
        for i in range(len(pts) - 1):
            self.capsule(pts[i], pts[i + 1], wdt, col)


def draw():
    cv = Canvas()
    ink = C("2b2440")
    # --- room ---
    cv.vgrad(0, 780, C("ffe3b3"), C("ffb98a"))
    cv.vgrad(780, 1024, C("b5794e"), C("8a5636"))
    for i in range(6):  # floor boards
        cv.capsule((0, 812 + i * 40), (1024, 796 + i * 40), 4, C("7a4a2e"))
    # window with dawn sun, top right
    cv.poly([(716, 70), (968, 70), (968, 330), (716, 330)], C("fff3d6"))
    cv.poly([(730, 84), (954, 84), (954, 316), (730, 316)], C("ffd98e"))
    cv.circle(888, 150, 46, C("ffdf6b"))
    cv.circle(888, 150, 34, C("fff0a0"))
    cv.capsule((842, 84), (842, 316), 12, C("fff3d6"))
    cv.capsule((730, 200), (954, 200), 12, C("fff3d6"))
    for a in (200, 235, 270, 305, 340):  # sun rays into room
        r = math.radians(a)
        cv.capsule((888 + 58 * math.cos(r), 150 + 58 * math.sin(r)),
                   (888 + 86 * math.cos(r), 150 + 86 * math.sin(r)), 9, C("ffb347"))
    # rug
    cv.ellipse(560, 940, 430, 62, C("7fb5a8"))
    cv.ellipse(560, 940, 350, 46, C("95c6ba"))

    # --- cushion pile at slide bottom (where the cat is heading) ---
    cv.ellipse(880, 856, 128, 58, C("e56b6f"))
    cv.ellipse(812, 820, 104, 52, C("f2a65a"))
    cv.ellipse(918, 798, 88, 46, C("7fb5a8"))
    cv.ellipse(852, 766, 72, 38, C("f7d08a"))

    # --- tilted bed = slide. Head end jacked high at left. ---
    # mattress slab from (150,470) down to (860,760)
    cv.poly([(150, 452), (868, 736), (852, 796), (134, 516)], C("fdf6ec"))
    cv.poly([(150, 452), (868, 736), (862, 762), (144, 482)], C("ffffff"))
    # blanket draped over the front edge of the slide, trailing behind cat
    cv.poly([(300, 528), (640, 662), (628, 742), (292, 612)], C("5b8e7d"))
    cv.poly([(300, 528), (640, 662), (636, 696), (296, 566)], C("6fa893"))
    for i in range(4):  # blanket stripes
        t = i / 4
        cv.capsule((356 + 250 * t, 566 + 98 * t), (350 + 250 * t, 640 + 98 * t), 11, C("f7d08a"))
    # bed frame + headboard (high left) + footboard (low right)
    cv.poly([(118, 300), (196, 322), (188, 540), (110, 520)], C("8a5636"))
    cv.poly([(132, 322), (182, 336), (176, 516), (126, 504)], C("a06a42"))
    cv.circle(156, 292, 26, C("8a5636"))
    cv.poly([(838, 690), (896, 712), (884, 852), (828, 832)], C("8a5636"))
    cv.circle(868, 682, 22, C("8a5636"))
    cv.capsule((150, 520), (140, 880), 26, C("7a4a2e"))     # head leg (long, jacked)
    cv.capsule((852, 800), (856, 900), 26, C("7a4a2e"))     # foot leg

    # --- scissor jack under the raised slide, clear of the clock ---
    cv.capsule((372, 884), (492, 604), 22, C("4a4e69"))
    cv.capsule((492, 884), (372, 604), 22, C("6c7194"))
    cv.circle(432, 744, 18, C("2b2440"))
    cv.poly([(342, 884), (524, 884), (524, 910), (342, 910)], C("2b2440"))
    cv.poly([(356, 580), (510, 642), (504, 670), (350, 610)], C("2b2440"))

    # --- alarm clock character, standing left, cranking the jack ---
    # crank wheel + handle, big in the foreground
    cv.ring(560, 818, 66, 18, C("c0392b"))
    cv.circle(560, 818, 18, C("2b2440"))
    for a in (20, 110, 200, 290):
        r = math.radians(a)
        cv.capsule((560, 818), (560 + 60 * math.cos(r), 818 + 60 * math.sin(r)), 12, C("c0392b"))
    cv.capsule((606, 768), (642, 738), 16, C("2b2440"))     # crank arm
    cv.circle(648, 734, 16, C("f2a65a"))                    # handle knob
    cv.capsule((560, 818), (492, 862), 14, C("4a4e69"))     # drive shaft to jack
    # legs / feet
    cv.capsule((238, 700), (222, 856), 24, ink)
    cv.capsule((322, 706), (356, 850), 24, ink)
    cv.ellipse(214, 866, 42, 17, C("c0392b"))
    cv.ellipse(368, 860, 42, 17, C("c0392b"))
    # body
    cv.circle(282, 560, 152, C("e56b6f"))
    cv.circle(282, 560, 152 - 0, C("e56b6f"))
    cv.ring(282, 560, 146, 10, C("c14a50"))
    cv.circle(282, 560, 124, C("fff8ea"))
    # bells + hammer (shaking)
    cv.ellipse(178, 408, 58, 40, C("f2c14e"), rot=-32)
    cv.ellipse(392, 400, 58, 40, C("f2c14e"), rot=32)
    cv.capsule((206, 438), (238, 478), 14, ink)
    cv.capsule((364, 432), (330, 476), 14, ink)
    cv.capsule((282, 452), (282, 414), 13, ink)
    cv.circle(282, 406, 19, C("c0392b"))
    for (x, y, a) in [(112, 372, 150), (128, 330, 120), (452, 360, 30), (442, 318, 60)]:
        r = math.radians(a)
        cv.capsule((x, y), (x + 34 * math.cos(r), y + 34 * math.sin(r)), 9, C("c0392b"))
    # tick dots (no numerals)
    for i in range(12):
        a = math.radians(i * 30)
        cv.circle(282 + 104 * math.sin(a), 560 - 104 * math.cos(a),
                  9 if i % 3 == 0 else 6, ink)
    # hands: both pointing up, trembling
    cv.capsule((282, 560), (270, 472), 15, ink)
    cv.capsule((282, 560), (316, 492), 12, C("c0392b"))
    cv.circle(282, 560, 14, ink)
    # straining face: squeezed eyes, open shouting mouth, sweat
    cv.curve([(216, 540), (238, 552), (260, 540)], 11, ink)
    cv.curve([(306, 540), (328, 552), (350, 540)], 11, ink)
    cv.ellipse(283, 622, 30, 38, ink)
    cv.ellipse(283, 640, 20, 20, C("e56b6f"))
    cv.ellipse(204, 600, 24, 15, C("f6b8a0"))
    cv.ellipse(362, 600, 24, 15, C("f6b8a0"))
    for (x, y) in [(150, 500), (126, 552), (424, 496), (448, 548)]:
        cv.poly([(x, y - 26), (x + 15, y + 12), (x - 15, y + 12)], C("6fc3df"))
        cv.circle(x, y + 12, 15, C("6fc3df"))
    # arms: both hauling on the crank handle
    cv.capsule((398, 620), (540, 690), 26, ink)
    cv.capsule((540, 690), (648, 734), 24, ink)
    cv.circle(648, 734, 20, C("fff8ea"))
    cv.capsule((182, 636), (360, 786), 24, ink)
    cv.capsule((360, 786), (600, 762), 22, ink)
    cv.circle(604, 762, 19, C("fff8ea"))

    # --- orange cat sliding down, fast asleep, hugging a pillow ---
    ang = 21  # slide angle
    # tail curling up behind the body, tip flopped over
    cv.curve([(468, 528), (420, 462), (428, 404), (472, 378)], 34, C("f08c2e"))
    cv.curve([(428, 404), (446, 386)], 36, C("d97316"))
    # body riding on the slide surface
    cv.ellipse(596, 566, 168, 92, C("f59e3c"), rot=ang)
    cv.ellipse(602, 590, 128, 66, C("fbb45e"), rot=ang)
    # back stripes
    for (x, y) in [(518, 500), (568, 522), (618, 544)]:
        cv.capsule((x, y), (x + 26, y + 44), 15, C("d97316"))
    # hind paw kicked up, still asleep
    cv.capsule((492, 586), (442, 636), 40, C("f59e3c"))
    cv.ellipse(434, 646, 34, 24, C("fbb45e"), rot=30)
    for i in range(3):
        cv.circle(414 + i * 20, 666 - i * 4, 9, C("f7a8b8"))
    # pillow clutched to chest
    cv.ellipse(706, 612, 96, 74, C("fdf6ec"), rot=ang)
    cv.ellipse(706, 612, 80, 60, C("ffffff"), rot=ang)
    cv.ring(706, 612, 30, 7, C("f2a8b8"))
    # front paws wrapped over pillow
    cv.capsule((654, 558), (712, 602), 38, C("f59e3c"))
    cv.ellipse(720, 608, 30, 23, C("fbb45e"), rot=ang)
    cv.capsule((666, 662), (730, 654), 36, C("f59e3c"))
    cv.ellipse(738, 652, 29, 22, C("fbb45e"), rot=ang)
    # head, cheek squished on pillow top
    cv.poly([(652, 414), (674, 478), (612, 474)], C("f08c2e"))   # ear L
    cv.poly([(762, 448), (742, 510), (698, 474)], C("f08c2e"))   # ear R
    cv.poly([(650, 434), (662, 468), (630, 466)], C("f7a8b8"))
    cv.poly([(750, 464), (740, 496), (716, 476)], C("f7a8b8"))
    cv.circle(688, 518, 88, C("f59e3c"))
    cv.ellipse(688, 554, 58, 42, C("fde8d2"))                    # muzzle
    for (x, y) in [(646, 448), (688, 438), (730, 452)]:          # head stripes
        cv.capsule((x, y), (x, y + 30), 13, C("d97316"))
    # closed happy eyes, tiny nose, sleepy smile
    cv.curve([(618, 518), (640, 530), (662, 518)], 10, ink)
    cv.curve([(706, 518), (728, 530), (750, 518)], 10, ink)
    cv.poly([(674, 552), (702, 552), (688, 568)], C("e56b8a"))
    cv.curve([(688, 568), (674, 584), (656, 580)], 8, ink)
    cv.curve([(688, 568), (702, 584), (720, 580)], 8, ink)
    cv.ellipse(612, 554, 22, 14, C("f6a97e"))
    cv.ellipse(764, 554, 22, 14, C("f6a97e"))
    for sgn in (-1, 1):  # whiskers
        for dy in (-12, 2, 16):
            cv.capsule((688 + sgn * 52, 556 + dy), (688 + sgn * 118, 548 + dy * 2), 5, C("fff3e0"))
    # sleep bubbles drifting up (no letters)
    for (x, y, r) in [(794, 432, 13), (830, 386, 19), (874, 330, 27)]:
        cv.ring(x, y, r, 7, C("bfe3f2"))
    # motion streaks behind cat, below the body line
    for (x, y, ln) in [(404, 612, 90), (440, 664, 110)]:
        cv.capsule((x, y), (x + ln, y + ln * 0.38), 10, C("ffffff"))
    return cv


def png_bytes(cv):
    # box-downsample S x S, then encode PNG (filter 0 rows)
    out_w, out_h = 1024, 1024
    raw = bytearray()
    px = cv.px
    for y in range(out_h):
        raw.append(0)
        base = (y * S) * W * 3
        for x in range(out_w):
            r = g = b = 0
            for dy in range(S):
                i = base + dy * W * 3 + x * S * 3
                for dx in range(S):
                    j = i + dx * 3
                    r += px[j]
                    g += px[j + 1]
                    b += px[j + 2]
            n = S * S
            raw += bytes((r // n, g // n, b // n))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", out_w, out_h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    data = png_bytes(draw())
    here = os.path.dirname(os.path.abspath(__file__))
    candidates = []
    env = os.environ.get("ENTRY_OUT")
    if env:
        candidates.append(env)
    candidates += [
        "/output/entry.png",
        os.path.join(os.getcwd(), "entry.png"),
        os.path.join(here, "entry.png"),
        "/tmp/entry.png",
    ]
    seen = set()
    ok = 0
    for path in candidates:
        if path in seen:
            continue
        seen.add(path)
        try:
            parent = os.path.dirname(path)
            if parent:
                os.makedirs(parent, exist_ok=True)
            with open(path, "wb") as f:
                f.write(data)
            ok += 1
        except Exception:
            pass  # one bad path must never kill the run
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

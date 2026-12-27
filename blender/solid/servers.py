"""벤더 서버 — Dell R760(2U) · HPE DL360 Gen11(1U) · Cisco C240 M7(2U).

배치는 예전 GLB 에 구워져 있던 정면·후면 사진의 픽셀 좌표를 옮겼다(사진은 이제 쓰지 않는다. FMS 에 등록된 실물 사진은 앱이 앞뒤로 덮는다).
상태를 꾸미지 않는다: LED 는 꺼진 렌즈 색이고 발광이 없다. 용량·와트 같은 글자도 넣지 않는다.
좌표: 랙 장비 규약대로 세로 가운데가 0, 정면 +Z. 귀 앞면은 랙의 U 표시 막대(z 406~412mm)보다 앞이어야 막대가 앞면을 가로지르지 않는다.
실행: python3 blender/solid/servers.py public/models [이름 …]
"""
import math
import os
import sys

from kit import Model, srgb

FRONT = 417.5                                                                  # 귀 앞면 z(mm)
COLORS = {k: srgb(v) for k, v in dict(
    black='#08090A', pit='#020303', plastic='#131416', plastic2='#1B1D1F', panel='#26282B', panel2='#303336', edge='#4A4E54',
    steel='#A9AEB2', steel2='#BCC1C4', steel3='#858B90', chrome='#CDD1D4', orange='#C24E1C', blue='#6FA3DC', vga='#2F58B5',
    ledblue='#27344A', lensg='#2C4A34', lensr='#40231C', white='#AEB2B6', clear='#A6AEB2', gold='#A98A3C',
    maroon='#5E2436', maroonE='#8A4358', sky='#5AA3BF', bezel='#9DA1A4', bezelE='#C2C5C7', web='#63686C', green='#4C8A3A', serial='#2F5A48').items()}


class Side:
    """사진 픽셀(x 오른쪽, y 아래) + 바깥으로 d(mm). sx·sy 는 mm/px."""
    def __init__(self, model, rear, depth, cx, cy, sx, sy):
        self.m, self.rear, self.back, self.cx, self.cy, self.sx, self.sy = model, rear, FRONT - depth, cx, cy, sx, sy

    def p(self, x, y, d):
        u, v = (x - self.cx) * self.sx, (self.cy - y) * self.sy
        return (-u, v, self.back - d) if self.rear else (u, v, FRONT + d)

    def face(self, pts, color, mat='matte'):
        """pts 는 바깥에서 볼 때 반시계 방향."""
        self.m.add([self.p(*q) for q in pts], color, mat)

    def quad(self, x0, y0, x1, y1, d, color, mat='matte'):
        self.face([(x0, y1, d), (x1, y1, d), (x1, y0, d), (x0, y0, d)], color, mat)

    def walls(self, a, da, b, db, color, mat='matte'):
        (ax0, ay0, ax1, ay1), (bx0, by0, bx1, by1) = a, b
        f = lambda *q: self.face(q, color, mat)
        f((ax0, ay1, da), (ax1, ay1, da), (bx1, by1, db), (bx0, by1, db))
        f((ax1, ay1, da), (ax1, ay0, da), (bx1, by0, db), (bx1, by1, db))
        f((ax1, ay0, da), (ax0, ay0, da), (bx0, by0, db), (bx1, by0, db))
        f((ax0, ay0, da), (ax0, ay1, da), (bx0, by1, db), (bx0, by0, db))

    def box(self, x0, y0, x1, y1, d0, d1, color, mat='matte', c=0.0, edge=None, hole=None):
        """튀어나온 판. c = 모서리 깎기(mm) — 빛이 걸려 입체로 읽힌다."""
        cx, cy = c / self.sx, c / self.sy
        inner = (x0 + cx, y0 + cy, x1 - cx, y1 - cy)
        if d1 - c > d0:
            self.walls((x0, y0, x1, y1), d0, (x0, y0, x1, y1), d1 - c, color, mat)
        if c:
            self.walls((x0, y0, x1, y1), d1 - c, inner, d1, edge or color, mat)
        if hole: frame(self, inner, hole, d1, color, mat)
        else: self.quad(*inner, d1, color, mat)

    def pit(self, x0, y0, x1, y1, d0, d1, wall, floor, mat='matte'):
        """d0(앞) 에서 d1(안) 으로 파인 자리."""
        r = (x0, y0, x1, y1)
        self.walls(r, d0, r, d1, wall, mat)
        self.quad(*r, d1, floor, 'matte')

    def ring(self, x, y, r0, r1, d, color, mat='matte', n=16):
        ry = self.sx / self.sy
        q = lambda r, i: (x + r * math.cos(2 * math.pi * i / n), y - r * ry * math.sin(2 * math.pi * i / n), d)
        for i in range(n):
            if r0: self.face([q(r0, i), q(r1, i), q(r1, i + 1), q(r0, i + 1)], color, mat)
        if not r0: self.face([q(r1, i) for i in range(n)], color, mat)

    def disc(self, x, y, r, d0, d1, color, mat='matte', n=16, top=None):
        ry = self.sx / self.sy
        q = lambda i, d: (x + r * math.cos(2 * math.pi * i / n), y - r * ry * math.sin(2 * math.pi * i / n), d)
        for i in range(n): self.face([q(i, d0), q(i + 1, d0), q(i + 1, d1), q(i, d1)], color, mat)
        self.ring(x, y, 0, r, d1, top or color, mat, n)

    def holes(self, x0, y0, x1, y1, cols, rows, d, color='pit', fill=.66):
        px, py = (x1 - x0) / cols, (y1 - y0) / rows
        for i in range(cols):
            for j in range(rows):
                a, b = x0 + (i + .5) * px, y0 + (j + .5) * py
                self.quad(a - px * fill / 2, b - py * fill / 2, a + px * fill / 2, b + py * fill / 2, d, color)

    def grid(self, x0, y0, x1, y1, cols, rows, d0, d1, color, bar=.3):
        """살이 실제로 떠 있는 격자(뒤는 어두운 판)."""
        self.pit(x0, y0, x1, y1, d1, d0, 'black', 'pit')
        px, py = (x1 - x0) / cols, (y1 - y0) / rows
        for i in range(1, cols):
            a = x0 + i * px
            self.box(a - px * bar / 2, y0, a + px * bar / 2, y1, d1 - 1.6, d1, color)
        for j in range(1, rows):
            b = y0 + j * py
            self.quad(x0, b - py * bar / 2, x1, b + py * bar / 2, d1 + .02, color)

    def hexes(self, x0, y0, x1, y1, cols, d, color='pit', fill=.86, n=6, turn=.5):
        """엇갈린 벌집 구멍. 구멍 하나의 폭은 (x1-x0)/cols."""
        px = (x1 - x0) / cols; py = px * self.sx / self.sy * .866; r = px / 2 * fill / math.cos(math.pi / n)
        rows = max(1, round((y1 - y0) / py)); py = (y1 - y0) / rows
        for j in range(rows):
            for i in range(cols - j % 2):
                x, y = x0 + (i + .5 + (j % 2) / 2) * px, y0 + (j + .5) * py
                self.face([(x + r * math.cos(2 * math.pi * (k + turn) / n), y - r * self.sx / self.sy * math.sin(2 * math.pi * (k + turn) / n), d) for k in range(n)], color)


def stripes(s, x, y, size, d, color, down):
    """드라이브 라벨 자리의 줄 세 개 — 글자(SSD 등)는 FMS 가 주지 않은 사양이라 넣지 않는다."""
    for i in range(3):
        a = i * .9 * size
        s.quad(*((x, y + a, x + size, y + a + .5 * size) if down else (x + a, y, x + a + .5 * size, y + size)), d, color)


def frame(s, outer, inner, d, color, mat='matte'):
    """가운데가 뚫린 앞판."""
    x0, y0, x1, y1 = outer; a0, b0, a1, b1 = inner
    s.quad(x0, y0, x1, b0, d, color, mat); s.quad(x0, b1, x1, y1, d, color, mat)
    s.quad(x0, b0, a0, b1, d, color, mat); s.quad(a1, b0, x1, b1, d, color, mat)


def dell_front(s):
    # 귀(랙 고정부) — 위판, 아래 잠금 손잡이(가운데가 오목)
    for x0, x1, sign in ((40, 97, 1), (1951, 2008, -1)):
        s.box(x0, 24, x1, 209, -4, 6, 'plastic2', c=1.2, edge='edge')
        s.walls((x0, 212, x1, 370), -4, (x0, 212, x1, 370), 3, 'plastic')
        frame(s, (x0, 212, x1, 370), (x0 + 7, 240, x1 - 7, 362), 3, 'plastic2')
        s.pit(x0 + 7, 240, x1 - 7, 362, 3, -2, 'plastic', 'plastic')
        s.box(x0 + 2, 222, x1 - 2, 240, 3, 7, 'panel2', c=1.4, edge='edge')
    # 위아래 금속 테두리
    s.box(97, 21, 1951, 28, -4, 1.2, 'steel3', 'metal', c=.4, edge='chrome')
    s.box(97, 364, 1951, 371, -4, 1.2, 'steel3', 'metal', c=.4, edge='chrome')
    # 왼쪽 상태 표시 띠
    s.box(97, 28, 140, 364, -4, 0, 'black')
    s.box(118, 32, 138, 178, 0, 3, 'plastic', c=.8, edge='panel')
    s.box(123, 72, 133, 146, 3, 3.8, 'ledblue', c=.4, edge='edge')
    for y in (64, 86, 107, 127, 147): s.quad(109, y - 3, 114, y + 3, .3, 'steel3')
    s.box(140, 28, 160, 364, -4, 2, 'plastic', c=.6, edge='edge')
    # 드라이브 베이 두 묶음
    for x0, x1, first in ((160, 503, 183), (1543, 1885, 1572)):
        s.pit(x0, 28, x1, 364, 1, -5, 'black', 'pit')
        s.box(x0, 28, x1, 34, -5, .6, 'plastic2'); s.box(x0, 358, x1, 364, -5, .6, 'steel3', 'metal')
        for i in range(8):
            x = first + i * 41.75
            l, r = x - 17.5, x + 17.5
            s.box(l, 134, r, 350, -5, .8, 'plastic', c=.7, edge='edge')           # 드라이브 몸통
            s.box(l + 2, 42, r - 2, 131, -5, 3.4, 'plastic2', c=1.1, edge='edge')  # 열림 손잡이
            s.box(l + 5, 44, r - 5, 62, 3.4, 4.4, 'panel', c=.5, edge='edge')
            for k in range(3):                                                    # 주황 꺾쇠
                y = 76 + k * 11
                s.face([(x - 11, y + 13, 3.6), (x - 11, y + 7, 3.6), (x, y, 3.6), (x, y + 6, 3.6)][::-1], 'orange')
                s.face([(x, y + 6, 3.6), (x, y, 3.6), (x + 11, y + 7, 3.6), (x + 11, y + 13, 3.6)][::-1], 'orange')
            stripes(s, x - 5, 142, 10, 1, 'white', True)
            s.ring(x, 208, 0, 4, 1, 'lensr', n=8); s.ring(x, 240, 0, 4, 1, 'lensg', n=8)
            s.quad(x - 4, 262, x + 4, 298, 1, 'edge')
            s.box(l + 6, 322, r - 6, 344, .8, 1.8, 'plastic2', c=.4, edge='panel')
    # 흡기 판 세 장
    for x0, x1 in ((505, 848), (851, 1195), (1197, 1540)):
        a0, a1 = x0 + 50, x0 + 293
        s.walls((x0, 34, x1, 358), -4, (x0, 34, x1, 358), 0, 'panel')
        s.walls((x0, 34, x1, 358), 0, (x0 + 3, 37, x1 - 3, 355), .8, 'edge')
        frame(s, (x0 + 3, 37, x1 - 3, 355), (a0, 74, a1, 318), .8, 'panel')
        s.grid(a0, 74, a1, 318, 12, 11, -5, .8, 'panel2')
    s.quad(503, 28, 1543, 364, -4, 'black')
    # 오른쪽 조작부
    s.box(1885, 28, 1905, 364, -4, 2, 'plastic', c=.6, edge='edge')
    s.box(1905, 28, 1951, 364, -4, 1, 'black')
    s.box(1913, 37, 1944, 69, 1, 2.4, 'panel2', c=.6, edge='edge')
    s.ring(1928.5, 53, 6.5, 9, 2.5, 'lensg', n=16); s.quad(1927.3, 41, 1929.7, 53, 2.55, 'lensg')
    s.box(1911, 99, 1941, 158, 1, 1.8, 'steel', 'metal', c=.3, edge='chrome'); s.quad(1915, 105, 1937, 152, 1.9, 'pit')
    s.box(1920, 109, 1926, 148, 1.9, 2.2, 'white')
    s.holes(1910, 171, 1946, 193, 7, 4, 1.1)
    s.box(1920, 285, 1939, 323, 1, 1.8, 'steel', 'metal', c=.3, edge='chrome'); s.quad(1924, 291, 1935, 317, 1.9, 'pit')
    # VGA(오른쪽 귀)
    s.box(1959, 97, 1999, 168, 6, 7, 'steel', 'metal', c=.4, edge='chrome')
    s.quad(1966, 107, 1992, 158, 7.1, 'black')
    for i in range(3):
        for j in range(5): s.ring(1972 + i * 7, 114 + j * 9.4, 0, 1.8, 7.2, 'steel3', n=6)


def dell_rear(s):
    M = 'metal'
    s.quad(62, 15, 1985, 390, 0, 'steel', M)
    s.box(40, 14, 2010, 32, 0, 7, 'steel2', M, c=.6, edge='chrome')
    # 위쪽 확장 슬롯(좌·우)
    def slot(x0, y0, x1, y1, cols, d=1.6):
        s.box(x0, y0, x1, y1, 0, d, 'steel2', M, c=.6, edge='chrome')
        s.quad(x0 + 6, y0 + 4, x1 - 6, y1 - 4, d + .05, 'steel', M)
        s.holes(x0 + 9, y0 + 3, x1 - 9, y1 - 3, cols, 2, d + .35)
    for x0, x1, a0, a1 in ((100, 560, 168, 542), (1448, 1905, 1492, 1862)):
        s.box(x0, 38, x1, 204, 0, .8, 'steel2', M, c=.4, edge='chrome')
        slot(a0, 47, a1, 93, 15); slot(a0, 135, a1, 182, 15)
        s.holes(a0 + 14, 105, a1 - 14, 118, 12, 1, 1, fill=.55)
        for x in ((x0 + 50) if a0 < 1000 else (x1 - 22),):
            for y in (58, 80, 146, 168): s.quad(x - 8, y - 7, x + 8, y + 7, 1, 'pit')
    # 고정 나사(파랑)·분리 손잡이
    for x, y in ((62, 98), (770, 118), (1375, 135)):
        s.disc(x, y, 23, 0, 7, 'blue', n=14); s.ring(x, y, 0, 13, 7.2, 'steel2', M, n=12)
        s.quad(x - 8, y - 1.5, x + 8, y + 1.5, 7.4, 'black'); s.quad(x - 1.5, y - 8, x + 1.5, y + 8, 7.4, 'black')
    s.box(565, 170, 612, 200, 0, 4, 'blue', c=.8)
    for y in (66, 130): s.ring(590, y, 6, 11, .8, 'steel3', M, n=12)
    # 부팅 전용 SSD 두 개
    for x0, x1, flip in ((632, 683, 1), (693, 740, 0)):
        s.pit(x0 - 3, 58, x1 + 3, 192, .1, -.1, 'steel3', 'black')
        s.box(x0, 62, x1, 184, 0, 3, 'steel2', M, c=.6, edge='chrome')
        s.quad(x0 + 4, 66 if flip else 148, x1 - 4, 102 if flip else 180, 3.1, 'black')
        s.holes(x0 + 5, 106 if flip else 84, x1 - 5, 156 if flip else 144, 1, 5, 3.2, fill=.8)
        s.box(x0 + 3, 160 if flip else 62, x1 - 3, 176 if flip else 76, 3, 4.4, 'orange', c=.5)
    # 뒤쪽 드라이브 4개
    s.pit(850, 33, 1232, 202, 1.5, -.1, 'black', 'pit'); s.box(796, 33, 850, 203, 0, 1.5, 'steel2', M, c=.3); s.box(1232, 33, 1310, 203, 0, 1.5, 'steel2', M, c=.3)
    for i in range(4):
        y = 37 + i * 41.3
        s.box(860, y, 1228, y + 34, 0, 4, 'plastic', c=.9, edge='edge')
        s.box(862, y + 2, 972, y + 32, 4, 6, 'plastic2', c=.8, edge='edge')
        for k in range(3):
            x = 914 + k * 11
            s.face([(x + 11, y + 6, 6.2), (x + 5, y + 6, 6.2), (x - 2, y + 17, 6.2), (x + 4, y + 17, 6.2)], 'orange')
            s.face([(x + 4, y + 17, 6.2), (x - 2, y + 17, 6.2), (x + 5, y + 28, 6.2), (x + 11, y + 28, 6.2)], 'orange')
        stripes(s, 987, y + 11, 11, 4.2, 'white', False)
        s.ring(1059, y + 16, 0, 4, 4.2, 'lensr', n=8); s.ring(1095, y + 16, 0, 4, 4.2, 'lensg', n=8)
        s.quad(1112, y + 8, 1184, y + 25, 4.2, 'plastic2'); s.quad(1119, y + 14, 1157, y + 19, 4.3, 'steel3')
    s.box(1352, 33, 1398, 203, 0, 1, 'steel2', M, c=.3)
    for y in (48, 72, 98, 176): s.quad(1364, y - 8, 1381, y + 8, 1.1, 'pit')
    s.box(1928, 33, 1986, 210, 0, 3, 'steel2', M, c=.6, edge='chrome')
    for y in (72, 98): s.quad(1957, y - 8, 1973, y + 8, 3.1, 'pit')
    s.quad(1962, 132, 1974, 186, 3.1, 'steel3')
    # 전원 장치 두 개
    for x0, x1, fan, hx, ix0, ix1, ox0, ox1 in ((96, 474, 193, 262, 326, 446, 428, 456), (1572, 1962, 1676, 1768, 1804, 1926, 1924, 1952)):
        s.pit(x0 - 6, 210, x1 + 4, 388, .2, -.1, 'steel3', 'black')
        s.box(x0, 214, x1, 386, 0, 5, 'steel2', M, c=.8, edge='chrome')
        s.ring(fan, 302, 0, 83, 5.1, 'pit', n=24)
        s.ring(fan, 302, 78, 85, 5.5, 'steel3', M, n=24)
        for a in range(4):                                                        # 팬 살
            t = math.pi / 4 + a * math.pi / 2
            dx, dy, nx, ny = math.cos(t), math.sin(t), -math.sin(t) * 4, math.cos(t) * 4
            s.face([(fan + dx * 40 - nx, 302 - dy * 40 + ny, 5.6), (fan + dx * 82 - nx, 302 - dy * 82 + ny, 5.6),
                    (fan + dx * 82 + nx, 302 - dy * 82 - ny, 5.6), (fan + dx * 40 + nx, 302 - dy * 40 - ny, 5.6)], 'steel2', M)
        for a in range(7):                                                        # 날개
            t = a * 2 * math.pi / 7
            q = lambda r, o: (fan + r * math.cos(t + o), 302 - r * math.sin(t + o), 5.3)
            s.face([q(42, 0), q(76, .15), q(76, .55), q(42, .5)], 'plastic2')
        s.disc(fan, 302, 45, 5.2, 7, 'steel2', M, n=20)
        for x in (fan - 70, fan + 70):
            for y in (230, 374): s.ring(x, y, 0, 13, 5.6, 'black', n=10)
        s.pit(ix0, 226, ix1, 378, 5.4, 5.1, 'black', 'black'); s.box(ix0, 226, ix1, 378, 5, 6.2, 'plastic', c=.8, edge='panel2')
        s.quad(ix0 + 14, 244, ix1 - 16, 362, 6.3, 'pit')
        for x, y in ((ix0 + 38, 302), (ix0 + 76, 272), (ix0 + 76, 330)): s.box(x - 5, y - 10, x + 5, y + 10, 6.3, 8, 'steel', M)
        s.box(hx, 232, hx + 52, 252, 5, 22, 'clear', c=1.2); s.box(hx, 358, hx + 52, 378, 5, 22, 'clear', c=1.2)
        s.box(hx + 6, 234, hx + 46, 376, 17, 23, 'clear', c=1.6, edge='white')     # 손잡이
        s.box(ox0, 272, ox1, 338, 5, 9, 'orange', c=.9)
    # 가운데 확장 슬롯 + 고정 막대
    s.box(484, 212, 1564, 308, 0, 1, 'steel2', M, c=.4, edge='chrome')
    slot(640, 238, 888, 288, 10, 2); slot(962, 238, 1194, 288, 10, 2)
    s.holes(1362, 228, 1554, 306, 10, 3, 1.4)
    s.box(470, 203, 1362, 214, 1, 10, 'steel2', M, c=1, edge='chrome')
    for x0 in (484, 1280):
        s.box(x0, 214, x0 + 80, 300, 1, 5, 'steel', M, c=1, edge='chrome')
        s.disc(x0 + 40, 272, 16, 5, 7, 'steel2', M, n=12); s.quad(x0 + 31, 270, x0 + 49, 274, 7.2, 'black'); s.quad(x0 + 38, 263, x0 + 42, 281, 7.2, 'black')
    # 아래 포트 줄
    s.box(486, 312, 1564, 384, 0, 1.2, 'steel2', M, c=.4, edge='chrome')
    def rj45(x0, x1):
        s.box(x0, 322, x1, 378, 1.2, 2.4, 'steel', M, c=.4, edge='chrome'); s.quad(x0 + 6, 334, x1 - 6, 372, 2.5, 'pit')
        s.quad(x0 + 22, 326, x1 - 22, 336, 2.5, 'pit'); s.quad(x0 + 14, 362, x1 - 14, 369, 2.7, 'gold')
    rj45(560, 634); rj45(658, 736); rj45(1238, 1314)
    s.box(795, 316, 1114, 382, 1.2, 1.8, 'steel', M, c=.3, edge='chrome')
    for x0, x1 in ((850, 938), (975, 1062)):
        s.box(x0, 322, x1, 372, 1.8, 4, 'steel2', M, c=.5, edge='chrome'); s.quad(x0 + 6, 330, x1 - 6, 364, 4.1, 'pit'); s.quad(x0 + 14, 343, x1 - 14, 350, 4.3, 'edge')
    for x0, x1, n in ((806, 844, 3), (943, 971, 2), (1068, 1106, 3)): s.holes(x0, 320, x1, 372, n, 4, 2.1)
    for x in (512, 526, 766, 1140):
        for y in (330, 354): s.quad(x - 5, y - 8, x + 5, y + 8, 1.4, 'pit')
    s.disc(1197, 342, 15, 1.2, 3, 'steel3', M, n=14, top='chrome')
    for y in (317, 353):
        s.box(1332, y, 1391, y + 28, 1.2, 2.4, 'steel', M, c=.3, edge='chrome'); s.quad(1337, y + 4, 1386, y + 24, 2.5, 'pit'); s.quad(1342, y + 15, 1381, y + 21, 2.7, 'plastic2')
    s.box(1406, 326, 1550, 372, 1.2, 1.9, 'steel', M, c=.3, edge='chrome')
    s.box(1440, 328, 1518, 368, 1.9, 5, 'vga', c=.8)
    for j in range(3):
        for i in range(5): s.ring(1454 + i * 12.5, 338 + j * 10, 0, 2.4, 5.1, 'black', n=6)
    for x in (1420, 1535): s.disc(x, 348, 11, 1.9, 5, 'steel2', M, n=6)


def chassis(m, depth, half, lid='steel2'):
    """본체 — 윗덮개 이음매·잠금 손잡이, 옆면 레일."""
    w, h, z0, z1 = 217, half - .6, FRONT - 4, FRONT - depth
    q = lambda pts, c, mat='metal': m.add(pts, c, mat)
    q([(-w, h, z0), (w, h, z0), (w, h, z1), (-w, h, z1)], 'steel'); q([(-w, -h, z1), (w, -h, z1), (w, -h, z0), (-w, -h, z0)], 'steel3')
    q([(w, -h, z0), (w, -h, z1), (w, h, z1), (w, h, z0)], 'steel'); q([(-w, -h, z1), (-w, -h, z0), (-w, h, z0), (-w, h, z1)], 'steel')
    def plate(x0, x1, a, b, y0, y1, c, mat='metal'):
        q([(x0, y1, a), (x1, y1, a), (x1, y1, b), (x0, y1, b)], c, mat); q([(x0, y0, a), (x1, y0, a), (x1, y1, a), (x0, y1, a)], c, mat)
        q([(x1, y0, b), (x0, y0, b), (x0, y1, b), (x1, y1, b)], c, mat); q([(x1, y0, a), (x1, y0, b), (x1, y1, b), (x1, y1, a)], c, mat); q([(x0, y0, b), (x0, y0, a), (x0, y1, a), (x0, y1, b)], c, mat)
    plate(-w + 2, w - 2, z0 - 170, z1 + 4, h, h + .4, lid); plate(-40, 40, z0 - 300, z0 - 400, h + .4, h + .6, 'plastic2', 'matte')
    for a, b in ((-241, -w), (w, 241)): q([(b, -h, z0 - 1), (a, -h, z0 - 1), (a, h, z0 - 1), (b, h, z0 - 1)], 'steel3')      # 랙 고정 귀의 뒷면
    r = min(19, half - 6)
    for s in (-1, 1):                                                          # 슬라이드 레일
        for y, dx, c in ((r, 4.5, 'steel3'), (r * .58, 6.2, 'steel2')):
            x, a, b = s * (w + dx), z0 - 30, z1 + 50
            p = [(x, -y, a), (x, -y, b), (x, y, b), (x, y, a)]; q(p if s > 0 else p[::-1], c)
            for yy, up in ((y, 1), (-y, -1)):
                e = [(s * w, yy, a), (x, yy, a), (x, yy, b), (s * w, yy, b)]; q(e if s * up > 0 else e[::-1], c)
            e = [(s * w, -y, a), (x, -y, a), (x, y, a), (s * w, y, a)]; q(e if s > 0 else e[::-1], c)
            e = [(s * w, -y, b), (x, -y, b), (x, y, b), (s * w, y, b)]; q(e[::-1] if s > 0 else e, c)


def usb(s, x0, y0, x1, y1, d, tongue='vga'):
    s.box(x0, y0, x1, y1, d, d + 1.2, 'steel', 'metal', c=.3, edge='chrome'); s.quad(x0 + 6, y0 + 5, x1 - 6, y1 - 5, d + 1.3, 'pit')
    if x1 - x0 > y1 - y0: s.quad(x0 + 14, y0 + (y1 - y0) * .25, x1 - 14, y0 + (y1 - y0) * .5, d + 1.5, tongue)
    else: s.quad(x0 + (x1 - x0) * .3, y0 + 14, x0 + (x1 - x0) * .55, y1 - 14, d + 1.5, tongue)


def rj45(s, x0, y0, x1, y1, d):
    w, h = x1 - x0, y1 - y0
    s.box(x0, y0, x1, y1, d, d + 1.4, 'steel', 'metal', c=.4, edge='chrome'); s.quad(x0 + w * .15, y0 + h * .3, x1 - w * .15, y1 - h * .12, d + 1.5, 'pit'); s.quad(x0 + w * .33, y0 + h * .13, x1 - w * .33, y0 + h * .3, d + 1.5, 'pit')
    s.quad(x0 + w * .24, y1 - h * .24, x1 - w * .24, y1 - h * .14, d + 1.7, 'gold')
    for a in (.05, .87): s.quad(x0 + w * a, y0 + h * .14, x0 + w * (a + .08), y0 + h * .34, d + 1.5, 'lensg')


def dsub(s, x0, y0, x1, y1, d, color, pins):
    w, h, y = x1 - x0, y1 - y0, (y0 + y1) / 2
    s.box(x0, y0 + h * .12, x1, y1 - h * .12, d, d + .8, 'steel', 'metal', c=.3, edge='chrome')
    s.box(x0 + w * .23, y0 + h * .06, x1 - w * .23, y1 - h * .06, d + .8, d + 5, 'steel2', 'metal', c=.5, edge='chrome'); s.quad(x0 + w * .26, y0 + h * .16, x1 - w * .26, y1 - h * .16, d + 5.1, color)
    for j, n in enumerate(pins):
        for i in range(n): s.ring(x0 + w * (.5 + (i - (n - 1) / 2) * .082), y + h * .2 * (j - (len(pins) - 1) / 2), 0, w * .014, d + 5.2, 'gold', n=5)
    for x in (x0 + w * .11, x1 - w * .11): s.disc(x, y, w * .05, d + .8, d + 5, 'steel2', 'metal', n=6, top='chrome')


def psu_fan(s, x, y, r, d, hub=('steel2', 'steel2')):
    """전원 장치 팬: 우물 + 멈춘 날개 + 살 넷 + 가운데 판."""
    ry = s.sx / s.sy; q = lambda k, a, e: (x + k * math.cos(a), y - k * ry * math.sin(a), e)
    s.ring(x, y, 0, r, d, 'pit', n=24); s.ring(x, y, r, r * 1.1, d + .6, 'black', n=24)
    for i in range(7):
        a = 2 * math.pi * i / 7; s.face([q(r * .4, a - .2, d + .1), q(r * .95, a, d + .1), q(r * .95, a + .5, d + .6), q(r * .4, a + .4, d + .6)], 'plastic2')
    for i in range(4):
        a = math.pi / 4 + i * math.pi / 2; e = .035; s.face([q(r * .4, a - e * 2, d + 2), q(r * 1.12, a - e, d + 2), q(r * 1.12, a + e, d + 2), q(r * .4, a + e * 2, d + 2)], 'chrome', 'metal')
    s.disc(x, y, r * .56, d + .6, d + 2.6, 'steel', 'metal', n=24, top=hub[1])
    if hub[0] != hub[1]: s.face([q(r * .52, math.pi * i / 12, d + 2.7) for i in range(13)], hub[0])


def inlet(s, x0, y0, x1, y1, d):
    """C14 전원 단자."""
    w, h = x1 - x0, y1 - y0; a, b, c, e = x0 + w * .16, y0 + h * .1, x1 - w * .14, y1 - h * .1; k = w * .16
    s.box(x0, y0, x1, y1, d, d + 2.4, 'plastic', c=.6, edge='panel2')
    s.face([(a, e, d + 2.5), (c - k, e, d + 2.5), (c, e - k * s.sx / s.sy, d + 2.5), (c, b + k * s.sx / s.sy, d + 2.5), (c - k, b, d + 2.5), (a, b, d + 2.5)], 'pit')
    for i, y in enumerate((.28, .5, .72)): xx = x0 + w * (.36 if i != 1 else .56); s.box(xx, y0 + h * y - h * .025, xx + w * .16, y0 + h * y + h * .025, d + 2.5, d + 4, 'steel2', 'metal')


def hpe_front(s):
    M = 'metal'
    s.quad(140, 8, 3790, 424, -4, 'black'); s.box(250, 402, 3500, 428, -4, .8, 'steel2', M, c=.3, edge='chrome'); s.box(250, 5, 2225, 12, -4, .6, 'panel', c=.2, edge='edge')
    def tray(x):
        for y in (65, 238): bay(x, y)
    def bay(x, y):
        z = 1.2
        s.box(x, y, x + 612, y + 147, -4, z, 'panel', c=.4, edge='edge')
        s.quad(x + 108, y + 9, x + 425, y + 138, z + .05, 'pit')                    # 손잡이 위아래의 깊은 틈
        s.face([(x + 84, y + 141, z + 1.6), (x + 112, y + 111, z + 1.6), (x + 112, y + 36, z + 1.6), (x + 84, y + 6, z + 1.6), (x + 6, y + 6, z + 1.6), (x + 6, y + 141, z + 1.6)], 'panel2')
        s.box(x + 32, y + 16, x + 98, y + 131, z + 1.6, z + 1.9, 'plastic', c=.2, edge='edge')
        for i, w in enumerate((40, 54, 54, 48)): s.quad(x + 40, y + 28 + i * 25, x + 40 + w, y + 33 + i * 25, z + 2, 'steel3')      # 글자 대신 줄
        s.box(x + 108, y + 38, x + 380, y + 109, z, z + 2.6, 'panel2', c=.7, edge='edge')
        s.face([(x + 376, y + 105, z + 2.2), (x + 422, y + 138, z + 2.2), (x + 422, y + 9, z + 2.2), (x + 376, y + 42, z + 2.2)], 'panel2')
        s.box(x + 422, y + 4, x + 446, y + 143, z, z + 2.8, 'plastic2', c=.5, edge='edge')
        s.quad(x + 456, y + 22, x + 568, y + 126, z + .05, 'pit'); s.quad(x + 462, y + 30, x + 500, y + 118, z + .2, 'web', M); s.box(x + 503, y + 30, x + 517, y + 118, z, z + 1.2, 'maroon', c=.3, edge='maroonE'); s.box(x + 536, y + 24, x + 562, y + 124, z, z + .8, 'plastic')
        s.quad(x + 583, y + 34, x + 596, y + 58, z + .2, 'ledblue'); s.quad(x + 583, y + 96, x + 596, y + 120, z + .2, 'lensg')
        s.box(x - 8, y - 2, x - 2, y + 149, -4, 1, 'steel2', M)
    for x in (280, 932, 1585): tray(x)
    for x in (2232, 2880): bay(x, 238)
    for i in range(36):                                                        # 위쪽 흡기 줄
        x = 272 + i * 53.6
        if 1090 < x < 1370: continue
        s.quad(x, 17, x + 46, 45, .1, 'pit'); s.box(x + 46, 14, x + 53.6, 48, -4, .8, 'panel2')
    s.box(1113, 8, 1185, 34, -2, 2, 'steel2', c=.4, edge='chrome'); s.box(1186, 6, 1385, 38, -2, 3, 'panel2', c=.8, edge='edge')
    s.box(2225, 8, 3498, 228, -4, 1.6, 'panel', c=.5, edge='edge')              # 단자·광학 드라이브 판
    for x, y, c, r in ((2256, 18, 3, 2), (2734, 18, 5, 2), (3258, 18, 4, 2), (2256, 86, 1, 3), (3416, 86, 1, 3)):
        for i in range(c):
            for j in range(r): s.quad(x + i * 52.4, y + j * 35, x + i * 52.4 + 45, y + j * 35 + 26, 1.7, 'pit')
    usb(s, 2490, 34, 2622, 88, 1.6, 'edge'); usb(s, 3088, 37, 3196, 92, 1.6, 'edge')
    s.box(2350, 124, 3368, 227, 1.6, 3, 'plastic2', c=.6, edge='edge'); s.box(2968, 164, 3050, 206, 3, 3.8, 'panel2', c=.4, edge='steel3'); s.ring(3132, 199, 0, 7, 3.1, 'pit', n=8); s.quad(2376, 134, 2460, 212, 3.1, 'panel'); s.quad(2656, 150, 2866, 156, 3.1, 'web')
    s.box(3508, 6, 3582, 424, -4, 1.4, 'panel', c=.4, edge='edge')
    for i in range(11): s.quad(3530, 36 + i * 33, 3562, 58 + i * 33, 1.5, 'pit')
    s.box(3586, 6, 3700, 424, -4, 1.8, 'panel2', c=.5, edge='edge'); usb(s, 3614, 50, 3662, 184, 1.8, 'edge'); usb(s, 3614, 252, 3662, 386, 1.8, 'edge')
    s.box(22, 5, 140, 422, -4, 5, 'plastic2', c=1.4, edge='edge'); s.box(140, 5, 250, 424, -4, 3, 'plastic', c=1, edge='edge'); s.box(34, 78, 134, 352, 5, 5.6, 'plastic', c=.3, edge='edge')      # 왼쪽 귀
    s.box(18, 30, 130, 52, 5, 9, 'panel2', c=1, edge='steel3'); s.ring(86, 126, 9, 12, 5.7, 'steel3', n=14); s.quad(42, 246, 92, 274, 5.7, 'ledblue')
    s.box(3712, 5, 3800, 422, -4, 3, 'plastic', c=1, edge='edge'); s.box(3800, 5, 3912, 422, -4, 5, 'plastic2', c=1.4, edge='edge'); s.box(3806, 76, 3906, 352, 5, 5.6, 'panel', c=.3, edge='edge')      # 오른쪽 귀
    s.box(3804, 28, 3916, 52, 5, 9, 'panel2', c=1, edge='steel3')
    for y0, y1, c in ((96, 138, 'lensg'), (163, 196, 'lensg'), (218, 250, 'lensg'), (278, 322, 'ledblue')): s.box(3752, y0, 3790, y1, 3, 4, c, c=.3)


def hpe_rear(s):
    M = 'metal'
    s.quad(24, 34, 4040, 372, 0, 'steel', M); s.box(24, 32, 4040, 42, 0, 3, 'steel2', M, c=.4, edge='chrome')
    s.box(22, 38, 146, 228, 0, 7, 'steel2', M, c=.8, edge='chrome')
    for x in (30, 87):
        for i in range(4): s.quad(x, 62 + i * 40.5, x + 44, 86 + i * 40.5, 7.1, 'pit')
    def slot(x0, x1, h0, h1, cols):
        s.box(x0, 46, x1, 214, 0, .8, 'steel', M, c=.3, edge='chrome'); s.box(x0 + 40, 66, x1 - 40, 180, .8, 2, 'steel2', M, c=.5, edge='chrome'); s.holes(h0, 84, h1, 166, cols, 3, 2.1, fill=.78)
        s.box(x0, 196, x1, 214, .8, 6, 'steel2', M, c=.6, edge='chrome')
    slot(160, 1180, 300, 1106, 16); slot(1900, 2540, 2006, 2460, 9)
    for x0, x1 in ((105, 772), (1625, 2296)):                                   # OCP 카드 자리
        s.box(x0, 234, x1, 358, 0, 2.4, 'steel2', M, c=.5, edge='chrome'); s.holes(x0 + 20, 254, x1 - 22, 340, 25, 4, 2.5, fill=.68)
        for x in (x0 - 26, x1): s.box(x, 320, x + 26, 346, 0, 5, 'green', c=.6)
    usb(s, 890, 238, 1020, 290, 0); usb(s, 890, 306, 1028, 356, 0); rj45(s, 1058, 246, 1228, 342, 0); dsub(s, 1252, 243, 1546, 338, 0, 'serial', (5, 4)); dsub(s, 2358, 245, 2652, 333, 0, 'vga', (5, 5, 5))
    s.box(1182, 40, 1252, 234, 0, 5, 'steel2', M, c=.8, edge='chrome')
    for y in (80, 190): s.disc(1215, y, 21, 5, 7, 'steel', M, n=16, top='chrome')
    s.box(1428, 52, 1706, 214, 0, 3, 'plastic', c=.6, edge='panel2')             # 부팅 드라이브 두 개
    for x0, x1, y0, a in ((1436, 1696, 60, 1436), (1436, 1696, 168, 1566)): s.box(x0, y0, x1, y0 + 38, 3, 4.4, 'panel', c=.4, edge='edge'); s.box(a, y0, a + 128, y0 + 38, 4.4, 6.4, 'maroon', c=.6, edge='maroonE'); s.box(x0 if a > x0 else a + 130, y0 + 14, a - 2 if a > x0 else x1, y0 + 24, 4.4, 7, 'steel2', M, c=.4, edge='chrome')
    for i in range(4): s.box(1438 + i * 65, 108, 1496 + i * 65, 160, 3, 4, 'plastic2', c=.3, edge='edge'); s.quad(1456 + i * 65, 122, 1478 + i * 65, 146, 4.1, 'lensg')
    for x in (1322, 1745, 2624):
        for i in range(4): s.quad(x, 72 + i * 28.5, x + 42, 92 + i * 28.5, .2, 'pit')
    s.box(1830, 48, 1896, 214, 0, 9, 'steel2', M, c=1.2, edge='chrome')
    for b in (0, 652):                                                          # 전원 장치
        s.box(2690 + b, 38, 3338 + b, 370, 0, 1, 'black'); s.box(2698 + b, 46, 3330 + b, 364, 1, 2.6, 'steel2', M, c=.4, edge='chrome')
        s.quad(2720 + b, 62, 3090 + b, 344, 2.7, 'black'); psu_fan(s, 2898 + b, 204, 150, 2.8, ('maroon', 'panel2'))
        for x in (2756, 3044):
            for y in (80, 326): s.disc(x + b, y, 27, 2.7, 5, 'steel', M, n=14, top='chrome')
        inlet(s, 3104 + b, 116, 3326 + b, 356, 2.6); s.ring(3144 + b, 84, 0, 12, 2.8, 'lensg', n=12); s.box(3164 + b, 76, 3264 + b, 122, 2.6, 13, 'maroon', c=1, edge='maroonE')
        s.box(2704 + b, 190, 3100 + b, 228, 12, 15, 'plastic2', c=1, edge='edge'); s.face([(2704 + b, 228, 12), (2704 + b, 190, 12), (3100 + b, 190, 12), (3100 + b, 228, 12)], 'black')
        for x in (2704, 3076): s.box(x + b, 186, x + 26 + b, 232, 2.7, 13, 'plastic', c=.8, edge='edge')


def cisco_front(s):
    M = 'metal'
    s.quad(150, 40, 3930, 816, -5, 'black'); s.box(150, 38, 3930, 72, -5, 3, 'steel2', M, c=1, edge='chrome')
    for x0, x1, k in ((2, 140, 1), (3940, 4078, -1)):                             # 귀
        s.box(x0, 60, x1, 620, -5, 5, 'bezel', 'matte', c=1.4, edge='bezelE'); s.box(x0, 624, x1, 816, -5, 5, 'bezel', 'matte', c=1.4, edge='bezelE')
        a, b = (146, 206) if k > 0 else (3874, 3934); s.box(a, 74, b, 816, -5, 2, 'steel3', M, c=.8, edge='chrome'); s.box(a + 14, 420, b - 18, 600, 2, 6, 'steel2', M, c=1, edge='chrome')
    for y in (148, 252): s.disc(74, y, 26, 5, 6, 'bezelE', n=16, top='bezel'); s.ring(74, y, 8, 11, 6.1, 'web', n=12)
    for i in range(5): s.quad(58, 330 + i * 54, 92, 358 + i * 54, 5.1, 'web')
    s.box(3990, 200, 4028, 436, 5, 5.8, 'plastic2', c=.3, edge='edge'); s.quad(4000, 214, 4018, 422, 5.9, 'pit')
    s.box(3856, 140, 3874, 316, -2, 7, 'sky', c=.8)
    for x0 in (212, 3712):                                                      # 양끝 통풍 띠
        s.box(x0, 74, x0 + 60, 816, -5, 1.4, 'bezel', c=.4, edge='bezelE')
        for i in range(18): s.ring(x0 + 30, 108 + i * 41, 0, 13, 1.5, 'pit', n=6)
    for i in range(24):
        x = 284 + i * 142.6; y0 = 88; w = 118
        s.box(x, y0, x + w, 816, -5, 2.6, 'bezel', c=.8, edge='bezelE', hole=(x + 22, 205, x + 96, 736))
        s.pit(x + 22, 205, x + 96, 736, 2.6, -1, 'web', 'web')
        s.hexes(x + 24, 210, x + 94, 330, 2, -.9); s.hexes(x + 24, 424, x + 94, 732, 2, -.9)
        s.box(x + 20, 388, x + 98, 416, -1, 2.4, 'bezel', c=.5, edge='bezelE'); s.box(x + 24, 326, x + 94, 384, -1, 6.5, 'bezelE', c=1.6)
        for k in (34, 78): s.quad(x + k - 5, 116, x + k + 5, 126, 2.7, 'black'); s.quad(x + k - 14, 146, x + k + 14, 176, 2.7, 'web')
        s.quad(x + 22, 766, x + 94, 794, 2.7, 'web'); s.box(x + 14, 800, x + 102, 816, 2.6, 4, 'sky', c=.4)


def cisco_rear(s):
    M = 'metal'
    s.quad(178, 84, 3984, 776, 0, 'steel', M); s.box(178, 82, 3984, 94, 0, 4, 'steel2', M, c=.5, edge='chrome')
    def slots(x0, x1, ys, tail=None):
        for y in ys: s.box(x0, y, x1, y + 90, 0, 1.6, 'steel2', M, c=.6, edge='chrome'); s.hexes(x0 + 14, y + 6, x1 - 14, y + 84, 12, 1.7, fill=.62, n=8)
        for y in ys[1:]:
            s.box(x0 - 24, y - 56, x1 + 62, y - 26, 0, 4, 'steel2', M, c=.8, edge='chrome')
            for i in range(17): s.quad(x0 + 4 + i * 47, y - 47, x0 + 28 + i * 47, y - 36, 4.1, 'pit')
        if tail: s.hexes(x0 - 40, tail, x1 + 40, tail + 36, 14, .2, fill=.62, n=8)
    slots(412, 1192, (125, 292, 458), 574); slots(1610, 2390, (125, 292, 458), 574); slots(2904, 3684, (121, 286))
    for x0, y0, x1, y1, c in ((204, 100, 316, 612, 3), (1400, 100, 1510, 612, 3), (2572, 120, 2680, 416, 3), (2696, 104, 2806, 400, 3), (3798, 176, 3946, 412, 4), (204, 654, 296, 762, 2), (1062, 652, 1120, 762, 1)):
        s.box(x0 - 14, y0 - 8, x1 + 14, y1 + 8, 0, 3, 'steel2', M, c=.6, edge='chrome'); s.hexes(x0, y0, x1, y1, c, 3.1)
    s.box(1290, 100, 1384, 612, 0, 1, 'steel3', M, c=.3, edge='chrome')
    for y in (270, 402): s.disc(1344, y, 40, 1, 4, 'steel2', M, n=16, top='chrome')
    s.box(312, 632, 1052, 758, 0, 3, 'steel2', M, c=.7, edge='chrome'); s.hexes(366, 652, 992, 738, 17, 3.1)      # mLOM 자리
    s.disc(1165, 694, 22, 0, 1.5, 'black', n=16); usb(s, 1216, 670, 1322, 710, 0); usb(s, 1376, 670, 1482, 710, 0); s.hexes(1140, 728, 1500, 750, 8, .2, fill=.6)
    for x in (1514, 1708, 1898, 2088): rj45(s, x, 650, x + 158, 746, 0)
    dsub(s, 2268, 646, 2546, 742, 0, 'vga', (5, 5, 5)); s.box(1125, 756, 2260, 774, 0, .8, 'steel3', M)
    for x, y in ((2486, 628), (2566, 640), (3952, 130)): s.disc(x, y, 14, 0, 2, 'steel2', M, n=8, top='chrome')
    for i in range(5): s.ring(3966, 112 + i * 40, 0, 15, .2, 'pit', n=8)
    s.box(2590, 424, 3970, 446, 0, 7, 'steel2', M, c=1, edge='chrome')
    for b in (0, 687):                                                          # 전원 장치
        s.box(2600 + b, 448, 3270 + b, 776, 0, 1, 'black'); s.box(2610 + b, 456, 3258 + b, 770, 1, 2.6, 'steel2', M, c=.4, edge='chrome')
        inlet(s, 2666 + b, 458, 2882 + b, 712, 2.6); s.box(2652 + b, 534, 2688 + b, 664, 2.6, 14, 'green', c=1)
        s.quad(2894 + b, 462, 3240 + b, 720, 2.7, 'black'); psu_fan(s, 3062 + b, 594, 138, 2.8)
        for x in (2920, 3206): s.disc(x + b, 476, 30, 2.7, 5.5, 'steel', M, n=14, top='chrome')
        s.box(2886 + b, 722, 3240 + b, 762, 2.6, 16, 'plastic', c=1.6, edge='panel2'); s.box(2716 + b, 722, 2826 + b, 750, 2.6, 7, 'plastic2', c=.8, edge='edge'); s.disc(2654 + b, 736, 13, 2.6, 4.4, 'steel', M, n=8, top='chrome')


# 이름: (앞면, 뒷면, 깊이, 높이, 앞 좌표계, 뒤 좌표계)
MODELS = {
    'dell-poweredge-r760': ('R760', dell_front, dell_rear, 700.7, 86.8, (1024, 196.5, 482 / 1968, 86.8 / 349), (1024, 202, 434 / 1923, 86.8 / 376)),
    'hpe-proliant-dl360-gen11': ('DL360', hpe_front, hpe_rear, 749, 42.8, (1967, 216, 482 / 3890, 42.8 / 423), (2033, 202, 434 / 4023, 42.8 / 341)),
    'cisco-ucs-c240-m7': ('C240', cisco_front, cisco_rear, 762, 86.8, (2040, 427, 482 / 4076, 86.8 / 779), (2081, 430, 434 / 3807, 86.8 / 696)),
}


def build(key):
    name, front, rear, depth, height, f, r = MODELS[key]
    m = Model(name); m.colors.update(COLORS)
    front(Side(m, False, depth, *f)); rear(Side(m, True, depth, *r)); chassis(m, depth, height / 2)
    return m


if __name__ == '__main__':
    for key in sys.argv[2:] or MODELS: build(key).write(os.path.join(sys.argv[1], f'{key}.glb'))

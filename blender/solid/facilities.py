"""전산실 부수 설비 — 사용자 제공 도면(artifacts/reference/)의 외곽 치수를 따른다. 원점은 바닥 가운데, 정면 +Z.

상태를 꾸미지 않는다: 화면은 꺼진 유리, 표시등은 색 없는 렌즈다(FMS 가 이 설비들의 값을 형상에 주지 않는다). 상표 글자도 넣지 않는다.
실행: python3 blender/solid/facilities.py public/models/objects [이름 …]
"""
import math
import os
import sys

from kit import Model, Side

P = 'plastic'


def precision_ac():
    """항온항습기(CRAC) 1200x890x1980 — STULZ CyberAir 3 PRO DX. 흡기 그릴은 사양서대로 상부·전면·후면."""
    m = Model('PrecisionAC'); W, D, H = 600, 445, 1976
    F, R, SR, SL, T = m.sides(2 * W, 2 * D, H)
    B0, B1, REC = 96, 1950, -16
    for s, w in ((F, W), (R, W), (SR, D), (SL, D)):                       # 들어간 걸레받이
        s.quad(-w + 24, 14, w - 24, B0, -24, 'char', P); s.quad(-w, B0 - 6, w, B0, -.5, 'char2', P)
        s.quad(-w + 60, 34, -w + 200, 74, -23.8, 'gap', P); s.quad(w - 200, 34, w - 60, 74, -23.8, 'gap', P)
    for s in (F, R):
        for x in (-540, -60, 60, 540): s.box(x - 20, 0, x + 20, 16, -70, -30, 'steel', 'metal', b=2)
    m.add([(-W, B0 - 6, -D), (W, B0 - 6, -D), (W, B0 - 6, D), (-W, B0 - 6, D)], 'gap', P)
    for s, w in ((F, W), (R, W), (SR, D), (SL, D)): s.quad(-w + 2, B0, w - 2, B1, REC, 'gap', P)   # 판 사이로 보이는 속
    def panel(s, x0, y0, x1, y1, c='shell', hole=None): s.box(x0, y0, x1, y1, REC, 0, c, b=3, edge='edge', hole=hole)
    # 정면 왼쪽: 제어부
    panel(F, -598, 1042, -4, 1946); panel(F, -598, 100, -4, 1036)
    cx, ly = -301, 1590
    F.box(cx - 170, ly - 128, cx + 170, ly + 128, 0, 12, 'char', P, b=5, edge='charE')
    F.quad(cx - 146, ly - 88, cx + 146, ly + 106, 12.1, 'pit', P); F.quad(cx - 140, ly - 82, cx + 140, ly + 100, 12.6, 'glass', 'glass')
    for i in range(5): F.box(cx - 122 + i * 52, ly - 116, cx - 86 + i * 52, ly - 98, 12, 15, 'char2', P, b=1.5, edge='charE')
    for i in range(4):
        x = cx - 60 + i * 40; F.disc(x, ly - 172, 9, 0, 3, 'steel', n=14, b=1.2, top='steelE'); F.disc(x, ly - 172, 5.5, 3, 4.6, 'lens', 'glass', b=1)
    F.box(-150, 1842, -40, 1880, 0, 2.5, 'steelD', 'metal', b=.8, edge='steelE'); F.box(-560, 1080, -470, 1118, 0, 1.6, 'steelD', 'metal', b=.6, edge='steelE')
    F.latch(-40, 1110, 0); F.latch(-40, 1720, 0)
    F.quad(-556, 142, -46, 994, .3, 'gap', P)                             # 필터 도어: 틈 → 문 → 가운데 솟은 판
    F.box(-551, 147, -51, 989, .3, 9, 'door', b=5, edge='edge'); F.box(-505, 193, -97, 943, 9, 13, 'door', b=4, edge='edge')
    F.latch(-74, 330, 9); F.latch(-74, 800, 9); F.hinge(-551, 300, 6); F.hinge(-551, 836, 6)
    F.box(-150, 540, -118, 700, 13, 17, 'char', P, b=2, edge='charE'); F.box(-142, 552, -126, 688, 17, 36, 'char2', P, b=5, edge='charE')
    # 정면 오른쪽: 흡기부
    for y0, y1, g0, g1 in ((1042, 1946, 1130, 1850), (100, 1036, 200, 940)):
        panel(F, 4, y0, 598, y1, hole=(70, g0, 532, g1)); F.louver(70, g0, 532, g1, 0)
        F.latch(38, (y0 + y1) / 2, 0); F.hinge(580, y0 + 130, 0); F.hinge(580, y1 - 130, 0)
    # 옆면: 기둥 틀 + 들어간 판
    for s in (SR, SL):
        o, i = (-D + 2, 100, D - 2, 1946), (-D + 58, 168, D - 58, 1878)
        s.box(*o, REC, 0, 'side', b=3, edge='edge', hole=i); s.hollow(i, -11, 0, 'lip'); s.quad(*i, -11, 'gap', P)
        for y0, y1 in ((i[1] + 5, 1027), (1033, i[3] - 5)): s.box(i[0] + 5, y0, i[2] - 5, y1, -11, -5, 'shell', b=3, edge='edge')
        for y in range(150, 1940, 220):
            for x in (-D + 30, D - 30): s.screw(x, y, 0)
        for y in (300, 860, 1200, 1750): s.latch(-D + 84, y, -5)
    # 윗면: 접힌 뚜껑 + 흡기 격자
    for s, w in ((F, W), (R, W), (SR, D), (SL, D)): s.quad(-w, B1 + 2, w, H - 4, 0, 'edge'); s.quad(-w, B1 - 2, w, B1 + 2, -4, 'gap', P)
    T.walls((-W, -D, W, D), -4, (-W + 4, -D + 4, W - 4, D - 4), 0, 'edge')
    for x0, x1 in ((-596, -3), (3, 596)):
        g = (x0 + 90, -270, x1 - 90, 270)
        T.frame((x0, -441, x1, 441), g, 0, 'shell'); T.louver(*g, 0, cols=4, pitch=27, depth=22)
        for x in (x0 + 26, x1 - 26):
            for y in (-412, -140, 140, 412): T.screw(x, y, 0)
    T.quad(-3, -441, 3, 441, -3, 'gap', P)
    # 후면(보는 방향): 왼쪽 배관·전원, 오른쪽 환기구
    panel(R, -598, 100, -4, 1946); panel(R, 4, 1042, 598, 1946); panel(R, 4, 100, 598, 1036)
    for y0, y1 in ((1130, 1840), (190, 930)): R.slots(60, y0, 542, y1, 4, 26, 0)
    for x in (-578, -24, 24, 578):
        for y in (130, 520, 1000, 1080, 1500, 1916): R.screw(x, y, 0)
    for y, r in ((1560, 34), (1400, 27)):
        R.disc(-430, y, r + 20, 0, 4, 'steel', n=20, b=1.5, top='steelE'); R.disc(-430, y, r + 8, 4, 18, 'char', P, n=20, b=3); R.disc(-430, y, r, 18, 62, 'copper', n=20, b=3, top='copperE'); R.disc(-430, y, r - 6, 62, 62.3, 'pit', P, n=20)
    R.box(-520, 900, -300, 1190, 0, 62, 'box', b=6, edge='steel'); R.box(-508, 912, -312, 1178, 62, 67, 'box', b=3, edge='steelE')
    for x in (-494, -326):
        for y in (926, 1164): R.screw(x, y, 67)
    R.box(-470, 740, -350, 820, 0, 5, 'steel', 'metal', b=1.5, edge='steelE'); R.quad(-440, 758, -400, 800, 5.2, 'pit', P); R.quad(-434, 762, -406, 770, 5.4, 'copper', 'metal')
    R.box(-520, 200, -90, 620, 0, 6, 'door', b=3, edge='edge')
    for x in (-500, -110):
        for y in (220, 600): R.screw(x, y, 6)
    return m


def distribution_board():
    """배전반(POWER) 800x600x2200 — 문 닫힌 외형. 계기 값은 없다."""
    m = Model('DistributionBoard', '#BFC4C7'); W, D, H = 400, 280, 2186
    F, R, SR, SL, T = m.sides(2 * W, 2 * D, H, z=-14)
    for s, w in ((F, W), (R, W), (SR, D), (SL, D)):
        s.box(-w + 8, 0, w - 8, 98, -40, -8, 'char', P, b=3, edge='charE')
        for x in (-w + 40, w - 100): s.quad(x, 34, x + 60, 66, -7.8, 'pit', P)
        s.box(-w, H - 34, w, H - 4, -20, 10 if s in (F, R) else 0, 'shell', b=3, edge='edge')      # 지붕 처마
    m.add([(-W, 98, -D - 14), (W, 98, -D - 14), (W, 98, D - 14), (-W, 98, D - 14)], 'gap', P)
    T.box(-W, -D - 10, W, D + 10, -30, 0, 'shell', b=4, edge='edge')
    for x in (-330, 330):
        for y in (-200, 200): T.disc(x, y, 16, 0, 5, 'steelD', n=12, b=2, top='steel')
    T.box(-170, -190, 170, -70, 0, 4, 'steelD', 'metal', b=1.5, edge='steelE')                  # 케이블 인입판
    for i in range(4): T.lathe(-120 + i * 80, -130, [(24, 4), (24, 9), (18, 10, 'char2'), (18, 13, 'char2'), (13, 14, 'pit')], 'char', P, n=14)
    # 정면: 몸통 테두리 + 문 + 틈
    F.box(-W, 100, W, 2152, -20, 0, 'side', b=3, edge='edge', hole=(-372, 126, 372, 2126)); F.hollow((-372, 126, 372, 2126), -12, 0, 'lip'); F.quad(-372, 126, 372, 2126, -12, 'gap', P)
    F.box(-366, 132, 366, 2120, -12, 12, 'shell', b=5, edge='edge')
    F.box(-318, 180, 318, 1170, 12, 15, 'shell', b=3, edge='edge')                              # 아래 보강판
    F.louver(-210, 260, 210, 440, 15, cols=3, pitch=26, depth=12)
    for y in (360, 1130, 1900): F.hinge(366, y, 8)
    F.box(-346, 985, -296, 1185, 12, 17, 'char', P, b=3, edge='charE'); F.box(-333, 1000, -309, 1130, 17, 30, 'char2', P, b=5, edge='charE'); F.disc(-321, 1157, 11, 17, 21, 'steel', n=14, b=1.5, top='steelE'); F.quad(-322.5, 1149, -319.5, 1165, 21.2, 'pit', P)
    # 계기판
    F.box(-220, 1240, 220, 2040, 12, 18, 'steelD', 'metal', b=3, edge='steelE')
    for x in (-200, 200):
        for y in (1260, 2020): F.screw(x, y, 18)
    for i in range(5): x = -140 + i * 70; F.lathe(x, 1960, [(19, 18), (19, 23), (15, 25, 'steelE'), (14, 25, 'lens'), (12, 31, 'lens'), (6, 34, 'lens')], 'steel', 'metal', n=16)
    for x in (-135, 0, 135):
        F.box(x - 56, 1780, x + 56, 1900, 18, 25, 'char', P, b=3, edge='charE'); F.quad(x - 47, 1800, x + 47, 1891, 25.2, 'pit', P); F.quad(x - 44, 1803, x + 44, 1888, 25.5, 'glass', 'glass')
        for j in range(3): F.box(x - 38 + j * 28, 1785, x - 18 + j * 28, 1795, 25, 27, 'char2', P, b=.8, edge='charE')
    for x in (-112, 112):                                                                       # 주 차단기 둘
        F.box(x - 86, 1430, x + 86, 1730, 18, 34, 'black', P, b=4, edge='blackE'); F.box(x - 60, 1490, x + 60, 1670, 34, 40, 'char', P, b=3, edge='charE')
        F.quad(x - 22, 1520, x + 22, 1640, 40.2, 'pit', P); F.box(x - 17, 1566, x + 17, 1594, 40, 58, 'char2', P, b=3, edge='steelD')
        for i in range(3):
            for y in (1452, 1708): F.disc(x - 50 + i * 50, y, 9, 34, 36, 'steel', n=10, b=1, top='steelE')
    for i in range(8): F.box(-172 + i * 43, 1290, -136 + i * 43, 1390, 18, 28, 'black', P, b=2, edge='blackE'); F.box(-162 + i * 43, 1330, -146 + i * 43, 1352, 28, 36, 'steelD', P, b=1.5, edge='steelE')
    F.face([(-52, 640, 15.3), (52, 640, 15.3), (0, 732, 15.3)], 'pit', P); F.face([(-42, 646, 15.6), (42, 646, 15.6), (0, 720, 15.6)], 'yellow', P)      # 전기 주의 표지(글자 없음)
    F.face([(6, 706, 15.9), (-14, 678, 15.9), (0, 680, 15.9)], 'pit', P); F.face([(14, 684, 15.9), (0, 682, 15.9), (-5, 654, 15.9)], 'pit', P)
    # 옆면·후면
    for s in (SR, SL):
        s.box(-D, 100, D, 2152, -20, 0, 'side', b=3, edge='edge'); s.box(-D + 34, 140, D - 34, 2118, 0, 4, 'shell', b=3, edge='edge')
        s.slots(-170, 1860, 170, 2060, 2, 9, 4); s.slots(-170, 200, 170, 400, 2, 9, 4)
        for x in (-D + 50, D - 50):
            for y in (165, 750, 1500, 2100): s.screw(x, y, 4)
    R.box(-W, 100, W, 2152, -20, 0, 'side', b=3, edge='edge')
    for y0, y1 in ((130, 1120), (1130, 2122)):
        R.box(-360, y0, 360, y1, 0, 5, 'shell', b=3, edge='edge')
        for x in (-340, 0, 340):
            for y in (y0 + 22, y1 - 22): R.screw(x, y, 5)
    R.slots(-240, 1800, 240, 2060, 3, 11, 5)
    return m


def door():
    """유리문(DOOR) 900x2100 — 닫힌 문, 위쪽에 센서 한 쌍. 벽은 지어내지 않는다."""
    m = Model('GlassDoor', '#A9AFB4'); W, H = 450, 2100; f = 'metal'
    def bar(x0, y0, x1, y1, d=22, c='steel', b=3):                          # 앞뒤가 같은 알루미늄 틀
        for s in (m.side((0, 0, 0), (1, 0, 0), (0, 1, 0), f), m.side((0, 0, 0), (-1, 0, 0), (0, 1, 0), f)):
            a, e = (x0, x1) if s.u[0] > 0 else (-x1, -x0); s.box(a, y0, e, y1, 0, d, c, b=b, edge='steelE')
            if y1 - y0 > 300: s.quad((a + e) / 2 - 3, y0 + 6, (a + e) / 2 + 3, y1 - 6, d + .2, 'steelD')      # 세로 홈
    bar(-W, 0, -W + 42, H); bar(W - 42, 0, W, H); bar(-W + 42, H - 60, W - 42, H, 26)
    F, B = m.side((0, 0, 0), (1, 0, 0), (0, 1, 0), f), m.side((0, 0, 0), (-1, 0, 0), (0, 1, 0), f)
    x0, x1, y0, y1 = -W + 48, W - 48, 12, H - 66
    bar(x0, y0, x1, y0 + 78, 19); bar(x0, y1 - 46, x1, y1, 19)              # 유리를 무는 위·아래 레일
    for s in (F, B):
        s.quad(x0, y0 + 78, x1, y1 - 46, 6, 'clear', 'clear')
        for x in (x0, x1 - 5): s.quad(x, y0 + 78, x + 5, y1 - 46, 6.3, 'clearE', P)      # 유리 단면의 초록빛
        s.quad(x0 + 5, 1010, x1 - 5, 1016, 6.4, 'white', P); s.quad(x0 + 5, 1074, x1 - 5, 1080, 6.4, 'white', P)      # 충돌 방지 띠
        for i in range(26): s.quad(x0 + 14 + i * 30.6, 1026, x0 + 30 + i * 30.6, 1064, 6.4, 'white', P)
    for side in (F, B):
        x = 318 if side is F else -318
        m.tube([side.p(x, 716, 62), side.p(x, 1374, 62)], 14, 'steel', 'metal', n=14)
        for y in (800, 1290): m.tube([side.p(x, y, 6), side.p(x, y, 62)], 8, 'steelD', 'metal', n=10); side.disc(x, y, 18, 6, 11, 'steel', n=16, b=1.5, top='steelE')
    F.box(-x1 - 2, 30, -x1 + 88, 96, 19, 27, 'steelD', b=3, edge='steelE'); F.box(-x1 - 2, y1 - 52, -x1 + 88, y1 + 8, 19, 27, 'steelD', b=3, edge='steelE')      # 피벗 경첩
    F.box(-300, H - 54, 20, H - 6, 26, 66, 'box', b=5, edge='steelE'); m.tube([F.p(-60, H - 34, 70), F.p(120, H - 62, 78), F.p(250, H - 84, 30)], 7, 'steelD', 'metal', n=8); F.disc(-60, H - 34, 16, 66, 76, 'steelD', n=14, b=2, top='steelE')      # 도어 클로저
    F.rbox(300, H - 46, 372, H - 14, 26, 44, 'white', r=6, b=2, edge='whiteE'); F.rbox(300, y1 - 36, 372, y1 - 6, 19, 36, 'white', r=6, b=2, edge='whiteE')      # 문 열림 센서 한 쌍
    m.tube([F.p(372, H - 30, 34), F.p(400, H - 30, 34), F.p(420, H - 18, 30), F.p(420, H - 2, 30)], 3, 'black', n=6)
    F.box(-W, 0, W, 8, -30, 30, 'steelD', b=2, edge='steelE'); B.box(-W, 0, W, 8, -30, 30, 'steelD', b=2, edge='steelE')
    m.add([(-W, H, 22), (W, H, 22), (W, H, -22), (-W, H, -22)], 'steel', f)
    return m


def battery_rack():
    """배터리 랙(BATTERY) 800x1000x2000 — 5단, 단마다 네 개."""
    m = Model('BatteryRack', '#7C8894'); W, D, H = 400, 500, 2000
    F, R, SR, SL, T = m.sides(2 * W, 2 * D, H)
    for s, w in ((F, W), (R, W), (SR, D), (SL, D)):
        s.box(-w, 18, w, 84, -50, 0, 'frame', b=4, edge='frameE')
        for x in (-w + 60, w - 140): s.quad(x, 36, x + 80, 66, .3, 'pit', P)
        for a, b in ((-w, -w + 46), (w - 46, w)):                              # 모서리 기둥 — 구멍 줄
            s.box(a, 84, b, H, -46, 0, 'frame', b=3, edge='frameE')
            for i in range(13): s.quad((a + b) / 2 - 6, 130 + i * 145, (a + b) / 2 + 6, 156 + i * 145, .3, 'pit', P)
        s.box(-w + 46, H - 56, w - 46, H, -40, -4, 'frame', b=3, edge='frameE', back=True)
    m.add([(-W, 18, -D), (W, 18, -D), (W, 18, D), (-W, 18, D)], 'gap', P)
    T.frame((-W, -D, W, D), (-W + 46, -D + 46, W - 46, D - 46), 0, 'frame'); m.side((0, 84, 0), (1, 0, 0), (0, 0, -1), 'paint').quad(-W, -D, W, D, 0, 'frame')
    up = m.side((0, 0, 0), (1, 0, 0), (0, 0, -1), 'metal')
    for x in (-340, 340):
        for y in (-440, 440): up.disc(x, y, 24, 0, 18, 'steelD', n=12)
    for level in range(5):
        y = 150 + level * 350
        for s, w in ((F, W), (R, W), (SR, D), (SL, D)): s.box(-w + 46, y - 34, w - 46, y, -30, -8, 'steelD', 'metal', b=2, edge='steelE')
        m.side((0, y, 0), (1, 0, 0), (0, 0, -1), 'metal').quad(-W + 30, -D + 30, W - 30, D - 30, -1, 'steelD')
        m.side((0, y - 30, 0), (1, 0, 0), (0, 0, 1), 'metal').quad(-W + 30, -D + 30, W - 30, D - 30, 0, 'steelD')
        for x in (-168, 168):
            for z in (-220, 220):
                f, r, a, b, t = m.sides(312, 408, 262, P, y=y); off = lambda s: Side(m, (s.o[0] + x, s.o[1], s.o[2] + z), s.u, s.v, P)
                f, r, a, b, t = map(off, (f, r, a, b, t))
                for s, w in ((f, 156), (r, 156), (a, 204), (b, 204)):
                    s.quad(-w + 3, 0, w - 3, 206, -3, 'black'); s.box(-w, 206, w, 262, -3, 0, 'char', b=3, edge='charE')
                for s in ((f if z > 0 else r),):                              # 바깥을 보는 면에만 세부를 둔다
                    for i in range(7): s.box(-128 + i * 40, 16, -112 + i * 40, 194, -3, 1, 'black', b=1.5, edge='blackE')
                    s.box(-60, 216, 60, 246, 0, 4, 'black', b=2, edge='charE'); s.box(-52, 120, 52, 176, 1, 2.2, 'steelD', b=.6, edge='steel')      # 손잡이 홈 · 빈 명판
                t.quad(-153, -201, 153, 201, 0, 'char')
                for i in range(6): t.ring(-110 + i * 44, 0, .01, 13, .6, 'blackE', P, 8)
                for sx, cap in ((-1, 'black'), (1, 'red')):
                    t.disc(sx * 112, 130, 17, 0, 14, 'copper', n=8); t.box(sx * 112 - 24, 106, sx * 112 + 24, 154, 14, 26, cap, b=3, edge='blackE' if sx < 0 else 'redE')
        for x in (-168, 168): m.tube([(x + 112, y + 276, -350), (x + 112, y + 300, -290), (x + 112, y + 300, 30), (x + 112, y + 276, 90)], 9, 'red', n=6)
        m.tube([(-280, y + 276, 90), (-280, y + 306, 150), (56, y + 306, 150), (56, y + 276, 90)], 9, 'black', n=6)
        for s in (SR, SL): s.box(-D + 46, y + 150, D - 46, y + 178, -14, -6, 'frame', b=2, edge='frameE')
    f, r, a, b, t = m.sides(420, 420, 74, y=H - 86, z=-120)                    # 윗면 배기팬
    for s in (f, r, a, b): s.box(-210, 0, 210, 74, -5, 0, 'steelD', 'metal', b=2, edge='steelE')
    fan(t, 0, 0, 170, 'metal', 20)
    return m


def fan(s, x, y, r, mat='metal', n=28):
    """멈춘 팬: 우물 + 기울어진 날개 + 보호망."""
    s.quad(x - r - 40, y - r - 40, x + r + 40, y + r + 40, 0, 'steelD', mat)
    s.ring(x, y, 0.01, r, .6, 'pit', P, n); s.lathe(x, y, [(r + 14, 0), (r + 14, 6), (r + 4, 9, 'steelE'), (r, 9, 'steelE')], 'steel', mat, n, cap=False)
    for i in range(7):
        a = 2 * math.pi * i / 7; q = lambda rr, t, d: (x + rr * math.cos(a + t), y + rr * math.sin(a + t), d)
        s.face([q(r * .28, -.2, 1.5), q(r * .95, -.05, 1.5), q(r * .95, .42, 5), q(r * .28, .5, 5)], 'char2', P)
    s.disc(x, y, r * .27, 1, 7, 'char', P, n=18, b=2, top='charE')
    for k in (.45, .63, .81): s.torus(x, y, r * k, 9.5, 1.8, 'steel', mat, n, 4)
    for i in range(4):
        a = math.pi / 4 + i * math.pi / 2; s.m.tube([s.p(x + math.cos(a) * r * .2, y + math.sin(a) * r * .2, 10), s.p(x + math.cos(a) * (r + 6), y + math.sin(a) * (r + 6), 9)], 2.4, 'steel', mat, n=6)


def gas_suppression():
    """가스 소화 설비(SUPPRESSION) 450x400x2400 — 용기 하나 + 배관 + 노즐."""
    m = Model('GasSuppression', '#8D949A'); up = m.side((0, 0, 0), (1, 0, 0), (0, 0, -1), P); M = 'metal'
    f, r, a, b, t = m.sides(450, 400, 44)
    for s, w in ((f, 225), (r, 225), (a, 200), (b, 200)): s.box(-w, 0, w, 44, -10, 0, 'char', b=4, edge='charE')
    t.box(-225, -200, 225, 200, -4, 0, 'char', b=4, edge='charE')
    for x in (-195, 195):
        for y in (-170, 170): t.disc(x, y, 14, 0, 9, 'steelD', M, n=6, b=2, top='steel')
    F, R = m.side((0, 0, -155), (1, 0, 0), (0, 1, 0), M), m.side((0, 0, -200), (-1, 0, 0), (0, 1, 0), M)
    for x in (-205, 205):                                                     # 뒤 지지틀
        for s, e in ((F, x), (R, -x)): s.box(e - 20, 44, e + 20, 1960, -23, 0, 'steelD', b=3, edge='steel')
        for s, e in ((m.side((x + 20, 0, -177.5), (0, 0, -1), (0, 1, 0), M), 1), (m.side((x - 20, 0, -177.5), (0, 0, 1), (0, 1, 0), M), 1)): s.box(-22.5, 44, 22.5, 1960, -5, 0, 'steelD')
        for i in range(14): F.quad(x - 5, 150 + i * 130, x + 5, 176 + i * 130, .3, 'pit', P)
    for y in (330, 1130, 1880):
        for s in (F, R): s.box(-185, y - 22, 185, y + 22, -20, 4, 'steelD', b=3, edge='steel')
    red = [(120, 48), (150, 60), (160, 90), (160, 1420), (156, 1460), (142, 1500), (118, 1534), (84, 1558), (52, 1570), (46, 1590)]
    up.lathe(0, 0, red, 'red', 'paint', n=40, soft=True)
    up.lathe(0, 0, [(161, 780), (161, 1050)], 'white', P, n=40, cap=False)      # 빈 라벨 띠
    for y in (812, 1012): up.lathe(0, 0, [(161.4, y), (161.4, y + 6)], 'redD', P, n=40, cap=False)
    for y in (330, 1130):
        up.lathe(0, 0, [(160, y - 24), (166, y - 24), (166, y + 24), (160, y + 24)], 'steel', M, n=40, cap=False)
        g = m.side((0, y, 160), (1, 0, 0), (0, 1, 0), M); g.box(-26, -20, 26, 20, 0, 16, 'steelD', b=3, edge='steelE'); g.disc(0, 0, 9, 16, 30, 'steel', n=6, b=2, top='steelE')
        for x in (-172, 172): m.tube([(x * .93, y, -40), (x * 1.05, y, -160)], 7, 'steel', M, n=8)
    up.lathe(0, 0, [(46, 1590), (50, 1594), (50, 1622), (34, 1628), (34, 1650), (44, 1656), (44, 1716), (30, 1724), (22, 1740)], 'copper', M, n=20)      # 밸브 몸통
    front = m.side((0, 1686, 0), (1, 0, 0), (0, 1, 0), M)
    front.disc(0, 0, 20, 40, 62, 'copper', n=16, b=2, top='copperE'); front.lathe(0, 0, [(40, 62), (43, 66), (43, 84), (38, 88, 'steelE'), (37, 86, 'white')], 'steelD', M, n=24)      # 압력계(값을 뜻하는 눈금·바늘 없음)
    up.lathe(0, 0, [(26, 1740), (30, 1744), (30, 1820), (26, 1826)], 'char', P, n=18); m.tube([(0, 1822, 0), (0, 1850, 0), (-60, 1876, -40), (-150, 1876, -120), (-196, 1840, -150), (-196, 1300, -150)], 5, 'black', n=8)      # 기동 장치 + 전선
    for i in range(6): up.torus(0, 0, 30, 1752 + i * 12, 1.4, 'charE', P, n=18, k=4)
    m.tube([(40, 1686, 0), (96, 1686, 0), (138, 1700, -20), (170, 1740, -70), (170, 1800, -110)], 19, 'char2', n=14)      # 고압 호스
    for q in ([(44, 1686, 0), (74, 1686, 0)], [(170, 1786, -110), (170, 1826, -110)]): m.tube(q, 25, 'steel', M, n=8)
    m.tube([(170, 1810, -110), (170, 2310, -110), (150, 2342, -100), (110, 2352, -80), (-60, 2352, 0), (-150, 2352, 40)], 21, 'red', 'paint', n=16)
    for q in ([(170, 1900, -110), (170, 1950, -110)], [(170, 2240, -110), (170, 2290, -110)], [(-20, 2352, -20), (-64, 2352, 2)]): m.tube(q, 27, 'redD', 'paint', n=8)
    m.side((-150, 2400, 40), (1, 0, 0), (0, 0, 1), M).lathe(0, 0, [(20, 0), (28, 6), (28, 34), (22, 40), (22, 58), (44, 66), (44, 78)], 'steel', n=20)      # 노즐(아래 방향)
    return m



def cctv():
    """CCTV 40x180x150 — 총알형 카메라 + 햇빛 가리개 + 벽 브래킷."""
    m = Model('CCTV'); F = m.side((0, 0, 0), (1, 0, 0), (0, 1, 0), P)
    F.rbox(-18, 96, 18, 143, 4, 84, 'white', r=9, b=2, edge='whiteE', back=True)
    F.rbox(-16, 98, 16, 141, 84, 87, 'black', r=8, b=1, edge='blackE')                           # 앞 유리
    F.lathe(0, 121, [(15, 87), (15, 89.5), (13.5, 90, 'steel'), (12.6, 88.4, 'pit'), (11, 87.6, 'pit')], 'steelD', 'metal', n=28); F.lathe(0, 121, [(11, 87.4), (9.5, 88.8), (6, 89.8), (2.5, 90.1)], 'glass', 'glass', n=24, soft=True)
    for i in range(6): F.disc(-11 + i * 4.4, 102.6, 1.5, 87, 87.6, 'lens', 'glass', n=8, b=.3)
    roof = [(-20, 128), (-20, 141), (-17, 147), (-10, 150), (10, 150), (17, 147), (20, 141), (20, 128)]      # 가리개
    for (x0, y0), (x1, y1) in zip(roof, roof[1:]):
        F.face([(x0, y0, -2), (x0, y0, 90), (x1, y1, 90), (x1, y1, -2)], 'white'); F.face([(x0 * .93, y0 - 1.4, -2), (x0 * .93, y0 - 1.4, 90), (x1 * .93, y1 - 1.4, 90), (x1 * .93, y1 - 1.4, -2)][::-1], 'whiteD')
        F.face([(x0, y0, 90), (x0 * .93, y0 - 1.4, 90), (x1 * .93, y1 - 1.4, 90), (x1, y1, 90)], 'whiteE')
        F.face([(x1, y1, -2), (x1 * .93, y1 - 1.4, -2), (x0 * .93, y0 - 1.4, -2), (x0, y0, -2)], 'whiteD')
    wall = m.side((0, 35, -90), (1, 0, 0), (0, 1, 0), P); wall.lathe(0, 0, [(31, 0), (31, 4), (28, 7, 'whiteE'), (14, 9), (11, 16)], 'white', n=28)
    m.side((0, 35, -90), (-1, 0, 0), (0, 1, 0), P).ring(0, 0, .01, 31, 0, 'whiteD', P, 28)
    for a in (45, 135, 225, 315): q = math.radians(a); wall.screw(21 * math.cos(q), 21 * math.sin(q), 7.6, 2.6)
    m.tube([(0, 35, -78), (0, 35, -20), (0, 40, 4), (0, 54, 20), (0, 72, 30)], 6.5, 'white', n=14)
    j = m.side((-13, 80, 32), (0, 0, 1), (0, 1, 0), P); j.lathe(0, 0, [(11, -26), (11, 0), (9, 1.5, 'whiteE'), (5, 1.5, 'steel'), (5, 3.4, 'steelE')], 'white', n=20)
    m.side((13, 80, 32), (0, 0, -1), (0, 1, 0), P).lathe(0, 0, [(11, -1), (11, 0), (9, 1.5, 'whiteE'), (5, 1.5, 'steel'), (5, 3.4, 'steelE')], 'white', n=20)
    F.at(0, 0).box(-8, 84, 8, 97, 22, 44, 'white', b=1, edge='whiteE', back=True)
    m.tube([(0, 116, 6), (0, 114, -12), (0, 98, -26), (0, 74, -34), (0, 52, -44), (0, 44, -70)], 2.8, 'black', n=8); F.disc(0, 116, 5, -4, 5, 'black', P, n=10)
    return m


def housing(m, half, height, plate):
    """지진·화재 감지기 공통: 받침판 + 방열 핀 몸통 + M12 단자. 몸통 윗면 좌표계를 돌려준다."""
    f, r, a, b, t = m.sides(2 * plate, 100, 4, 'metal')
    for s, w in ((f, plate), (r, plate), (a, 50), (b, 50)): s.quad(-w, 0, w, 4, 0, 'steelD')
    t.quad(-plate, -50, plate, 50, 0, 'steelD')
    for x in (-plate + 11, plate - 11):
        for y in (-34, 34): t.disc(x, y, 5.5, 0, 3.4, 'steel', n=6, b=.8, top='steelE')
    f, r, a, b, t = m.sides(2 * half, 80, height, y=4)
    for s, w in ((f, half), (r, half), (a, 40), (b, 40)):
        s.box(-w, 0, w, 7, -4, 0, 'shell', b=1, edge='edge'); s.box(-w, height - 9, w, height, -4, 0, 'shell', b=1, edge='edge'); s.quad(-w, 0, w, height, -3.4, 'lip')
        n = round(w / 4)
        for i in range(n):
            x = -w + 4 + i * (2 * w - 8) / (n - 1)
            if s is f and abs(abs(x) - 20) < 10: continue
            s.box(x - 1.3, 7, x + 1.3, height - 9, -3.4, 0, 'shell', edge='edge', b=.5)
    for x in (-20, 20): f.box(x - 9, 7, x + 9, height - 9, -3.4, .4, 'shell', b=.6, edge='edge'); f.lathe(x, height * .42, [(7, 0), (7, 5), (6, 6.4, 'steelE'), (4.6, 6.4, 'pit'), (4.6, 2, 'pit')], 'steel', 'metal', n=14)
    t.box(-half, -40, half, 40, -1, 0, 'shell', b=0); t.box(-half + 3, -37, half - 3, 37, 0, 1.6, 'shell', b=1, edge='edge')
    for x in (-half + 9, half - 9):
        for y in (-31, 31): t.screw(x, y, 1.6, 3.2)
    return t


def seismic_sensor():
    """지진 감지기(SEISMIC) 150x100x80."""
    m = Model('SeismicSensor', '#AEB4B9'); t = housing(m, 50, 60, 75)
    t.lathe(0, 0, [(35, 1.6), (35, 7), (33, 8.6, 'edge')], 'shell', 'paint', n=32); t.lathe(0, 0, [(31, 8.6), (30, 11.5), (27, 13)], 'lens', 'glass', n=32, soft=True); t.lathe(0, 0, [(25, 12), (25, 14), (22, 15.4), (12, 16)], 'steel', 'metal', n=32, soft=True)
    for x, y in ((0, 1), (1, 0)): t.box(-46 * x - 1.2 * y, -34 * y - 1.2 * x, -38 * x + 1.2 * y, -28 * y + 1.2 * x, 1.6, 2, 'pit', P)      # 방향 표시
    return m


def fire_detector():
    """화재 감지기(FIRE) 160x100x70 — 광전식 연기 유입구."""
    m = Model('FireDetector', '#B4B7BA'); t = housing(m, 50, 38, 80)
    t.lathe(0, 0, [(37, 1.6), (37, 5), (35, 7, 'whiteE'), (33, 7)], 'white', n=32); t.lathe(0, 0, [(27, 7), (27, 20)], 'pit', n=32, cap=False)
    for i in range(20):
        a = 2 * math.pi * i / 20; c, s = math.cos(a), math.sin(a); m.tube([t.p(31 * c, 31 * s, 6.6), t.p(30 * c, 30 * s, 20.4)], 1.3, 'white', n=6, cap=False)
    t.lathe(0, 0, [(26, 19.4), (33, 19.6), (33.5, 21.4), (31, 24), (22, 26.8), (8, 27.8)], 'white', n=32, soft=True); t.lathe(0, 0, [(5, 27.2), (5, 28.6), (3.4, 29.2)], 'lens', 'glass', n=14)
    return m


def temperature_humidity_sensor():
    """온습도 센서(SENSOR) 80x60x120 — 벽걸이."""
    m = Model('TempHumiditySensor'); F = m.side((0, 0, -26), (1, 0, 0), (0, 1, 0), P)
    F.rbox(-37, 24, 37, 99, 0, 4, 'whiteD', r=7, b=1, edge='white', back=True)
    F.rbox(-34, 20, 34, 101, 4, 32, 'white', r=9, b=2, edge='whiteE', back=True); F.rbox(-33.4, 20.6, 33.4, 100.4, 32, 33, 'gap', r=8.6, b=0); F.rbox(-34, 20, 34, 101, 33, 50, 'white', r=9, b=3, edge='whiteE')
    F.rbox(-26, 45, 26, 92, 50, 52, 'char', r=4, b=.8, edge='charE'); F.quad(-22, 52, 22, 88, 52.2, 'glass', 'glass')
    for x in (-16, 0, 16): F.rbox(x - 5.5, 31, x + 5.5, 37.5, 50, 51.6, 'whiteD', r=3, b=.6, edge='whiteE', k=3)
    for x in (-20, 20): F.disc(x, 41, 1.6, 50, 50.8, 'lens', 'glass', n=10, b=.3)
    for x in (-40, 40):
        for y in (32, 89): F.rbox(x - 7, y - 7, x + 7, y + 7, 0, 9, 'white', r=6, b=1, edge='whiteE', k=3, back=True); F.screw(x, y, 9, 3.4)
    up = m.side((0, 0, -2), (1, 0, 0), (0, 0, -1), P); up.lathe(0, 0, [(22, 99), (22, 103), (20, 104.4, 'whiteE')], 'white', n=28); up.lathe(0, 0, [(15, 104), (15, 116)], 'pit', n=20, cap=False)
    for y in (106, 109.6, 113.2): up.lathe(0, 0, [(15, y - 1.4), (19.6, y - 1.8), (19.6, y - .4), (15, y + 1)], 'white', n=28, cap=False)
    up.lathe(0, 0, [(14, 114.6), (19.6, 115), (18.6, 117.4), (14, 119.2), (6, 120)], 'white', n=28, soft=True)
    dn = m.side((0, 0, -2), (1, 0, 0), (0, 0, -1), 'metal'); dn.lathe(0, 0, [(8, 2), (8, 7), (11, 7), (11, 15), (9, 15), (9, 21)], 'steelD', n=14)
    for y in (3, 4.6): dn.torus(0, 0, 8, y, .5, 'steel', n=14, k=4)
    return m


def water_leak_sensor():
    """누수 감지기(WATER) 지름 40, 높이 23 + 감지 케이블."""
    m = Model('WaterLeakSensor'); up = m.side((0, 0, 0), (1, 0, 0), (0, 0, -1), P)
    up.lathe(0, 0, [(19, 0), (20, 1.6), (20, 14), (18.8, 17.6), (16.6, 19.6)], 'white', n=36, soft=True); up.lathe(0, 0, [(16.6, 19.6), (15.8, 21.4), (14, 21.6)], 'lens', 'glass', n=36, soft=True); up.lathe(0, 0, [(14, 21), (13.4, 22.2), (9, 22.8), (4, 23)], 'whiteE', n=32, soft=True)
    for x in (-1, 1):
        up.rbox(min(x * 16, x * 31), -7, max(x * 16, x * 31), 7, 0, 3.4, 'white', r=6, b=.8, edge='whiteE'); up.screw(x * 25, 0, 3.4, 3)
    pts = [(0, 7, 18), (0, 6, 30), (4, 4, 48), (14, 3.4, 68), (34, 3.4, 88), (62, 3.4, 98), (96, 3.4, 96), (124, 3.4, 82)]
    m.tube(pts, 3.2, 'yellow', n=10); up.disc(0, -20, 5, 3, 11, 'whiteD', P, n=12)
    m.tube([(120, 3.8, 84), (138, 3.8, 74)], 4.6, 'char', n=12); m.tube([(138, 3.8, 74), (148, 3.8, 68.5)], 3.4, 'steel', 'metal', n=10)
    return m


def access_tag_reader():
    """출입 태그 리더(ACCESS) 220x150x110."""
    m = Model('AccessTagReader'); F = m.side((0, 0, -75), (1, 0, 0), (0, 1, 0), P)
    F.rbox(-110, 0, 110, 110, 0, 6, 'steelD', 'metal', r=8, b=1.2, edge='steelE', back=True)
    F.rbox(-103, 4, 103, 106, 6, 132, 'white', r=10, b=2, edge='whiteE'); F.rbox(-108, 2, 108, 108, 132, 142, 'char', r=11, b=2.4, edge='charE'); F.rbox(-102, 7, 102, 103, 142, 144, 'black', r=8, b=.8, edge='blackE')
    F.rbox(-96, 14, -14, 96, 144, 146.4, 'char', r=8, b=1.2, edge='charE')
    c = (-55, 55)
    F.disc(*c, 3.4, 146.4, 147, 'steelE', P, n=14)
    for r in (13, 22, 31):
        for s in (0, math.pi):
            for i in range(8):
                a, b = (s - .7 + 1.4 * k / 8 for k in (i, i + 1)); q = lambda rr, t: (c[0] + rr * math.cos(t), c[1] + rr * math.sin(t), 146.7); F.face([q(r - 1.3, a), q(r + 1.3, a), q(r + 1.3, b), q(r - 1.3, b)], 'steelE', P)
    F.rbox(0, 78, 94, 98, 144, 145, 'pit', r=3, b=0); F.quad(3, 81, 91, 95, 145.3, 'glass', 'glass')
    for j in range(4):
        for i in range(3): x, y = 5 + i * 31, 14 + j * 15.6; F.rbox(x, y, x + 26, y + 12, 144, 147.4, 'char2', r=3, b=1, edge='steelD', k=2); F.quad(x + 10, y + 5, x + 16, y + 7, 147.6, 'steelE', P)
    for s in (m.side((103, 0, 0), (0, 0, -1), (0, 1, 0), P), m.side((-103, 0, 0), (0, 0, 1), (0, 1, 0), P)):
        for j in range(5): s.box(-10, 30 + j * 11, 44, 35 + j * 11, 0, .3, 'pit')
    m.tube([(-60, 6, -40), (-60, -0.0, -40)], 7, 'char', n=12)
    return m


def gate():
    """출입 게이트(GATE) 800x600x1000 — 스피드 게이트 한 통로. 도면이 없어 일반적인 유리 날개형으로 만들었다."""
    m = Model('SpeedGate', '#AEB4B9')
    for sx in (-1, 1):
        f, r, a, b, t = (Side(m, (s.o[0] + sx * 335, s.o[1], s.o[2]), s.u, s.v, 'paint') for s in m.sides(130, 600, 1000))
        for s, w in ((f, 65), (r, 65), (a, 300), (b, 300)):
            s.box(-w + 6, 0, w - 6, 60, -12, -6, 'char', P, b=1, edge='charE'); s.quad(-w, 60, w, 60.1, 0, 'gap', P)
            s.box(-w, 60, w, 940, -12, 0, 'shell', b=4, edge='edge')
        m.add([(sx * 335 - 65, 60, -300), (sx * 335 + 65, 60, -300), (sx * 335 + 65, 60, 300), (sx * 335 - 65, 60, 300)], 'gap', P)
        for s in (a, b):
            s.quad(-262, 100, 262, 900, .3, 'gap', P); s.box(-258, 104, 258, 896, .3, 5, 'door', b=3, edge='edge'); s.quad(-3, 108, 3, 892, 5.2, 'gap', P)
            for i in range(6): s.disc(-225 + i * 90, 640, 9, 5, 8, 'black', P, n=12, b=1, top='glass')      # 통과 감지 렌즈
            for x in (-238, 238): s.screw(x, 130, 5); s.screw(x, 870, 5)
        t.rbox(-65, -300, 65, 300, -60, -20, 'char', r=20, b=0, k=4); t.rbox(-65, -300, 65, 300, -20, 0, 'black', r=20, b=5, edge='charE', k=4)
        for y in (-215, 215):
            t.rbox(-44, y - 52, 44, y + 52, 0, 3, 'char', r=10, b=1, edge='steelD'); t.ring(0, y, 17, 20, 3.2, 'steelE', P, 20); t.ring(0, y, 8, 10.4, 3.2, 'steelE', P, 16)      # 태그 자리
        for s in (f, r): s.rbox(-38, 720, 38, 840, 0, 4, 'black', r=10, b=1.4, edge='charE'); s.quad(-28, 734, 28, 826, 4.2, 'glass', 'glass')      # 꺼진 안내창
        x = sx * 335 - sx * 65; g = m.side((0, 0, 0), (1, 0, 0), (0, 1, 0), P); h = m.side((0, 0, 0), (-1, 0, 0), (0, 1, 0), P); e = sx * 8      # 닫힌 유리 날개
        for s in (g, h):
            q = lambda v: v if s is g else -v; lo, hi = sorted((q(x), q(e))); s.quad(lo, 250, hi, 930, 5, 'clear', 'clear')
            for y in (250, 925): s.quad(lo, y, hi, y + 5, 5.3, 'clearE', P)
            k = q(e); s.quad(min(k, k + (5 if hi > k else -5)), 250, max(k, k + (5 if hi > k else -5)), 930, 5.3, 'clearE', P)
        m.tube([(x - sx * 9, 210, 0), (x - sx * 9, 940, 0)], 13, 'steel', 'metal', n=14)
        for y in (330, 850): g.box(min(x - sx * 9, x - sx * 62), y - 22, max(x - sx * 9, x - sx * 62), y + 22, -11, 11, 'steelD', 'metal', b=2, edge='steelE', back=True)
    return m


def gas_detector():
    """가스 감지기(GAS) 130x95x215 — 방폭형 벽걸이. 도면이 없어 일반적인 고정식 감지기 모양으로 만들었다."""
    m = Model('GasDetector', '#AEB4B9'); F = m.side((0, 0, -47), (1, 0, 0), (0, 1, 0), 'paint')
    F.rbox(-45, 66, 45, 206, 0, 6, 'steelD', 'metal', r=8, b=1.4, edge='steelE', back=True)
    for x in (-34, 34):
        for y in (78, 194): F.screw(x, y, 6, 5)
    F.lathe(0, 136, [(44, 6), (52, 14), (54, 24), (54, 56)], 'shell', 'paint', n=36, soft=True, cap=False)
    F.lathe(0, 136, [(54, 56), (57, 58), (57, 80), (53, 86, 'edge'), (40, 88), (38, 85, 'lip')], 'shell', 'paint', n=36, cap=False); F.ring(0, 136, .01, 38.4, 85, 'glass', 'glass', 36)
    for i in range(12):
        a = 2 * math.pi * i / 12; c, s = math.cos(a), math.sin(a); q = lambda r, t, d: (r * (c * math.cos(t) - s * math.sin(t)), 136 + r * (s * math.cos(t) + c * math.sin(t)), d)
        F.face([q(60, -.07, 60), q(60, .07, 60), q(60, .07, 78), q(60, -.07, 78)], 'edge'); F.face([q(56, .1, 60), q(56, .1, 78), q(60, .07, 78), q(60, .07, 60)], 'side'); F.face([q(60, -.07, 60), q(60, -.07, 78), q(56, -.1, 78), q(56, -.1, 60)], 'side'); F.face([q(56, -.1, 78), q(60, -.07, 78), q(60, .07, 78), q(56, .1, 78)], 'edge')
    F.box(-24, 122, 24, 152, 85, 86, 'char', P, b=.6, edge='charE'); F.quad(-20, 126, 20, 148, 86.2, 'pit', P)
    for x in (-14, 0, 14): F.disc(x, 112, 3, 85, 86.4, 'lens', 'glass', n=10, b=.4)
    for sx in (-1, 1): m.tube([(sx * 50, 136, -12), (sx * 60, 136, -12)], 15, 'steelD', 'metal', n=6); m.tube([(sx * 60, 136, -12), (sx * 65, 136, -12)], 11, 'steel', 'metal', n=14)
    dn = m.side((0, 0, -12), (1, 0, 0), (0, 0, 1), 'metal'); dn.lathe(0, 0, [(17, -88), (17, -66), (21, -66), (21, -52), (17, -52), (17, -40), (23, -38), (23, -8), (20, -3, 'steelE'), (15, -3), (15, -6, 'pit')], 'steel', n=24)      # 아래로 뻗은 감지부
    for i in range(12): a = 2 * math.pi * i / 12; c, s = math.cos(a), math.sin(a); dn.face([(23.2 * math.cos(a + e), 23.2 * math.sin(a + e), d) for e, d in ((-.12, -32), (.12, -32), (.12, -14), (-.12, -14))], 'pit', P)
    return m


MODELS = {'precision-ac': precision_ac, 'distribution-board': distribution_board, 'door': door, 'battery-rack': battery_rack, 'gas-suppression': gas_suppression, 'cctv': cctv,
          'seismic-sensor': seismic_sensor, 'fire-detector': fire_detector, 'temperature-humidity-sensor': temperature_humidity_sensor, 'water-leak-sensor': water_leak_sensor,
          'access-tag-reader': access_tag_reader, 'speed-gate': gate, 'gas-detector': gas_detector}

if __name__ == '__main__':
    for name in sys.argv[2:] or MODELS: MODELS[name]().ground().write(os.path.join(sys.argv[1], f'{name}.glb'))

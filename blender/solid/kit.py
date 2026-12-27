"""Blender 없이 GLB 를 직접 쓰는 모델링 도구(표준 라이브러리만). 단위 mm, Y-up, 정면 +Z — glTF 축 그대로다.

색은 정점 색으로 넣어 재질을 몇 개로 묶는다(설비 하나 = 드로우콜 3~5). 텍스처·디코더가 필요 없다
(KHR_mesh_quantization 은 three.js 가 그냥 읽는다 — draco·meshopt 는 CSP 때문에 꺼져 있다).
면은 바깥에서 볼 때 반시계 방향이다. 색은 씬 조명 기준으로 골랐다: 흰 칠은 #C4C9CC(금속 .8)·#A8ACAF(플라스틱)보다
밝게 잡으면 앱에서 하얗게 날아가 세부가 사라진다.
"""
import json
import math
import struct

MATERIALS = {'paint': (.8, .34), 'metal': (.75, .36), 'plastic': (0, .5), 'matte': (0, .62), 'glass': (.1, .08), 'clear': (0, .08)}


def srgb(text):
    c = [int(text[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in c)


def shades(text):
    """칠한 판 한 벌: 면·문·옆면·모서리·안쪽 턱·날개."""
    b = srgb(text)
    k = lambda f: tuple(min(1, v * f) for v in b)
    return dict(shell=k(1), door=k(.84), side=k(.74), edge=k(1.25), lip=k(.35), slat=k(.28))


COLORS = {k: srgb(v) for k, v in dict(
    char='#2A2E33', char2='#3A3F45', charE='#5A6068', pit='#06080A', gap='#121518', glass='#0B0F14', lens='#8A9199',
    steel='#B4BABF', steelE='#D8DCDF', steelD='#7E868D', copper='#B0703A', copperE='#D08B50', box='#8D949A',
    white='#A8ACAF', whiteE='#C2C5C8', whiteD='#858A8E', black='#15171A', blackE='#33373C', red='#A93226', redE='#C95A4C',
    redD='#7A2219', orange='#C2571A', yellow='#C99A1E', blue='#3F6E9E', clear='#A9CDD6', clearE='#6FA5A0', frame='#2C3E50', frameE='#4E657B').items()}


def sub(a, b): return tuple(x - y for x, y in zip(a, b))
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def unit(a):
    n = math.sqrt(sum(x * x for x in a)) or 1
    return tuple(x / n for x in a)


class Model:
    def __init__(self, name, paint='#C4C9CC'):
        self.name, self.faces, self.colors = name, {}, {**COLORS, **shades(paint)}

    def add(self, pts, color, mat, normals=None):
        rgb = self.colors[color] if isinstance(color, str) else color
        self.faces.setdefault(mat, []).append((pts, rgb, normals))

    def side(self, origin, u, v, mat='paint'):
        return Side(self, origin, u, v, mat)

    def sides(self, w, d, h, mat='paint', y=0, z=0):
        """바닥 y, 깊이 중심 z 인 상자(폭 w·깊이 d·높이 h)의 앞·뒤·오른쪽·왼쪽·위. 원점은 각 면의 아래 가운데(위는 한가운데)."""
        return (self.side((0, y, z + d / 2), (1, 0, 0), (0, 1, 0), mat), self.side((0, y, z - d / 2), (-1, 0, 0), (0, 1, 0), mat),
                self.side((w / 2, y, z), (0, 0, -1), (0, 1, 0), mat), self.side((-w / 2, y, z), (0, 0, 1), (0, 1, 0), mat),
                self.side((0, y + h, z), (1, 0, 0), (0, 0, -1), mat))

    def tube(self, pts, r, color, mat='plastic', n=10, cap=True):
        """점들을 잇는 매끈한 관."""
        rings, last = [], None
        for i, p in enumerate(pts):
            a = unit(sub(p, pts[i - 1])) if i else None
            b = unit(sub(pts[i + 1], p)) if i + 1 < len(pts) else None
            t = unit(tuple(x + y for x, y in zip(a, b))) if a and b else (a or b)
            ref = last or ((0, 1, 0) if abs(t[1]) < .9 else (1, 0, 0))
            u = unit(cross(ref, t)); w = cross(t, u); last = w
            grow = 1 / max(.5, sum(x * y for x, y in zip(t, a))) if a and b else 1
            ring = [tuple(u[k] * math.cos(q) + w[k] * math.sin(q) for k in range(3)) for q in (2 * math.pi * j / n for j in range(n))]
            rings.append([(tuple(p[k] + d[k] * r * grow for k in range(3)), d) for d in ring])
        for A, B in zip(rings, rings[1:]):
            for j in range(n):
                q = [A[j], A[(j + 1) % n], B[(j + 1) % n], B[j]]
                self.add([x[0] for x in q], color, mat, [x[1] for x in q])
        if cap:
            self.add([x[0] for x in rings[0]][::-1], color, mat); self.add([x[0] for x in rings[-1]], color, mat)

    def ground(self):
        """가장 낮은 점을 바닥(y=0)에 맞춘다."""
        low = min(q[1] for faces in self.faces.values() for pts, _, _ in faces for q in pts)
        for faces in self.faces.values(): faces[:] = [([(x, y - low, z) for x, y, z in pts], *rest) for pts, *rest in faces]
        return self

    def write(self, path):
        blob, views, acc, prims, mats, tris = b'', [], [], [], [], 0
        every = [q for faces in self.faces.values() for pts, _, _ in faces for q in pts]
        scale = max(abs(x) for q in every for x in q) / 1000 * 1.0001

        def view(data, target, stride=None):
            nonlocal blob
            blob += b'\0' * (-len(blob) % 4)
            views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(data), 'target': target, **({'byteStride': stride} if stride else {})})
            blob += data
            return len(views) - 1

        def accessor(v, ctype, kind, count, **extra):
            acc.append({'bufferView': v, 'componentType': ctype, 'type': kind, 'count': count, **extra})
            return len(acc) - 1

        for mat, faces in self.faces.items():
            pos, nor, col, idx, seen = [], [], [], [], {}
            for pts, rgb, normals in faces:
                n = (0, 0, 0)                                      # 뉴얼 법선 — 점이 겹친 면에도 안전하다
                for a, b in zip(pts, pts[1:] + pts[:1]):
                    n = (n[0] + (a[1] - b[1]) * (a[2] + b[2]), n[1] + (a[2] - b[2]) * (a[0] + b[0]), n[2] + (a[0] - b[0]) * (a[1] + b[1]))
                if sum(x * x for x in n) < 1e-9: continue
                flat, ids = unit(n), []
                for i, q in enumerate(pts):
                    key = (tuple(round(x / 1000 / scale * 32767) for x in q), tuple(round(x * 127) for x in (normals[i] if normals else flat)), tuple(round(x * 65535) for x in rgb))
                    if key not in seen:
                        seen[key] = len(pos); pos.append(key[0]); nor.append(key[1]); col.append(key[2])
                    ids.append(seen[key])
                for i in range(1, len(ids) - 1):
                    t = (ids[0], ids[i], ids[i + 1])
                    if len({pos[x] for x in t}) == 3: idx += t
            assert len(pos) < 65536, f'{self.name}/{mat}: 정점 {len(pos)}'
            tris += len(idx) // 3
            pv = view(b''.join(struct.pack('<4h', *p, 0) for p in pos), 34962, 8); nv = view(b''.join(struct.pack('<4b', *p, 0) for p in nor), 34962, 4)
            cv = view(b''.join(struct.pack('<4H', *p, 65535) for p in col), 34962, 8); iv = view(struct.pack(f'<{len(idx)}H', *idx), 34963)
            lo, hi = ([f(p[k] for p in pos) for k in range(3)] for f in (min, max))
            prims.append({'attributes': {'POSITION': accessor(pv, 5122, 'VEC3', len(pos), normalized=True, min=lo, max=hi),
                                         'NORMAL': accessor(nv, 5120, 'VEC3', len(pos), normalized=True),
                                         'COLOR_0': accessor(cv, 5123, 'VEC4', len(pos), normalized=True)},
                          'indices': accessor(iv, 5123, 'SCALAR', len(idx)), 'material': len(mats)})
            metallic, rough = MATERIALS[mat]
            entry = {'name': f'{self.name}_{mat}', 'pbrMetallicRoughness': {'metallicFactor': metallic, 'roughnessFactor': rough}}
            if mat == 'clear':
                entry['pbrMetallicRoughness']['baseColorFactor'] = [1, 1, 1, .24]; entry['alphaMode'] = 'BLEND'
            mats.append(entry)
        blob += b'\0' * (-len(blob) % 4)
        gltf = {'asset': {'version': '2.0', 'generator': 'rack3d blender/solid'}, 'extensionsUsed': ['KHR_mesh_quantization'], 'extensionsRequired': ['KHR_mesh_quantization'],
                'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'name': self.name, 'mesh': 0, 'scale': [scale] * 3}],
                'meshes': [{'name': self.name, 'primitives': prims}], 'materials': mats, 'accessors': acc, 'bufferViews': views, 'buffers': [{'byteLength': len(blob)}]}
        text = json.dumps(gltf, separators=(',', ':')).encode(); text += b' ' * (-len(text) % 4)
        size = 28 + len(text) + len(blob)
        with open(path, 'wb') as f:
            f.write(struct.pack('<4sII', b'glTF', 2, size) + struct.pack('<I4s', len(text), b'JSON') + text + struct.pack('<I4s', len(blob), b'BIN\0') + blob)
        lo, hi = ([f(q[k] for q in every) for k in range(3)] for f in (min, max))
        print(f'{self.name}: {tris} tris, {size / 1024:.0f} KB, 재질 {len(mats)}, 크기 {" x ".join(f"{b - a:.0f}" for a, b in zip(lo, hi))} mm, y {lo[1]:.0f}~{hi[1]:.0f}')


def rounded(x0, y0, x1, y1, r, k=4):
    """모서리가 둥근 사각형의 (점, 바깥 방향) — 반시계."""
    out = []
    for cx, cy, a in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        for i in range(k + 1):
            q = math.radians(a + 90 * i / k); out.append(((cx + r * math.cos(q), cy + r * math.sin(q)), (math.cos(q), math.sin(q))))
    return out


class Side:
    """판 하나의 좌표계: x 오른쪽, y 위, d 바깥으로."""
    def __init__(self, model, origin, u, v, mat):
        self.m, self.o, self.u, self.v, self.n, self.mat = model, origin, u, v, cross(u, v), mat

    def p(self, x, y, d): return tuple(self.o[k] + self.u[k] * x + self.v[k] * y + self.n[k] * d for k in range(3))
    def dir(self, x, y, d): return unit(tuple(self.u[k] * x + self.v[k] * y + self.n[k] * d for k in range(3)))
    def at(self, x, y, d=0): return Side(self.m, self.p(x, y, d), self.u, self.v, self.mat)

    def face(self, pts, c, mat=None, normals=None):
        self.m.add([self.p(*q) for q in pts], c, mat or self.mat, normals and [self.dir(*q) for q in normals])

    def quad(self, x0, y0, x1, y1, d, c, mat=None): self.face([(x0, y0, d), (x1, y0, d), (x1, y1, d), (x0, y1, d)], c, mat)

    def walls(self, a, da, b, db, c, mat=None):
        A = [(a[0], a[1], da), (a[2], a[1], da), (a[2], a[3], da), (a[0], a[3], da)]; B = [(b[0], b[1], db), (b[2], b[1], db), (b[2], b[3], db), (b[0], b[3], db)]
        for i in range(4):
            j = (i + 1) % 4; self.face([A[i], A[j], B[j], B[i]], c, mat)

    def frame(self, o, i, d, c, mat=None):
        self.quad(o[0], o[1], o[2], i[1], d, c, mat); self.quad(o[0], i[3], o[2], o[3], d, c, mat)
        self.quad(o[0], i[1], i[0], i[3], d, c, mat); self.quad(i[2], i[1], o[2], i[3], d, c, mat)

    def box(self, x0, y0, x1, y1, d0, d1, c, mat=None, b=0, edge=None, hole=None, back=False):
        """튀어나온 판. b = 모서리 깎기, hole = 뚫린 자리, back = 뒷면도 막는다(떠 있는 부품)."""
        r, n = (x0, y0, x1, y1), (x0 + b, y0 + b, x1 - b, y1 - b)
        if d1 - b > d0: self.walls(r, d0, r, d1 - b, c, mat)
        if b: self.walls(r, d1 - b, n, d1, edge or c, mat)
        if hole: self.frame(n, hole, d1, c, mat)
        else: self.quad(*n, d1, c, mat)
        if back: self.face([(x0, y1, d0), (x1, y1, d0), (x1, y0, d0), (x0, y0, d0)], c, mat)

    def rbox(self, x0, y0, x1, y1, d0, d1, c, mat='plastic', r=5, b=1, edge=None, k=4, back=False):
        """모서리가 둥근 판(옆은 매끈하게)."""
        ring = rounded(x0, y0, x1, y1, r, k); n = len(ring)
        for i in range(n):
            (p, a), (q, e) = ring[i], ring[(i + 1) % n]
            self.face([(*p, d0), (*q, d0), (*q, d1 - b), (*p, d1 - b)], c, mat, [(*a, 0), (*e, 0), (*e, 0), (*a, 0)])
            if b:
                pi, qi = (p[0] - a[0] * b, p[1] - a[1] * b), (q[0] - e[0] * b, q[1] - e[1] * b)
                self.face([(*p, d1 - b), (*q, d1 - b), (*qi, d1), (*pi, d1)], edge or c, mat, [(*a, .5), (*e, .5), (*e, 1.6), (*a, 1.6)])
        self.face([(p[0] - a[0] * b, p[1] - a[1] * b, d1) for p, a in ring], c, mat)
        if back: self.face([(*p, d0) for p, _ in ring][::-1], c, mat)

    def lathe(self, x, y, profile, c, mat='plastic', n=24, soft=False, cap=True):
        """d 축으로 돌린 몸통. profile = [(반지름, d[, 색])…] 바깥→위 순서. soft 면 세로로도 매끈하다."""
        seg = [unit((b[1] - a[1], a[0] - b[0], 0)) for a, b in zip(profile, profile[1:])]
        ang = [(math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n)) for i in range(n + 1)]
        at = lambda r, d, a: (x + r * a[0], y + r * a[1], d)
        for j, (a, b) in enumerate(zip(profile, profile[1:])):
            lo = unit(tuple(p + q for p, q in zip(seg[j], seg[j - 1]))) if soft and j else seg[j]
            hi = unit(tuple(p + q for p, q in zip(seg[j], seg[j + 1]))) if soft and j + 1 < len(seg) else seg[j]
            color = b[2] if len(b) > 2 else c
            for i in range(n):
                e, f = ang[i], ang[i + 1]
                self.face([at(a[0], a[1], e), at(a[0], a[1], f), at(b[0], b[1], f), at(b[0], b[1], e)], color, mat,
                          [(e[0] * lo[0], e[1] * lo[0], lo[1]), (f[0] * lo[0], f[1] * lo[0], lo[1]), (f[0] * hi[0], f[1] * hi[0], hi[1]), (e[0] * hi[0], e[1] * hi[0], hi[1])])
        r, d = profile[-1][:2]
        if cap and r > 0: self.face([at(r, d, a) for a in ang[:n]], profile[-1][2] if len(profile[-1]) > 2 else c, mat)

    def disc(self, x, y, r, d0, d1, c, mat='metal', n=12, b=0, top=None):
        self.lathe(x, y, [(r, d0), (r, d1 - b)] + ([(r - b, d1, top or c)] if b else []), c, mat, n)

    def ring(self, x, y, r0, r1, d, c, mat='metal', n=16):
        q = lambda r, i: (x + r * math.cos(2 * math.pi * i / n), y + r * math.sin(2 * math.pi * i / n), d)
        for i in range(n): self.face([q(r0, i), q(r1, i), q(r1, i + 1), q(r0, i + 1)], c, mat)

    def torus(self, x, y, r, d, t, c, mat='metal', n=20, k=6):
        """d 높이에 뜬 고리(팬 보호망·손잡이 바퀴)."""
        for i in range(n):
            for j in range(k):
                q, w = [], []
                for a, e in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)):
                    A, E = 2 * math.pi * a / n, 2 * math.pi * e / k; f = r + t * math.cos(E)
                    q.append((x + f * math.cos(A), y + f * math.sin(A), d + t * math.sin(E))); w.append((math.cos(A) * math.cos(E), math.sin(A) * math.cos(E), math.sin(E)))
                self.face(q, c, mat, w)

    def screw(self, x, y, d, r=5.5):
        self.disc(x, y, r, d, d + r * .36, 'steel', n=8, b=r * .18, top='steelE'); self.quad(x - r * .65, y - r * .13, x + r * .65, y + r * .13, d + r * .38, 'gap')

    def latch(self, x, y, d):
        """1/4 회전 잠금 손잡이: 원판 + 날개."""
        self.disc(x, y, 17, d, d + 4, 'char', 'plastic', n=16, b=1.5, top='char2'); self.box(x - 5, y - 15, x + 5, y + 15, d + 4, d + 13, 'char2', 'plastic', b=2, edge='charE')

    def hinge(self, x, y, d):
        self.box(x - 11, y - 38, x + 11, y + 38, d, d + 5, 'char', 'plastic', b=1.5, edge='charE'); self.box(x - 5, y - 38, x + 5, y + 38, d + 5, d + 13, 'char2', 'plastic', b=3, edge='charE')
        for yy in (y - 13, y + 13): self.quad(x - 5.2, yy - 1, x + 5.2, yy + 1, d + 13.1, 'gap', 'plastic')

    def louver(self, x0, y0, x1, y1, d, cols=3, pitch=30, depth=16):
        """실제로 기울어진 날개가 들어간 환기구. 뒤는 어둡다."""
        self.box(x0 - 12, y0 - 12, x1 + 12, y1 + 12, d, d + 4, 'edge', b=2, hole=(x0, y0, x1, y1))
        r = (x0, y0, x1, y1); self.hollow(r, d - depth, d + 4, 'lip'); self.quad(*r, d - depth, 'pit', 'plastic')
        n = round((y1 - y0) / pitch); p = (y1 - y0) / n
        for i in range(n):
            y = y0 + i * p
            slat = [(x0, y + 1, d + 2), (x1, y + 1, d + 2), (x1, y + p * .56, d - depth + 3), (x0, y + p * .56, d - depth + 3)]
            self.face(slat, 'slat'); self.face(slat[::-1], 'slat')               # 비스듬히 보면 날개의 뒷면도 보인다
            self.quad(x0, y, x1, y + min(5, p * .2), d + 2.2, 'edge')
        for i in range(1, cols):
            x = x0 + (x1 - x0) * i / cols; self.box(x - 5, y0, x + 5, y1, d - depth, d + 3.4, 'shell', b=1.2, edge='edge')

    def hollow(self, r, d0, d1, c, mat=None):
        """뚫린 자리의 안쪽 벽(안을 바라본다)."""
        x0, y0, x1, y1 = r
        for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
            self.face([(*b, d0), (*a, d0), (*a, d1), (*b, d1)], c, mat)

    def slots(self, x0, y0, x1, y1, cols, rows, d, lip='edge'):
        """눌러 뚫은 가로 구멍 + 빛이 걸리는 입술."""
        px, py = (x1 - x0) / cols, (y1 - y0) / rows
        for i in range(cols):
            for j in range(rows):
                a, b, y = x0 + i * px + px * .06, x0 + (i + 1) * px - px * .06, y0 + j * py
                self.quad(a, y + py * .14, b, y + py * .60, d + .4, 'pit', 'plastic')
                self.face([(a, y + py * .60, d + 5), (b, y + py * .60, d + 5), (b, y + py * .84, d + .4), (a, y + py * .84, d + .4)], lip)

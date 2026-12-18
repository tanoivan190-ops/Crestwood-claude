#!/usr/bin/env python3
"""Mini-outil 3D pour le client Crestwood : maillage + ecriture d'un DFF RenderWare (GTA SA, 0x1803FFFF)
dans le meme format que assets/models/jbl/model.dff (liste de triangles, BinMesh en liste, 1 frame, 1 atomic).
Les coordonnees sont celles du CORPS (x = gauche du joueur, y = arriere, z = haut ; le devant est -y) ;
a l'export elles sont converties dans le repere de l'os 'colonne' (bone 3) pour un attachement avec
offset 0 et rotation 0 : x_model = z - 0.21 | y_model = -(y + 0.01) | z_model = x   (os mesure dans male.dff)."""
import struct
import numpy as np

VER = 0x1803FFFF
BONE = np.array([0.0, -0.01, 0.21])      # position de l'os colonne (repere du corps)


def chunk(t, body): return struct.pack('<III', t, len(body), VER) + body


def to_model(p):
    p = np.asarray(p, float) - BONE
    return np.array([p[2], -p[1], p[0]])


def to_model_n(n):
    n = np.asarray(n, float)
    return np.array([n[2], -n[1], n[0]])


class Mesh:
    def __init__(self, nmat=1):
        self.v = []; self.n = []; self.uv = []; self.t = []; self.nmat = nmat

    def add_tri(self, p0, p1, p2, uv0, uv1, uv2, mat=0, double=True):
        p = [np.asarray(q, float) for q in (p0, p1, p2)]
        nn = np.cross(p[1] - p[0], p[2] - p[0]); l = np.linalg.norm(nn)
        if l < 1e-12: return
        nn /= l
        base = len(self.v)
        for q, u in zip(p, (uv0, uv1, uv2)):
            self.v.append(q); self.n.append(nn); self.uv.append(u)
        self.t.append((base, base + 1, base + 2, mat))
        if double:   # face arriere (au cas ou le sens des faces serait inverse dans le moteur)
            b2 = len(self.v)
            for q, u in zip(p, (uv0, uv1, uv2)):
                self.v.append(q); self.n.append(-nn); self.uv.append(u)
            self.t.append((b2, b2 + 2, b2 + 1, mat))

    def add_quad(self, p0, p1, p2, p3, uv0, uv1, uv2, uv3, mat=0, double=True):
        self.add_tri(p0, p1, p2, uv0, uv1, uv2, mat, double)
        self.add_tri(p0, p2, p3, uv0, uv2, uv3, mat, double)

    def add_box(self, c, size, uvs, mats=None, outward=True):
        """boite alignee sur les axes du corps. uvs = dict face -> (u0, v0, u1, v1) parmi
        'front' (-y), 'back' (+y), 'left' (+x), 'right' (-x), 'top' (+z), 'bottom' (-z)"""
        cx, cy, cz = c; hx, hy, hz = size[0] / 2, size[1] / 2, size[2] / 2
        mats = mats or {}
        def q(face, a, b, cc, d):
            u0, v0, u1, v1 = uvs[face]
            self.add_quad(a, b, cc, d, (u0, v1), (u1, v1), (u1, v0), (u0, v0), mats.get(face, 0))
        X0, X1, Y0, Y1, Z0, Z1 = cx - hx, cx + hx, cy - hy, cy + hy, cz - hz, cz + hz
        # chaque face vue de l'exterieur : u de la gauche a la droite de l'observateur, v de bas en haut
        q('front', (X0, Y0, Z0), (X1, Y0, Z0), (X1, Y0, Z1), (X0, Y0, Z1))     # observateur en -y : sa droite = +x
        q('back', (X1, Y1, Z0), (X0, Y1, Z0), (X0, Y1, Z1), (X1, Y1, Z1))      # observateur en +y : sa droite = -x
        q('left', (X1, Y0, Z0), (X1, Y1, Z0), (X1, Y1, Z1), (X1, Y0, Z1))      # observateur en +x : sa droite = +y
        q('right', (X0, Y1, Z0), (X0, Y0, Z0), (X0, Y0, Z1), (X0, Y1, Z1))     # observateur en -x : sa droite = -y
        q('top', (X0, Y0, Z1), (X1, Y0, Z1), (X1, Y1, Z1), (X0, Y1, Z1))
        q('bottom', (X0, Y1, Z0), (X1, Y1, Z0), (X1, Y0, Z0), (X0, Y0, Z0))

    # ---------------------------------------------------------------
    def write_dff(self, path, frame_name='cw'):
        V = np.array([to_model(p) for p in self.v], np.float32)
        N = np.array([to_model_n(p) for p in self.n], np.float32)
        UV = np.array(self.uv, np.float32)
        T = self.t
        nv, nt = len(V), len(T)
        assert nv < 65535, 'trop de sommets (%d)' % nv
        c = (V.min(0) + V.max(0)) / 2; r = float(np.linalg.norm(V - c, axis=1).max())
        g = struct.pack('<IIII', 0x10036, nt, nv, 1)
        g += UV.tobytes()
        for a, b, cc, m in T: g += struct.pack('<HHHH', b, a, m, cc)
        g += struct.pack('<4fII', c[0], c[1], c[2], r, 1, 1) + V.tobytes() + N.tobytes()
        mats = b''
        for m in range(self.nmat):
            ms = struct.pack('<IIIIfff', 0, 0xFFFFFFFF, 0, 0, 1.0, 1.0, 1.0)
            mats += chunk(7, chunk(1, ms) + chunk(3, b''))
        ml = chunk(8, chunk(1, struct.pack('<I', self.nmat) + struct.pack('<i', -1) * self.nmat) + mats)
        bm = b''; nm = 0
        for m in range(self.nmat):
            idx = [i for tri in T if tri[3] == m for i in (tri[0], tri[1], tri[2])]
            if not idx: continue
            nm += 1
            bm += struct.pack('<II', len(idx), m) + struct.pack('<%dI' % len(idx), *idx)
        binmesh = chunk(0x50E, struct.pack('<III', 0, nm, nt * 3) + bm)
        geo = chunk(0x0F, chunk(1, g) + ml + chunk(3, binmesh + chunk(0x253F2FD, struct.pack('<I', 0))))
        gl = chunk(0x1A, chunk(1, struct.pack('<I', 1)) + geo)
        nameb = frame_name.encode()
        fl = chunk(0x0E, chunk(1, struct.pack('<I', 1) + struct.pack('<9f', 1, 0, 0, 0, 1, 0, 0, 0, 1) + struct.pack('<3f', 0, 0, 0)
                               + struct.pack('<iI', -1, 0x00020003)) + chunk(3, chunk(0x253F2FE, nameb)))
        at = chunk(0x14, chunk(1, struct.pack('<IIII', 0, 0, 5, 0)) + chunk(3, chunk(0x1F, struct.pack('<II', 0x120, 0)) + chunk(0x120, struct.pack('<I', 1))))
        clump = chunk(0x10, chunk(1, struct.pack('<III', 1, 0, 0)) + fl + gl + at + chunk(3, b''))
        open(path, 'wb').write(clump)
        return nv, nt


def check_dff(path):
    """relit le DFF ecrit et verifie la coherence des tailles / indices"""
    d = open(path, 'rb').read()
    def ch(a, b):
        p = a
        while p + 12 <= b:
            t, s, v = struct.unpack_from('<III', d, p)
            assert p + 12 + s <= b, 'chunk %x deborde' % t
            yield t, p + 12, p + 12 + s
            p += 12 + s
    def kids(a, b): return {t: (x, y) for t, x, y in ch(a, b)}
    top = list(ch(0, len(d)))
    assert len(top) == 1 and top[0][0] == 0x10
    k = kids(*top[0][1:])
    gl = kids(*k[0x1A]); geo = kids(*gl[0x0F])
    x, y = geo[1]
    fl, nt, nv, nm = struct.unpack_from('<IIII', d, x)
    assert y - x == 16 + nv * 8 + nt * 8 + 24 + nv * 24, 'taille du bloc geometrie'
    tri = np.frombuffer(d, '<u2', nt * 4, x + 16 + nv * 8).reshape(-1, 4)
    assert tri[:, [0, 1, 3]].max() < nv
    bx, by = kids(*geo[3])[0x50E]
    f, nmesh, tot = struct.unpack_from('<III', d, bx)
    assert tot == nt * 3
    mx, my = kids(*geo[8])[1]
    nmat = struct.unpack_from('<I', d, mx)[0]
    return nv, nt, nmat, nmesh

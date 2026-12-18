#!/usr/bin/env python3
"""Fabrique des uniformes PROPRES pour le Studio de style : on part d'un vrai habit du jeu (texture
d'origine teintee) et on y dessine les details (boutons, galons, badges, ecussons...) en coordonnees
du corps (metres), puis on les projette sur la carte UV du modele (devant, dos et manches).
Usage : python3 tools/uniformes.py          (regenere les habits cw_* des uniformes)"""
import sys, json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, str(Path(__file__).parent))
import add_clothes as ac

ROOT = Path(__file__).resolve().parents[1]
SOUTH = ROOT / 'app/src/main/assets/clothes/south'
DFF = SOUTH / 'maleskin/male.dff'
S = 1000                      # pixels par metre du canevas
X0, Z1 = -0.62, 0.72          # coin haut-gauche du canevas (m)
CW, CH = 1240, 800
NAVY = (22, 34, 70); SKY = (120, 158, 212); BLACK = (24, 24, 26); GOLD = (214, 178, 60); DGOLD = (140, 105, 28)
WHITE = (236, 236, 236); RED = (170, 30, 40); BLUE = (40, 70, 150)
FONT = '/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf'


def P(x, z): return ((x - X0) * S, (Z1 - z) * S)


class Canvas:
    def __init__(self): self.im = Image.new('RGBA', (CW, CH), (0, 0, 0, 0)); self.d = ImageDraw.Draw(self.im)
    def rect(self, x0, z0, x1, z1, c, outline=None):
        a, b = P(x0, z1), P(x1, z0); self.d.rectangle([a, b], fill=c + (255,), outline=outline)
    def poly(self, pts, c, outline=None): self.d.polygon([P(x, z) for x, z in pts], fill=c + (255,), outline=outline)
    def circ(self, x, z, r, c, outline=None):
        a, b = P(x - r, z + r), P(x + r, z - r); self.d.ellipse([a, b], fill=c + (255,), outline=outline)
    def line(self, pts, c, w=0.006): self.d.line([P(x, z) for x, z in pts], fill=c + (255,), width=max(2, int(w * S)), joint='curve')
    def text(self, x, z, s, c, h):
        f = ImageFont.truetype(FONT, int(h * S)); self.d.text(P(x, z), s, font=f, fill=c + (255,), anchor='mm')


def both(f, b, fn):
    """dessine le meme motif des deux cotes (x et -x)"""
    fn(f, 1); fn(f, -1)


def arm_bands(cv, sign, bands, col):
    """galons perpendiculaires a l'axe du bras (epaule -> poignet)"""
    sh = np.array([0.27 * sign, 0.50]); cu = np.array([0.50 * sign, 0.0])
    ax = (sh - cu) / np.linalg.norm(sh - cu); pe = np.array([-ax[1], ax[0]])
    for a, b in bands:
        p = [cu + ax * a + pe * 0.13, cu + ax * a - pe * 0.13, cu + ax * b - pe * 0.13, cu + ax * b + pe * 0.13]
        cv.poly([(q[0], q[1]) for q in p], col)


def aiguillette(cv):
    pts = [(-0.20, 0.58), (-0.17, 0.50), (-0.12, 0.40), (-0.06, 0.33), (0.0, 0.31)]
    cv.line(pts, GOLD, 0.014); cv.line([(x, z - 0.03) for x, z in pts], GOLD, 0.014)
    cv.line([(-0.21, 0.57), (-0.19, 0.44), (-0.17, 0.30)], GOLD, 0.008)
    cv.circ(-0.17, 0.29, 0.012, GOLD)


def medals(cv, n=5):
    cols = [(150, 30, 50), (40, 70, 150), (230, 200, 60), (60, 120, 70), (160, 160, 170), (150, 30, 50)]
    for i in range(n):
        x = 0.06 + i * 0.025
        cv.rect(x, 0.43, x + 0.022, 0.47, cols[i % len(cols)]); cv.circ(x + 0.011, 0.41, 0.011, GOLD, DGOLD)
    cv.poly([(0.13, 0.34 + 0.03 * np.sin(a)) for a in range(1)] + [(0.13, 0.36), (0.145, 0.32), (0.115, 0.32)], GOLD)


def epaulettes(cv, col, fringe=False):
    for s in (1, -1):
        cv.poly([(0.08 * s, 0.50), (0.25 * s, 0.50), (0.27 * s, 0.60), (0.09 * s, 0.64)], col, DGOLD if col == GOLD else None)
        if fringe:
            for k in range(10):
                x = (0.10 + k * 0.016) * s; cv.line([(x, 0.50), (x, 0.43)], GOLD, 0.008)


def buttons(cv, xs, zs, r=0.012):
    for x in xs:
        for z in zs: cv.circ(x, z, r, GOLD, DGOLD)


def make(front, back, base_item, tint, flat=None):
    """base_item : numero d'un haut a manches longues (texture reelle) teinte en `tint`, ou `flat` (couleur unie)."""
    mat = 'fantasy_m_torso4' if base_item else 'fantasy_m_torso2'
    size = 512
    if base_item:
        cat = json.load(open(SOUTH / 'catalogue.json'))
        b = Image.open(SOUTH / cat[0]['items'][base_item - 1]['texture']).convert('RGB')
        size = b.size[0]
        a = np.asarray(b).astype(float); lum = a.mean(axis=2, keepdims=True); lum = 1 + (lum / np.median(lum) - 1) * 0.3   # tissu lisse (la texture d'origine est un tricot)
        tex = np.clip(np.array(tint, float)[None, None, :] * lum, 0, 255).astype(np.uint8)
    else:
        tex = np.zeros((size, size, 3), np.uint8); tex[:] = tint
    verts, uv, names, meshes = ac.load_mesh(DFF)
    mi = names.index(mat)
    cf = np.asarray(front.im); cb = np.asarray(back.im)
    for fl, idx in meshes.get(mi, []):
        for i in range(len(idx) - 2):
            t = idx[i:i + 3]
            if len(set(t)) < 3: continue
            Pv = verts[list(t)]
            n = np.cross(Pv[1] - Pv[0], Pv[2] - Pv[0]); l = np.linalg.norm(n)
            if l < 1e-9: continue
            n /= l; c = Pv.mean(axis=0)
            if n[0] * c[0] + n[1] * c[1] < 0: n = -n
            if abs(n[1]) < 0.45: continue
            frontside = n[1] < 0
            U = [((uv[v, 0] % 1) * size, (uv[v, 1] % 1) * size) for v in t]
            if max(u[0] for u in U) - min(u[0] for u in U) > size * 0.3 or max(u[1] for u in U) - min(u[1] for u in U) > size * 0.3: continue
            if base_item and sum(u[1] for u in U) / 3 < size * 0.36: 
                if abs(c[0]) < 0.26: continue            # col / ilots du haut : rien
            ax, ay = U[0]; bx, by = U[1]; cx, cy = U[2]
            den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
            if abs(den) < 1e-6: continue
            minx = int(max(0, np.floor(min(u[0] for u in U)) - 1)); maxx = int(min(size - 1, np.ceil(max(u[0] for u in U)) + 1))
            miny = int(max(0, np.floor(min(u[1] for u in U)) - 1)); maxy = int(min(size - 1, np.ceil(max(u[1] for u in U)) + 1))
            gx, gy = np.meshgrid(np.arange(minx, maxx + 1) + .5, np.arange(miny, maxy + 1) + .5)
            l1 = ((by - cy) * (gx - cx) + (cx - bx) * (gy - cy)) / den; l2 = ((cy - ay) * (gx - cx) + (ax - cx) * (gy - cy)) / den; l3 = 1 - l1 - l2
            m = (l1 >= -.05) & (l2 >= -.05) & (l3 >= -.05)
            if not m.any(): continue
            X = l1 * verts[t[0], 0] + l2 * verts[t[1], 0] + l3 * verts[t[2], 0]
            Z = l1 * verts[t[0], 2] + l2 * verts[t[1], 2] + l3 * verts[t[2], 2]
            xv = X if frontside else -X
            px = np.clip(((xv - X0) * S).astype(int), 0, CW - 1); py = np.clip(((Z1 - Z) * S).astype(int), 0, CH - 1)
            src = (cf if frontside else cb)[py, px]
            al = (src[..., 3:4] / 255.0) * m[..., None]
            sub = tex[miny:maxy + 1, minx:maxx + 1]
            sub[:] = (sub * (1 - al) + src[..., :3] * al).astype(np.uint8)
    return Image.fromarray(tex).convert('RGBA')


def d_chemise_police(long_sleeves):
    f, b = Canvas(), Canvas()
    for s in (1, -1):
        f.poly([(0.07 * s, 0.50), (0.25 * s, 0.50), (0.27 * s, 0.60), (0.09 * s, 0.63)], NAVY)
        f.poly([(0.04 * s, 0.35), (0.15 * s, 0.35), (0.15 * s, 0.42), (0.095 * s, 0.39), (0.04 * s, 0.42)], NAVY)
    f.poly([(0.07, 0.52), (0.13, 0.52), (0.14, 0.47), (0.10, 0.43), (0.06, 0.47)], GOLD, DGOLD)      # badge (cote gauche du porteur)
    f.rect(-0.14, 0.44, -0.06, 0.46, (230, 190, 50))                                                # plaque nom
    buttons(f, [0.0], [0.58, 0.50, 0.42, 0.34, 0.26, 0.18, 0.10], 0.009)
    b.text(0.0, 0.40, 'POLICE', NAVY, 0.07)
    if long_sleeves:
        for sg in (1, -1): arm_bands(f, sg, [(0.0, 0.05)], NAVY); arm_bands(b, sg, [(0.0, 0.05)], NAVY)
    return f, b


def d_courte():
    f, b = d_chemise_police(False)
    f.poly([(-0.02, 0.60), (0.02, 0.60), (0.045, 0.22), (0.0, 0.15), (-0.045, 0.22)], NAVY)           # cravate
    f.poly([(-0.025, 0.60), (0.025, 0.60), (0.02, 0.55), (-0.02, 0.55)], (14, 20, 44))
    return f, b


def d_gilet():
    f, b = Canvas(), Canvas()
    VEST = (36, 36, 38); LT = (56, 56, 58)
    for cv, front_ in ((f, True), (b, False)):
        cv.poly([(-0.17, 0.08), (0.17, 0.08), (0.17, 0.50), (0.13, 0.60), (0.07, 0.62), (0.05, 0.52), (-0.05, 0.52), (-0.07, 0.62), (-0.13, 0.60), (-0.17, 0.50)], VEST)
        for s in (1, -1):
            cv.rect(0.07 * s if s > 0 else -0.16, 0.50, 0.16 * s if s > 0 else -0.07, 0.63, VEST)
            cv.circ(0.115 * s, 0.50, 0.018, (120, 120, 124), (200, 200, 204)); cv.circ(0.115 * s, 0.50, 0.010, VEST)
    for k in range(5): f.rect(-0.15, 0.40 - k * 0.013, 0.15, 0.40 - k * 0.013 + 0.009, LT)
    for k in range(8):
        f.rect(-0.16, 0.30 - k * 0.025, 0.16, 0.30 - k * 0.025 + 0.004, LT)
    for k in range(-5, 6): f.rect(k * 0.028 - 0.002, 0.10, k * 0.028 + 0.002, 0.30, LT)
    f.rect(-0.012, 0.455, 0.012, 0.47, WHITE); f.rect(-0.012, 0.47, 0.0, 0.485, BLUE); f.rect(0.0, 0.47, 0.012, 0.485, RED)
    f.text(0.085, 0.455, 'POLICE', WHITE, 0.026)
    b.text(0.0, 0.34, 'POLICE', WHITE, 0.075)
    for k in range(8): b.rect(-0.16, 0.50 - k * 0.04, 0.16, 0.50 - k * 0.04 + 0.004, LT)
    return f, b


def d_tshirt_police():
    f, b = Canvas(), Canvas()
    f.text(0.095, 0.47, 'POLICE', WHITE, 0.034)
    f.rect(0.055, 0.50, 0.075, 0.515, WHITE)
    b.text(0.0, 0.38, 'POLICE', WHITE, 0.085)
    return f, b


def d_parade(variant):
    f, b = Canvas(), Canvas()
    epaulettes(f, GOLD, fringe=(variant == 3)); epaulettes(b, GOLD, fringe=(variant == 3))
    f.rect(-0.07, 0.60, 0.07, 0.65, GOLD)                                  # col brode
    for k in range(5): f.circ(-0.05 + k * 0.025, 0.625, 0.008, DGOLD)
    if variant == 2:                                                         # double boutonnage
        buttons(f, [-0.08, 0.08], [0.52, 0.44, 0.36, 0.28, 0.20, 0.12])
    else:
        buttons(f, [-0.012, 0.012], [0.56, 0.48, 0.40, 0.32, 0.24], 0.009)
    if variant in (1, 4):
        f.rect(-0.20, 0.17, 0.20, 0.22, GOLD); f.rect(-0.20, 0.185, 0.20, 0.195, DGOLD)
        f.rect(-0.04, 0.155, 0.04, 0.235, DGOLD, GOLD); f.circ(0, 0.195, 0.022, GOLD)
        for s in (1, -1):
            f.rect(0.06 * s if s > 0 else -0.16, 0.09, 0.16 * s if s > 0 else -0.06, 0.13, GOLD) if False else None
        for s in (1, -1):
            f.line([(0.06 * s, 0.14), (0.16 * s, 0.14), (0.16 * s, 0.08)], GOLD, 0.005)
    aiguillette(f)
    medals(f, 6 if variant == 4 else 5)
    if variant == 4:
        f.rect(-0.14, 0.45, -0.06, 0.47, WHITE); f.rect(-0.14, 0.45, -0.10, 0.47, RED)
    b.line([(0.0, 0.50), (0.0, 0.08)], GOLD, 0.005)
    for sg in (1, -1):
        if variant == 3: arm_bands(f, sg, [(0.0, 0.015), (0.04, 0.055), (0.08, 0.095)], GOLD)
        else: arm_bands(f, sg, [(0.0, 0.06), (0.09, 0.11)], GOLD)
        arm_bands(b, sg, [(0.0, 0.06), (0.09, 0.11)], GOLD)
    return f, b


SRC = ROOT / 'tools/clothes_src'


def d_photo(name, box, extra=None, bands=True):
    """Le devant REEL de la photo (zone du torse, sans les manches) est pose sur le torse du personnage ;
    bords fondus, fond blanc transparent. Les manches / le dos restent le tissu teinte + galons dessines."""
    im = Image.open(SRC / name).convert('RGB')
    w, h = im.size
    im = im.crop((int(box[0] * w), int(box[1] * h), int(box[2] * w), int(box[3] * h)))
    tw, th = int(0.40 * S), int(0.58 * S)
    im = im.resize((tw, th), Image.LANCZOS)
    a = np.asarray(im).astype(float)
    if 'parade_2' in name or 'parade_3' in name or 'parade_1' in name:
        a = 255 * (a / 255) ** 0.72          # les vestes noires paraissent trop sombres en jeu : on eclaircit les details
    white = (a.min(axis=2) > 236)
    alpha = np.where(white, 0.0, 255.0)
    # fondu des bords (4 %)
    fx = np.minimum(np.arange(tw), np.arange(tw)[::-1]) / (0.06 * tw); fy = np.minimum(np.arange(th), np.arange(th)[::-1]) / (0.04 * th)
    alpha *= np.clip(np.minimum(fx[None, :], fy[:, None]), 0, 1)
    rgba = np.dstack([a, alpha]).astype(np.uint8)
    f, b = Canvas(), Canvas()
    f.im.paste(Image.fromarray(rgba, 'RGBA'), (int((-0.20 - X0) * S), int((Z1 - 0.63) * S)))
    f.d = ImageDraw.Draw(f.im)
    if extra: extra(f, b)
    for sg in (1, -1):
        if bands: arm_bands(f, sg, [(0.0, 0.05)], GOLD if 'parade' in name else NAVY); arm_bands(b, sg, [(0.0, 0.05)], GOLD if 'parade' in name else NAVY)
    return f, b


def tint_of(name, box):
    im = Image.open(SRC / name).convert('RGB'); w, h = im.size
    return ac.dominant(im.crop((int(box[0] * w), int(box[1] * h), int(box[2] * w), int(box[3] * h))))


BOX = {'gilet.jpg': (.14, .10, .86, .93), 'tshirt_livreur.jpg': (.27, .20, .73, .855), 'chemise_longue.jpg': (.32, .04, .74, .99), 'chemise_courte.jpg': (.30, .15, .70, .77), 'parade_1.jpg': (.35, .02, .66, .95),
       'parade_2.jpg': (.35, .14, .67, .93), 'parade_3.jpg': (.26, .10, .66, .87), 'parade_4.jpg': (.27, .0, .74, .98)}


def back_vest(f, b):
    VEST = (36, 36, 38); LT = (60, 60, 62)
    b.poly([(-0.17, 0.08), (0.17, 0.08), (0.17, 0.50), (0.13, 0.60), (0.07, 0.62), (0.05, 0.52), (-0.05, 0.52), (-0.07, 0.62), (-0.13, 0.60), (-0.17, 0.50)], VEST)
    for k in range(9): b.rect(-0.16, 0.50 - k * 0.04, 0.16, 0.50 - k * 0.04 + 0.004, LT)
    b.text(0.0, 0.34, 'POLICE', WHITE, 0.075)


def back_parade(f, b):
    epaulettes(b, GOLD)
    b.line([(0.0, 0.58), (0.0, 0.10)], GOLD, 0.006)
    b.rect(-0.20, 0.17, 0.20, 0.21, GOLD)


GRAY = (170, 172, 176); ORG = (255, 106, 0)


def back_tee(f, b):
    for z0, z1 in ((0.40, 0.44), (0.24, 0.28)):
        b.rect(-0.20, z0 - 0.008, 0.20, z1 + 0.008, ORG); b.rect(-0.20, z0, 0.20, z1, GRAY)
    for sg in (1, -1):
        for cv in (f, b):
            arm_bands(cv, sg, [(0.085, 0.10), (0.16, 0.175)], ORG); arm_bands(cv, sg, [(0.10, 0.16)], GRAY)
    b.rect(-0.2, 0.50, 0.2, 0.63, (22, 34, 70))


def PH(name, base):
    if name == 'tshirt_livreur.jpg':
        return (base, (24, 36, 72), lambda: d_photo(name, BOX[name], back_tee, bands=False))
    if name == 'gilet.jpg':
        return (base, (28, 28, 30), lambda: d_photo(name, BOX[name], back_vest, bands=False))
    if 'parade' in name:
        return (base, tint_of(name, BOX[name]), lambda: d_photo(name, BOX[name], back_parade))
    return (base, tint_of(name, BOX[name]), lambda: d_photo(name, BOX[name]))


DESIGNS = {
    # nom : (corps de base (numero d'habit manches longues), teinte, dessin)
    'cw_haut_homme_1': PH('chemise_longue.jpg', 73),
    'cw_haut_homme_2': PH('chemise_courte.jpg', 0),
    'cw_haut_homme_3': PH('gilet.jpg', 0),
    'cw_haut_homme_4': PH('parade_1.jpg', 73),
    'cw_haut_homme_5': PH('parade_2.jpg', 73),
    'cw_haut_homme_6': PH('parade_3.jpg', 73),
    'cw_haut_homme_7': PH('parade_4.jpg', 73),
    'cw_haut_homme_8': PH('tshirt_livreur.jpg', 0),
}

if __name__ == '__main__':
    only = sys.argv[1:] 
    cat = json.load(open(SOUTH / 'catalogue.json'))
    for g in cat:
        for it in g['items']:
            if it['name'] in DESIGNS and (not only or it['name'] in only):
                base, tint, fn = DESIGNS[it['name']]
                f, b = fn()
                make(f, b, base, tint).save(SOUTH / it['texture'])
                print('ok', it['name'])

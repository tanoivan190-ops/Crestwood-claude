#!/usr/bin/env python3
"""Fabrique les 2 objets 3D portes sur le corps : sac de livreur carre rouge et gilet pare-balles bombe.
Sortie : app/src/main/assets/models/<nom>/{model.dff, materials.txt, tex/*}  (voir SouthModelLoader::ReplaceObjectModel)
Usage : python3 tools/objets3d.py [sac|gilet] [--apercu]"""
import sys, math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, str(Path(__file__).parent))
from model3d import Mesh, check_dff

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'tools/clothes_src'
OUT = ROOT / 'app/src/main/assets/models'
FONT = '/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf'
BLACK = (22, 22, 24)


def save_tex(name, im, fname):
    d = OUT / name / 'tex'; d.mkdir(parents=True, exist_ok=True)
    im.convert('RGB').save(d / fname, quality=90)


# ======================================================================= SAC
def build_sac():
    """boite carree comme la photo : corps 0.38 x 0.28 x 0.44 m dans le dos, rabat, liserés noirs, bretelles, poignee"""
    ph = Image.open(SRC / 'sac_livreur.jpg').convert('RGB')
    W, H = 512, 512
    atlas = Image.new('RGB', (W, H), (190, 20, 26))
    # faces : dos du sac (la face LIVREUR) en haut a gauche, cote (poche + logo) en haut a droite
    back = ph.crop((35, 235, 820, 1185)).resize((256, 296), Image.LANCZOS)
    side = ph.crop((872, 330, 1115, 1185)).resize((192, 296), Image.LANCZOS)
    atlas.paste(back, (0, 0)); atlas.paste(side, (256, 0))
    d = ImageDraw.Draw(atlas)
    # dessus : rouge + liserés noirs + bandes grises, en bas a gauche
    d.rectangle((0, 300, 255, 495), fill=(196, 22, 28))
    d.rectangle((0, 300, 255, 304), fill=BLACK); d.rectangle((0, 491, 255, 495), fill=BLACK)
    d.rectangle((0, 300, 4, 495), fill=BLACK); d.rectangle((251, 300, 255, 495), fill=BLACK)
    d.rectangle((40, 330, 80, 495), fill=BLACK); d.rectangle((176, 330, 216, 495), fill=BLACK)   # sangles du rabat
    d.rectangle((0, 340, 255, 365), fill=(170, 172, 176))
    # pastille noire (bretelles, poignee, liserés) en bas a droite
    d.rectangle((300, 330, 500, 500), fill=BLACK)
    for k in range(6): d.line((300, 340 + k * 28, 500, 340 + k * 28), fill=(40, 40, 44), width=2)   # tissu des bretelles
    save_tex('sac_livreur', atlas, 'sac.jpg')
    (OUT / 'sac_livreur' / 'materials.txt').write_text('sac.jpg\n')
    uv_back = (0.0, 0.0, 0.5, 296 / 512)
    uv_side = (0.5, 0.0, 0.875, 296 / 512)
    uv_top = (0.0, 300 / 512, 0.5, 495 / 512)
    blk = (0.62, 0.70, 0.64, 0.72)
    m = Mesh(1)
    xw, y0, y1, z0, z1 = 0.19, 0.12, 0.40, 0.20, 0.62
    cx, cy, cz = 0.0, (y0 + y1) / 2, (z0 + z1) / 2
    m.add_box((cx, cy, cz), (2 * xw, y1 - y0, z1 - z0), {'back': uv_back, 'left': uv_side, 'right': uv_side,
                                                       'top': uv_top, 'front': blk, 'bottom': blk})
    # liserés noirs en relief : bas, jonction du rabat, haut
    for zz, h in ((z0 + 0.012, 0.024), (0.50, 0.014), (z1 - 0.006, 0.012)):
        m.add_box((0, cy, zz), (2 * xw + 0.012, y1 - y0 + 0.012, h), {f: blk for f in ('front', 'back', 'left', 'right', 'top', 'bottom')})
    # coutures verticales (arêtes) : 4 montants noirs fins
    for sx in (-1, 1):
        for yy in (y0 + 0.003, y1 - 0.003):
            m.add_box((sx * xw, yy, cz), (0.014, 0.014, z1 - z0), {f: blk for f in ('front', 'back', 'left', 'right', 'top', 'bottom')})
    # rabat en relief (face arriere) : fine plaque legerement en avant
    m.add_box((0, y1 + 0.004, 0.56), (2 * xw - 0.02, 0.008, 0.12), {'back': (0.0, 0.0, 0.5, 0.1), 'front': blk, 'left': blk, 'right': blk, 'top': blk, 'bottom': blk})

    def ribbon(pts, x, wid, th=0.012):
        for i in range(len(pts) - 1):
            (ya, za), (yb, zb) = pts[i], pts[i + 1]
            a = np.array([x - wid / 2, ya, za]); b = np.array([x + wid / 2, ya, za])
            c = np.array([x + wid / 2, yb, zb]); dd = np.array([x - wid / 2, yb, zb])
            m.add_quad(a, b, c, dd, (blk[0], blk[1]), (blk[2], blk[1]), (blk[2], blk[3]), (blk[0], blk[3]))
    for sx in (-1, 1):   # bretelles : du haut du sac, par-dessus l'epaule, jusqu'a la poitrine
        ribbon([(0.13, 0.60), (0.10, 0.655), (0.0, 0.675), (-0.08, 0.645), (-0.125, 0.56), (-0.19, 0.42), (-0.20, 0.30)], sx * 0.105, 0.06)
        ribbon([(0.12, 0.26), (0.0, 0.205), (-0.10, 0.22)], sx * 0.105, 0.05)
    ribbon([(0.18, z1), (0.18, z1 + 0.045), (0.34, z1 + 0.045), (0.34, z1)], 0.0, 0.08)   # poignee du haut
    return m


# ===================================================================== GILET
ZT = [0.08, 0.14, 0.2, 0.26, 0.32, 0.38, 0.44, 0.5, 0.56, 0.62, 0.70]
AT = [.163, .158, .157, .165, .150, .148, .141, .132, .132, .12, .10]
BT = [.114, .12, .126, .13, .13, .135, .1255, .101, .0785, .06, .05]
CT = [-.057, -.054, -.051, -.045, -.0385, -.036, -.0365, -.029, -.0265, -.02, -.02]
THK = 0.032            # epaisseur du gilet par-dessus le corps
ZB, ZTAB = 0.13, 0.645
XS = 0.17              # demi-largeur du panneau avant/arriere (m)


def body(z):
    return np.interp(z, ZT, AT) + THK, np.interp(z, ZT, BT) + THK, np.interp(z, ZT, CT)


def ztop(phi):
    """hauteur du bord superieur du gilet selon l'angle (0 = devant) : col, bretelles, emmanchures, cote"""
    ph = abs(phi)
    if 70 <= ph <= 110: return 0.40
    front = ph < 70
    u = abs(math.sin(math.radians(ph))) / math.sin(math.radians(70))
    if u < 0.40:
        return (0.50 + 0.145 * (u / 0.40) ** 2) if front else (0.585 + 0.06 * (u / 0.40) ** 2)
    if u < 0.85: return ZTAB
    return ZTAB - 0.225 * ((u - 0.85) / 0.15) ** 1.5


def pt(phi, z):
    a, b, cy = body(z)
    r = math.radians(phi)
    return np.array([a * math.sin(r), cy - b * math.cos(r), z])


def build_gilet():
    ph = Image.open(SRC / 'gilet.jpg').convert('RGB'); w, h = ph.size
    crop = ph.crop((int(.14 * w), int(.06 * h), int(.86 * w), int(.93 * h)))
    a = np.asarray(crop).astype(float)
    bg = (a.min(axis=2) > 225)            # blanc du fond -> noir (bords du gilet)
    a[bg] = (24, 24, 26)
    front = Image.fromarray(a.astype(np.uint8)).resize((512, 1024), Image.LANCZOS)
    save_tex('gilet_pb', front, 'devant.jpg')
    # dos + noir : plaque POLICE blanche reflechissante, bandes MOLLE
    bk = Image.new('RGB', (512, 512), (26, 26, 28)); d = ImageDraw.Draw(bk)
    for yy in range(8, 500, 14): d.line((10, yy, 500, yy), fill=(38, 38, 41), width=3)
    d.rectangle((60, 120, 452, 250), fill=(32, 32, 34), outline=(70, 70, 74), width=4)
    d.text((256, 186), 'POLICE', font=ImageFont.truetype(FONT, 104), fill=(214, 214, 214), anchor='mm')
    d.rectangle((150, 290, 362, 336), fill=(32, 32, 34), outline=(70, 70, 74), width=3)
    d.text((256, 314), 'ANTI-BALLES', font=ImageFont.truetype(FONT, 30), fill=(200, 200, 200), anchor='mm')
    d.rectangle((0, 470, 512, 512), fill=(20, 20, 22))
    save_tex('gilet_pb', bk, 'dos.jpg')
    (OUT / 'gilet_pb' / 'materials.txt').write_text('devant.jpg\ndos.jpg\n')
    m = Mesh(2)
    blk = (0.97, 0.97)   # pixel noir du materiau 1 (bas du dos)
    PH = 0.525           # hauteur couverte par la photo (z 0.665 -> 0.14)

    def uv_front(p):
        return (((0.5 + p[0] / 0.555) - 0.14) / 0.72, (0.665 - p[2]) / PH)
    def uv_front2(p):   # x_photo = 0.5 - x / W
        xf = 0.5 + p[0] / 0.555
        return ((xf - 0.14) / 0.72, (0.665 - p[2]) / 0.87 * 0.87 / (PH / 0.525 * 0.87) if False else (0.665 - p[2]) / 0.525)
    def uv_back(p): return (0.5 - p[0] / (2 * XS), min(0.97, max(0.0, (0.665 - p[2]) / 0.525)))
    NS = 72; M = 18
    cols = []
    for k in range(NS + 1):
        phi = -180 + 360 * k / NS
        zt = ztop(phi)
        cols.append([pt(phi, ZB + (zt - ZB) * j / (M - 1)) for j in range(M)])
    for k in range(NS):
        phi0 = -180 + 360 * k / NS; phi1 = phi0 + 360 / NS; pm = (phi0 + phi1) / 2
        isfront = abs(pm) < 70; isback = abs(pm) > 110
        for j in range(M - 1):
            p00, p01 = cols[k][j], cols[k][j + 1]; p10, p11 = cols[k + 1][j], cols[k + 1][j + 1]
            if isfront:
                f = uv_front2; mat = 0
            elif isback:
                f = uv_back; mat = 1
            else:
                f = lambda p: blk; mat = 1
            # la face avant se voit de -y : ordre choisi pour u croissant vers la droite de l'observateur ; double face de toute facon
            m.add_quad(p00, p10, p11, p01, f(p00), f(p10), f(p11), f(p01), mat)
    # bretelles d'epaule (devant -> dos), noires, epaisses
    def ribbon(pts, x, wid):
        for i in range(len(pts) - 1):
            (ya, za), (yb, zb) = pts[i], pts[i + 1]
            A = np.array([x - wid / 2, ya, za]); B = np.array([x + wid / 2, ya, za]); C = np.array([x + wid / 2, yb, zb]); D = np.array([x - wid / 2, yb, zb])
            m.add_quad(A, B, C, D, blk, blk, blk, blk, 1)
    fy = lambda z: body(z)[2] - body(z)[1]; by = lambda z: body(z)[2] + body(z)[1]
    for sx in (-1, 1):
        x = sx * 0.106
        ribbon([(fy(0.60), 0.60), (fy(0.645) + 0.002, 0.655), (-0.02, 0.672), (by(0.645) - 0.01, 0.655), (by(0.60), 0.60)], x, 0.078)
        # epaulettes rembourrees (ruban velcro) : petit bloc sur l'epaule
        m.add_box((x, -0.02, 0.675), (0.055, 0.09, 0.014), {f: (0.9, 0.9, 0.95, 0.95) for f in ('front', 'back', 'left', 'right', 'top', 'bottom')}, {f: 1 for f in ('front', 'back', 'left', 'right', 'top', 'bottom')})
    # poches : grande poche a rabat + porte-chargeur, en relief devant (zones de la photo)
    def pouch(xf0, xf1, yf0, yf1, depth):
        x0 = (xf0 - 0.5) * 0.555; x1 = (xf1 - 0.5) * 0.555
        zt = 0.665 - (yf0 - 0.06) / 0.87 * 0.525; zb = 0.665 - (yf1 - 0.06) / 0.87 * 0.525
        zc = (zt + zb) / 2; xc = (x0 + x1) / 2
        yfront = body(zc)[2] - body(zc)[1] * math.sqrt(max(0.0, 1 - (xc / body(zc)[0]) ** 2))
        u0 = (xf0 - 0.14) / 0.72; u1 = (xf1 - 0.14) / 0.72; v0 = (0.665 - zt) / 0.525; v1 = (0.665 - zb) / 0.525
        cf = {'front': (u0, v0, u1, v1)}
        for f in ('back', 'left', 'right', 'top', 'bottom'): cf[f] = (0.9, 0.9, 0.95, 0.95)
        mats = {f: 1 for f in ('back', 'left', 'right', 'top', 'bottom')}
        m.add_box((xc, yfront - depth / 2 + 0.004, zc), (abs(x0 - x1), depth, abs(zt - zb)), cf, mats)
    pouch(0.247, 0.567, 0.625, 0.823, 0.045)
    pouch(0.59, 0.74, 0.637, 0.866, 0.035)
    return m


# ===================================================================== apercu
def preview(mesh, atlas_paths, out, views=((200, 25), (20, 25), (-70, 25))):
    import matplotlib; matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    texs = [np.asarray(Image.open(p).convert('RGB')) for p in atlas_paths]
    V = np.array(mesh.v); UV = np.array(mesh.uv)
    fig = plt.figure(figsize=(15, 6))
    # silhouette du corps (torse) pour repere
    for vi, (az, el) in enumerate(views):
        ax = fig.add_subplot(1, len(views), vi + 1, projection='3d')
        polys, cols = [], []
        for a, b, c, mt in mesh.t:
            if np.dot(mesh.n[a], 1) is None: pass
            P = V[[a, b, c]]
            nrm = mesh.n[a]
            t = texs[mt]; uvc = UV[[a, b, c]].mean(axis=0)
            px = int(np.clip(uvc[0], 0, .999) * t.shape[1]); py = int(np.clip(uvc[1], 0, .999) * t.shape[0])
            col = t[py, px] / 255.0
            # on ne garde que les faces tournees vers la camera
            azr = math.radians(az); er = math.radians(el)
            cam = np.array([math.cos(er) * math.cos(azr), math.cos(er) * math.sin(azr), math.sin(er)])
            if np.dot(nrm, cam) <= 0: continue
            shade = 0.55 + 0.45 * abs(np.dot(nrm, cam))
            polys.append(P); cols.append(np.clip(col * shade, 0, 1))
        ax.add_collection3d(Poly3DCollection(polys, facecolors=cols, edgecolors='none'))
        # corps : ellipses du torse
        for z in np.arange(0.1, 0.62, 0.08):
            tt = np.linspace(0, 2 * math.pi, 40); a_ = np.interp(z, ZT, AT); b_ = np.interp(z, ZT, BT); c_ = np.interp(z, ZT, CT)
            ax.plot(a_ * np.sin(tt), c_ - b_ * np.cos(tt), z, color='tan', lw=0.8)
        ax.set_xlim(-0.35, 0.35); ax.set_ylim(-0.35, 0.35); ax.set_zlim(0.0, 0.8); ax.set_box_aspect((1, 1, 1.1))
        ax.view_init(el, az); ax.set_xlabel('x gauche'); ax.set_ylabel('y arriere'); ax.set_title('vue %d deg' % az)
    fig.savefig(out, dpi=70, bbox_inches='tight')


if __name__ == '__main__':
    which = [a for a in sys.argv[1:] if not a.startswith('--')] or ['sac', 'gilet']
    for n in which:
        mesh, name, tex = (build_sac(), 'sac_livreur', ['sac.jpg']) if n == 'sac' else (build_gilet(), 'gilet_pb', ['devant.jpg', 'dos.jpg'])
        out = OUT / name; out.mkdir(parents=True, exist_ok=True)
        nv, nt = mesh.write_dff(str(out / 'model.dff'), name)
        print(name, 'sommets', nv, 'triangles', nt, 'controle', check_dff(str(out / 'model.dff')))
        if '--apercu' in sys.argv:
            preview(mesh, [out / 'tex' / t for t in tex], '/tmp/apercu_%s.png' % name)


def render(mesh, atlas_paths, out, views=(200, 20, 110, -70), size=420, elev=12):
    """rendu logiciel (z-buffer + textures) pour verifier la forme : camera orthographique autour du corps"""
    texs = [np.asarray(Image.open(p).convert('RGB')) for p in atlas_paths]
    V = np.array(mesh.v); UV = np.array(mesh.uv); N = np.array(mesh.n)
    tiles = []
    for az in views:
        azr = math.radians(az); er = math.radians(elev)
        cam = np.array([math.cos(er) * math.cos(azr), math.cos(er) * math.sin(azr), math.sin(er)])   # direction vers la camera
        right = np.array([-math.sin(azr), math.cos(azr), 0.0]); up = np.cross(cam, right) * -1
        up = np.cross(right, cam) * -1 if False else np.array([-math.sin(er) * math.cos(azr), -math.sin(er) * math.sin(azr), math.cos(er)])
        sx = (V - np.array([0, 0, 0.4])) @ right; sy = (V - np.array([0, 0, 0.4])) @ up; sz = V @ cam
        sc = size / 1.0
        px = size / 2 + sx * sc; py = size / 2 - sy * sc
        img = np.full((size, size, 3), 235, np.uint8); zb = np.full((size, size), -1e9)
        # corps (ellipses pleines) pour repere : disques gris dans le z-buffer sous forme de points
        for z in np.arange(0.06, 0.62, 0.01):
            a_ = np.interp(z, ZT, AT) - THK; b_ = np.interp(z, ZT, BT) - THK; c_ = np.interp(z, ZT, CT)
            for tt in np.linspace(0, 2 * math.pi, 120):
                P = np.array([a_ * math.sin(tt), c_ - b_ * math.cos(tt), z]); X = int(size / 2 + ((P - [0, 0, .4]) @ right) * sc); Y = int(size / 2 - ((P - [0, 0, .4]) @ up) * sc)
                if 0 <= X < size and 0 <= Y < size and P @ cam > zb[Y, X]: img[Y, X] = (205, 175, 150); zb[Y, X] = P @ cam
        for a, b, c, mt in mesh.t:
            if N[a] @ cam <= 0: continue
            x = px[[a, b, c]]; y = py[[a, b, c]]; zz = sz[[a, b, c]]
            x0, x1 = int(max(0, x.min())), int(min(size - 1, x.max() + 1)); y0, y1 = int(max(0, y.min())), int(min(size - 1, y.max() + 1))
            if x1 <= x0 or y1 <= y0: continue
            gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5)
            den = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
            if abs(den) < 1e-9: continue
            l1 = ((y[1] - y[2]) * (gx - x[2]) + (x[2] - x[1]) * (gy - y[2])) / den
            l2 = ((y[2] - y[0]) * (gx - x[2]) + (x[0] - x[2]) * (gy - y[2])) / den; l3 = 1 - l1 - l2
            ok = (l1 >= 0) & (l2 >= 0) & (l3 >= 0)
            if not ok.any(): continue
            zi = l1 * zz[0] + l2 * zz[1] + l3 * zz[2]
            u = l1 * UV[a, 0] + l2 * UV[b, 0] + l3 * UV[c, 0]; v = l1 * UV[a, 1] + l2 * UV[b, 1] + l3 * UV[c, 1]
            t = texs[mt]
            tu = np.clip((u * t.shape[1]).astype(int), 0, t.shape[1] - 1); tv = np.clip((v * t.shape[0]).astype(int), 0, t.shape[0] - 1)
            col = t[tv, tu] * (0.55 + 0.45 * abs(N[a] @ cam))
            sub = zb[y0:y1 + 1, x0:x1 + 1]; m = ok & (zi > sub)
            sub[m] = zi[m]; img[y0:y1 + 1, x0:x1 + 1][m] = col[m].astype(np.uint8)
        tiles.append(Image.fromarray(img))
    W = Image.new('RGB', (size * len(tiles), size), (235, 235, 235))
    for i, t in enumerate(tiles): W.paste(t, (i * size, 0))
    W.save(out)


if __name__ == '__main__' and '--rendu' in sys.argv:
    for n in ([a for a in sys.argv[1:] if not a.startswith('--')] or ['sac', 'gilet']):
        mesh, name, tex = (build_sac(), 'sac_livreur', ['sac.jpg']) if n == 'sac' else (build_gilet(), 'gilet_pb', ['devant.jpg', 'dos.jpg'])
        render(mesh, [OUT / name / 'tex' / t for t in tex], '/tmp/rendu_%s.png' % name)

#!/usr/bin/env python3
"""TRANSFORMATEUR D'HABITS : transforme des images en habits du Studio de style.

Usage :
  python3 tools/add_clothes.py --cat haut --corps homme --modele tshirts_20 image1.png image2.jpg ...

  --cat    haut | bas | chaussures | sacs | tete | bijoux
  --corps  homme (modele 7) | femme (modele 9)
  --modele nom d'un habit EXISTANT de cette categorie dont on copie la forme (manches, pieces cachees...)
           (ex. haut homme : tshirts_20 = t-shirt, sweatshirt_2 = pull, longsleeveshirt_18 = manches longues)
  --liste  affiche les modeles de forme disponibles pour cette categorie / ce corps

Chaque image devient un NOUVEL habit, AJOUTE A LA FIN de la categorie (les numeros deja
enregistres des joueurs ne bougent pas). La photo (vue de face) est PROJETEE sur le devant du corps (carte UV du modele), le reste prend la couleur du tissu. La miniature du Studio reste la photo.
Met a jour : catalogue.json, catalogue.js, SouthClothes.h (samp et samp32).
ATTENTION : l'image est appliquee comme TEXTURE sur la forme de l'habit (comme un tissu / imprime),
pas comme une photo plaquee : une vraie photo sera etiree sur le modele.
"""
import argparse, json, re, sys
from pathlib import Path
from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parents[1]
CATS = {'haut': ['southTop'], 'bas': ['southBottom'], 'chaussures': ['southShoes'], 'sacs': ['southBackpack'],
        'tete': ['southMask'], 'bijoux': ['southEar', 'southClock']}
MODEL = {'homme': 7, 'femme': 9}


import math, struct
import numpy as np

_MESH = {}
TORSO_HALF = 0.20   # au-dela (en metres) = manches


def load_mesh(dff):
    """Lit le corps (DFF RenderWare) : sommets, UV, triangles par materiau."""
    if dff in _MESH: return _MESH[dff]
    d = Path(dff).read_bytes()

    def ch(a, b):
        p = a
        while p + 12 <= b:
            t, sz, _v = struct.unpack_from('<III', d, p)
            yield t, p + 12, p + 12 + sz
            p += 12 + sz

    def find(a, b):
        for t, x, y in ch(a, b):
            if t == 0x0F: return x, y
            if t in (0x10, 0x1A):
                r = find(x, y)
                if r: return r
    ga, gb = find(0, len(d))
    _, sa, _sb = next(ch(ga, gb))
    flags, ntri, nvert, _nm = struct.unpack_from('<IIII', d, sa)
    p = sa + 16
    if flags & 0x08: p += 4 * nvert
    nt = (flags >> 16) & 0xff or 1
    uv = np.array(struct.unpack_from('<%df' % (2 * nvert), d, p)).reshape(-1, 2)
    p += 8 * nvert * nt + 8 * ntri + 16
    p += 8
    verts = np.array(struct.unpack_from('<%df' % (3 * nvert), d, p)).reshape(-1, 3)
    names = []
    def mats(x, y):
        for t, x2, y2 in ch(x, y):
            if t == 0x07:
                for t3, x3, y3 in ch(x2, y2):
                    if t3 == 0x06:
                        for t4, x4, y4 in ch(x3, y3):
                            if t4 == 0x02: names.append(d[x4:y4].split(b'\0')[0].decode('latin1')); break
    for t, x, y in ch(ga, gb):
        if t == 0x08: mats(x, y)
    meshes = {}
    for t, x, y in ch(ga, gb):
        if t == 0x03:
            for t2, x2, y2 in ch(x, y):
                if t2 == 0x50E:
                    fl, nm, _tot = struct.unpack_from('<III', d, x2); q = x2 + 12
                    for _ in range(nm):
                        n, mi = struct.unpack_from('<II', d, q); q += 8
                        meshes.setdefault(mi, []).append((fl, struct.unpack_from('<%dI' % n, d, q))); q += 4 * n
    _MESH[dff] = (verts, uv, names, meshes)
    return _MESH[dff]


def front_tris(dff, material):
    """Triangles du materiau tournes vers l'avant du personnage (avec leurs sommets)."""
    verts, uv, names, meshes = load_mesh(dff)
    mi = names.index(material)
    out = []
    for fl, idx in meshes.get(mi, []):
        for i in range(len(idx) - 2):
            t = idx[i:i + 3]
            if len(set(t)) < 3: continue
            P = verts[list(t)]
            n = np.cross(P[1] - P[0], P[2] - P[0])
            l = np.linalg.norm(n)
            if l < 1e-9: continue
            n /= l
            c = P.mean(axis=0)
            if n[0] * c[0] + n[1] * c[1] < 0: n = -n      # normale vers l'exterieur du corps
            if n[1] < -0.45: out.append(t)                  # l'avant du personnage regarde vers -Y
    return out


def dominant(im):
    """Couleur du tissu : mediane des pixels non blancs du centre de l'image."""
    w, h = im.size
    c = im.crop((int(w * .3), int(h * .25), int(w * .7), int(h * .85))).resize((48, 48))
    px = [p for p in c.getdata() if min(p) < 238] or list(c.getdata())
    return tuple(sorted(p[k] for p in px)[len(px) // 2] for k in range(3))


def make_texture(im, dff, material, size=512):
    """Photo (vue de face) -> texture : la photo est PROJETEE sur le devant du corps (carte UV du modele),
    le reste (dos, cotes) prend la couleur du tissu."""
    w0, h0 = im.size                      # efface l'icone d'appareil photo des captures (en bas a gauche)
    bw = int(w0 * .13)
    im.paste(im.crop((int(w0 * .04) + bw, int(h0 * .82), int(w0 * .04) + 2 * bw, int(h0 * .98))), (int(w0 * .04), int(h0 * .82)))
    bg = Image.new('RGB', im.size, (255, 255, 255))
    box = ImageChops.difference(im, bg).convert('L').point(lambda v: 255 if v > 20 else 0).getbbox()
    if box: im = im.crop(box)
    col = dominant(im)
    if 'pants' in material or 'short' in material:      # bas : tissu uni (la carte du pantalon est trop decoupee)
        return Image.new('RGBA', (size, size), col + (255,))
    tex = np.zeros((size, size, 3), np.uint8); tex[:] = col
    verts, uv, names, meshes = load_mesh(dff)
    tris = front_tris(dff, material)
    if not tris: return Image.fromarray(tex).convert('RGBA')
    ids = sorted({v for t in tris for v in t})
    X = verts[ids, 0]; Z = verts[ids, 2]
    x0, x1, z0, z1 = X.min(), X.max(), Z.min(), Z.max()
    ph = np.asarray(im.convert('RGB')); H, W = ph.shape[:2]
    def photo_at(v):
        px = (verts[v, 0] - x0) / (x1 - x0) * (W - 1)
        py = (z1 - verts[v, 2]) / (z1 - z0) * (H - 1)
        return px, py
    for t in tris:
        if abs(verts[list(t), 0].mean()) > TORSO_HALF: continue                 # manches : couleur du tissu
        U = [((uv[v, 0] % 1.0) * size, (uv[v, 1] % 1.0) * size) for v in t]
        if max(u[0] for u in U) - min(u[0] for u in U) > size * 0.3 or max(u[1] for u in U) - min(u[1] for u in U) > size * 0.3: continue   # triangle etire / a cheval sur deux tuiles
        if 'torso' in material and sum(u[1] for u in U) / 3 < size * 0.36: continue    # ilots des manches / du col : couleur du tissu
        S = [photo_at(v) for v in t]
        minx = int(max(0, math.floor(min(u[0] for u in U)) - 1)); maxx = int(min(size - 1, math.ceil(max(u[0] for u in U)) + 1))
        miny = int(max(0, math.floor(min(u[1] for u in U)) - 1)); maxy = int(min(size - 1, math.ceil(max(u[1] for u in U)) + 1))
        (ax, ay), (bx, by), (cx, cy) = U
        den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(den) < 1e-6: continue
        gx, gy = np.meshgrid(np.arange(minx, maxx + 1) + 0.5, np.arange(miny, maxy + 1) + 0.5)
        l1 = ((by - cy) * (gx - cx) + (cx - bx) * (gy - cy)) / den
        l2 = ((cy - ay) * (gx - cx) + (ax - cx) * (gy - cy)) / den
        l3 = 1 - l1 - l2
        m = (l1 >= -0.06) & (l2 >= -0.06) & (l3 >= -0.06)
        if not m.any(): continue
        sx = np.clip(l1 * S[0][0] + l2 * S[1][0] + l3 * S[2][0], 0, W - 1).astype(int)
        sy = np.clip(l1 * S[0][1] + l2 * S[1][1] + l3 * S[2][1], 0, H - 1).astype(int)
        sub = tex[miny:maxy + 1, minx:maxx + 1]
        pix = ph[sy, sx]
        white = pix.min(axis=2) > 243          # fond blanc de la photo -> couleur du tissu
        sub[m & ~white] = pix[m & ~white]
    return Image.fromarray(tex).convert('RGBA')


def q(s):
    return s.replace('\\', '\\\\').replace('"', '\\"')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('images', nargs='*')
    ap.add_argument('--cat', required=True, choices=CATS)
    ap.add_argument('--corps', required=True, choices=MODEL)
    ap.add_argument('--modele')
    ap.add_argument('--liste', action='store_true')
    ap.add_argument('--root', type=Path, default=ROOT)
    a = ap.parse_args()
    root = a.root
    south = root / 'app/src/main/assets/clothes/south'
    cat = json.loads((south / 'catalogue.json').read_text(encoding='utf-8'))
    model = MODEL[a.corps]
    keys = CATS[a.cat]
    idx = next(i for i, g in enumerate(cat) if g['model'] == model and g['key'] == keys[0])
    g = cat[idx]
    if a.liste:
        seen = set()
        for it in g['items']:
            sig = (it['material'], it['apply'], it['remove'])
            if sig not in seen:
                seen.add(sig)
                print(it['name'], '->', it['material'])
        return
    if not a.modele or not a.images:
        sys.exit('Il faut --modele et au moins une image (voir --liste).')
    tpl = next((it for it in g['items'] if it['name'] == a.modele), None)
    if not tpl:
        sys.exit('Modele inconnu : %s (voir --liste)' % a.modele)
    if len(g['items']) + len(a.images) > 255:
        sys.exit('Trop d\'habits dans cette categorie (255 maximum).')
    out_dir = south / str(model) / 'custom'
    out_dir.mkdir(parents=True, exist_ok=True)
    new = []
    for path in a.images:
        p = Path(path)
        n = 1
        while any(it['name'] == 'cw_%s_%s_%d' % (a.cat, a.corps, n) for it in g['items'] + new):
            n += 1
        name = 'cw_%s_%s_%d' % (a.cat, a.corps, n)
        dff = root / 'app/src/main/assets/clothes/south' / ('maleskin/male.dff' if model == 7 else 'femaleskin/female.dff')
        img = Image.open(p).convert('RGB')
        make_texture(img, dff, tpl['material']).save(out_dir / (name + '.png'))
        th = img.copy(); th.thumbnail((256, 256)); th.save(out_dir / (name + '_thumb.jpg'), quality=88)
        new.append({'name': name, 'material': tpl['material'], 'texture': '%d/custom/%s.png' % (model, name),
                    'apply': tpl['apply'], 'remove': tpl['remove'], 'thumb': '%d/custom/%s_thumb.jpg' % (model, name)})
        print('Ajoute : %s (numero %d dans %s)' % (name, len(g['items']) + len(new), g['label']))
    g['items'].extend(new)
    text = json.dumps(cat, indent=2, ensure_ascii=False)
    (south / 'catalogue.json').write_text(text + '\n', encoding='utf-8')
    (south / 'catalogue.js').write_text('window.SouthCatalogue = ' + text + ';\n', encoding='utf-8')
    for h in (root / 'app/src/main/cpp/samp/gui/SouthClothes.h', root / 'app/src/main/cpp/samp32/gui/SouthClothes.h'):
        s = h.read_text(encoding='utf-8')
        start = s.index('inline const Item items%d[] = {' % idx)
        end = s.index('\n};', start)
        lines = ''.join('\n    {"%s","%s","%s","%s","%s"},' % (q(i['name']), q(i['material']), q(i['texture']), q(i['apply']), q(i['remove'])) for i in new)
        s = s[:end] + lines + s[end:]
        pat = re.compile(r'(\{%d,"%s","[^"]*","%s",items%d,)(\d+)(\})' % (model, keys[0], a.cat, idx))
        s, c = pat.subn(lambda m: m.group(1) + str(len(g['items'])) + m.group(3), s)
        if c != 1:
            sys.exit('Compteur du groupe introuvable dans ' + str(h))
        h.write_text(s, encoding='utf-8')
    print('OK : %d habit(s) ajoute(s).' % len(new))


if __name__ == '__main__':
    main()

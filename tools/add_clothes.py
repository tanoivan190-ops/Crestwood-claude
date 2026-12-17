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
enregistres des joueurs ne bougent pas). L'image est mise en 512x512 PNG.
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
        im = Image.open(p).convert('RGB')
        bg = Image.new('RGB', im.size, (255, 255, 255))   # coupe les bords blancs autour de la photo
        box = ImageChops.difference(im, bg).convert('L').point(lambda v: 255 if v > 20 else 0).getbbox()
        if box: im = im.crop(box)
        im.convert('RGBA').resize((512, 512), Image.LANCZOS).save(out_dir / (name + '.png'))
        new.append({'name': name, 'material': tpl['material'], 'texture': '%d/custom/%s.png' % (model, name),
                    'apply': tpl['apply'], 'remove': tpl['remove']})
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

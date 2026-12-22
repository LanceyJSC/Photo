"""Paints every card face, the unit plate faces, the number sheet and the effect textures for Unreal.
Reads the card table, so a new card only needs a line in the table and a photo. python build_cards.py"""
import os, re, sys, subprocess, tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); OUT = os.path.join(ROOT, 'Unreal', 'Import', 'Textures'); ART = os.path.join(ROOT, 'Art'); RULES = os.path.join(ROOT, 'Unreal', 'Source', 'FrontlineCommand', 'Rules')
NAT = {0: (38, 66, 118), 1: (112, 30, 48), 2: (58, 76, 92), 3: (150, 34, 24)}; TYPES = ['INFANTRY', 'TANK', 'ARTILLERY', 'FIGHTER', 'BOMBER', 'ORDER', 'COUNTERMEASURE']
KEYS = [(1, 'Blitz'), (2, 'Fury'), (4, 'Guard'), (8, 'Smokescreen'), (16, 'Ambush'), (32, 'Shock'), (64, 'Airborne')]
def font(w, s): return ImageFont.truetype(os.path.join(ART, 'fonts', f'SairaCondensed-{w}.ttf'), s)
def table():
    """Asks the C++ rules for the card list, so card text always matches the game."""
    src = '#include "FLRules.h"\n#include <cstdio>\nint main(){for(auto&c:FL::Cards())printf("%s\\t%d\\t%d\\t%s\\t%s\\t%s\\t%d\\t%d\\t%s\\n",c.Id,(int)c.Nation,(int)c.Type,c.Name,c.Short,c.Art,c.Keywords,c.Armor,FL::EffectText(c).c_str());}'
    with tempfile.TemporaryDirectory() as t:
        open(t + '/m.cpp', 'w').write(src); subprocess.run(['c++', '-std=c++20', '-I', RULES, t + '/m.cpp', RULES + '/FLRules.cpp', '-o', t + '/m'], check=True); return [l.split('\t') for l in subprocess.run([t + '/m'], capture_output=True, text=True, check=True).stdout.splitlines()]
def cover(im, w, h):
    k = max(w / im.width, h / im.height); im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS); x, y = (im.width - w) // 2, (im.height - h) // 2; return im.crop((x, y, x + w, y + h))
def grade(im):
    """One consistent film look over photos from many sources."""
    a = np.asarray(im.convert('RGB')).astype(float) / 255; g = a.mean(2, keepdims=True); a = g + (a - g) * .82; a = np.clip((a - .5) * 1.03 + .5, 0, 1) * np.array([1.03, 1., .94]); H, W = a.shape[:2]; y, x = np.mgrid[-1:1:H * 1j, -1:1:W * 1j]; a *= (1 - .20 * np.clip(x * x + y * y - .45, 0, 1))[..., None]; return Image.fromarray((np.clip(a, 0, 1) * 255).astype('u1'))
def bar(d, w, y0, y1, c):
    for y in range(y0, y1): t = (y - y0) / (y1 - y0); k = 1.18 - .42 * t; d.line((0, y, w, y), fill=tuple(int(min(255, v * k)) for v in c))
    for y in (y0, y1 - 4): d.rectangle((0, y, w, y + 4), fill=(150, 112, 56))
def fit(d, txt, w, weight, s):
    while d.textlength(txt, font=font(weight, s)) > w: s -= 2
    return font(weight, s)
def wrap(d, txt, f, w):
    L = ['']
    for q in txt.split(): t = (L[-1] + ' ' + q).strip(); L = L[:-1] + [t] if d.textlength(t, font=f) <= w else L + [q]
    return L
def ivory(d, xy, t, f): d.text((xy[0], xy[1] + 3), t, font=f, fill=(0, 0, 0), anchor='mm'); d.text(xy, t, font=f, fill=(240, 226, 192), anchor='mm')
def card(c):
    id_, nat, typ, name, short, art, kw, armor, text = c[0], int(c[1]), int(c[2]), c[3], c[4], c[5], int(c[6]), int(c[7]), c[8]
    ph = Image.open(os.path.join(ART, 'photos', art + '.webp')).convert('RGB'); W, H = 768, 1107; im = Image.new('RGB', (W, H)); im.paste(grade(cover(ph, W, 600)), (0, 0)); rng = np.random.default_rng(1)
    paper = np.array([196, 176, 138]) * (1 + .05 * rng.standard_normal((H - 720, W, 1))) - np.linspace(0, 22, H - 720)[:, None, None]; im.paste(Image.fromarray(np.clip(paper, 0, 255).astype('u1')).filter(ImageFilter.GaussianBlur(.8)), (0, 720)); d = ImageDraw.Draw(im); bar(d, W, 596, 724, NAT[nat])
    ivory(d, (W / 2, 658), name.upper(), fit(d, name.upper(), W - 70, 'ExtraBold', 82)); d.text((W / 2, 758), TYPES[typ], font=font('ExtraBold', 42), fill=tuple(int(v * .75) for v in NAT[nat]), anchor='mm')
    keys = [n for b, n in KEYS if kw & b] + (['Heavy armor'] if armor else []); y = 800; ink = (34, 28, 20); lines = ([(k, font('ExtraBold', 46)) for k in wrap(d, ' · '.join(keys), font('ExtraBold', 46), 660)] if keys else [])
    s = 46; f = font('SemiBold', s); L = wrap(d, text, f, 640) if text else []
    while len(L) * s * 1.05 > 215 - len(lines) * 48: s -= 2; f = font('SemiBold', s); L = wrap(d, text, f, 640)
    lines += [(t, f) for t in L]; tot = sum(q.size * 1.08 for _, q in lines); y += max(0, (215 - tot) / 2)
    for t, q in lines: d.text((W / 2, y + q.size * .54), t, font=q, fill=ink, anchor='mm'); y += q.size * 1.08
    im.save(os.path.join(OUT, f'T_Card_{id_}.jpg'), quality=90)
    if typ <= 4:
        W, H = 768, 642; im = grade(cover(ph, W, H)); d = ImageDraw.Draw(im); bar(d, W, 536, H, NAT[nat]); ivory(d, (W / 2, 588), short.upper(), fit(d, short.upper(), W - 270, 'ExtraBold', 80)); im.save(os.path.join(OUT, f'T_Plate_{id_}.jpg'), quality=90)
def noise(n, seed, octs=6, base=4):
    r = np.random.default_rng(seed); a = np.zeros((n, n))
    for o in range(octs): k = base * 2 ** o; g = r.random((k, k)); a += np.asarray(Image.fromarray(np.pad(g, 1, mode='wrap').astype('f4')).resize((int(n * (k + 2) / k),) * 2, Image.BICUBIC))[int(n / k):int(n / k) + n, int(n / k):int(n / k) + n] * .55 ** o
    return (a - a.min()) / (a.max() - a.min())
def save(n, a): Image.fromarray((np.clip(a, 0, 1) * 255).astype('u1')).save(os.path.join(OUT, n + '.png'))
def effects():
    n = 512; y, x = np.mgrid[-1:1:n * 1j, -1:1:n * 1j]; r = np.hypot(x, y); th = np.arctan2(y, x)
    for i in range(3):   # smoke puffs: lit from the upper left, soft ragged edge
        q = noise(n, 10 + i); al = np.clip((1.02 - r) * 1.7 + (q - .5) * 1.5 - .12, 0, 1) * np.clip((1 - r) * 5, 0, 1); gy, gx = np.gradient(np.asarray(Image.fromarray((al * q).astype('f4')).resize((64, 64), Image.BOX).resize((n, n), Image.BICUBIC))); l = np.clip(.62 + (gx + gy) * 13 + (q - .5) * .30, .30, 1); save(f'T_Puff{i}', np.dstack([l, l, l, al ** 1.3]))
    q = noise(n, 5, base=6); fl = np.clip(1.15 - r * (1.25 + .55 * np.sin(th * 7 + q * 5) * (r > .1) + .9 * (q - .5)), 0, 1) ** 1.6 * np.clip((1 - r) * 6, 0, 1); save('T_Flash', np.dstack([np.clip(fl * 2.2, 0, 1), np.clip(fl * 1.35, 0, 1) ** 1.5, np.clip(fl, 0, 1) ** 2.6, fl]))
    q = noise(n, 8); fb = np.clip((1 - r) * 2.2 + (q - .5) * 1.8 - .25, 0, 1) * np.clip((1 - r) * 5, 0, 1); save('T_Fire', np.dstack([np.clip(.35 + q * 1.1, 0, 1), np.clip(q * 1.1 - .22, 0, 1), np.clip(q * .9 - .5, 0, 1), fb]))
    g = np.clip(1 - r, 0, 1) ** 2.2; save('T_Glow', np.dstack([np.ones_like(g)] * 3 + [g])); q = noise(n, 9); sc = np.clip((1 - r) * 1.8 + (q - .5) * 1.3 - .2, 0, 1) * np.clip((1 - r) * 5, 0, 1); save('T_Scorch', np.dstack([.03 + q * .04] * 3 + [sc]))
    im = Image.new('RGBA', (1024, 512), (255, 255, 255, 0)); d = ImageDraw.Draw(im); f = font('ExtraBold', 118)   # numbers 0 to 31, eight across
    for i in range(32): d.text((i % 8 * 128 + 64, i // 8 * 128 + 62), str(i), font=f, fill=(255, 255, 255, 255), anchor='mm')
    im.save(os.path.join(OUT, 'T_Numbers.png')); b = np.full((1107, 768, 3), .06) * (1 + .25 * (noise(1107, 3)[:, :768, None] - .5)) * np.array([.8, 1., .75]); im = Image.fromarray((b * 255).astype('u1')); d = ImageDraw.Draw(im); g = (150, 112, 56)
    d.rectangle((26, 26, 742, 1081), outline=g, width=7); d.rectangle((44, 44, 724, 1063), outline=(84, 62, 32), width=3)
    P = lambda R, n=10, k=.42: [(384 + (R if i % 2 == 0 else R * k) * np.sin(i * 2 * np.pi / n), 553 - (R if i % 2 == 0 else R * k) * np.cos(i * 2 * np.pi / n)) for i in range(n)]
    d.ellipse((184, 353, 584, 753), outline=g, width=9); d.polygon(P(165), fill=g); im.save(os.path.join(OUT, 'T_CardBack.jpg'), quality=92)
if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); C = table(); [card(c) for c in C]; effects(); print(len(C), 'cards')

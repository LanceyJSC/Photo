"""Draws the four camouflage patterns and shoulder flags the soldiers wear, as tiles 75 cm across that repeat without a seam. python3 camo.py
Colours matched to photographs: US Scorpion W2 (OCP), British MTP, Russian EMR and Chinese Type 19."""
import os, numpy as np; from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); N = 1024
def field(sx, sy, seed, tilt=0.):
    """Smooth random blobs sx by sy pixels, wrapping round, spread evenly from 0 to 1."""
    r = np.random.default_rng(seed).standard_normal((N, N)); f = np.fft.fftfreq(N) * 2 * np.pi; X, Y = np.meshgrid(f, f); a = np.radians(tilt); u, v = X * np.cos(a) + Y * np.sin(a), -X * np.sin(a) + Y * np.cos(a); g = np.fft.ifft2(np.fft.fft2(r) * np.exp(-((u * sx) ** 2 + (v * sy) ** 2) / 2)).real; o = np.empty(N * N); o[np.argsort(g.ravel())] = np.linspace(0, 1, N * N); return o.reshape(N, N)
def rough(a, k, s, seed): b = a + k * (field(s, s * .6, seed) - .5); o = np.empty(N * N); o[np.argsort(b.ravel())] = np.linspace(0, 1, N * N); return o.reshape(N, N)
def pix(a, p): m = N // p; return np.kron(a[:m * p, :m * p].reshape(m, p, m, p).mean((1, 3)), np.ones((p, p)))
hexc = lambda s: np.array([int(s[i:i + 2], 16) for i in (0, 2, 4)], float)
def lay(img, mask, c, soft=None): m = (mask if soft is None else np.clip(mask, 0, 1)).astype(float)[..., None]; img[:] = img * (1 - m) + hexc(c) * m
def us():
    a = field(70, 34, 1)[..., None]; I = hexc('A39674') * a + hexc('8C8665') * (1 - a)
    lay(I, rough(field(46, 17, 2), .30, 6, 12) > .74, '6F7049'); lay(I, rough(field(40, 15, 3), .30, 6, 13) > .80, '7B6446'); g = np.clip((rough(field(52, 20, 4), .25, 7, 14) - .76) * 5, 0, 1); lay(I, g, '5E6242', 1); lay(I, rough(field(22, 6, 5, 8), .25, 4, 15) > .925, '463C2C'); lay(I, rough(field(18, 5, 6, -8), .25, 4, 16) > .93, 'C2B593'); return I
def uk():
    a = field(80, 60, 21)[..., None]; I = hexc('9B9672') * a + hexc('7F825A') * (1 - a)
    lay(I, rough(field(30, 62, 22, 28), .22, 5, 32) > .60, '5B6344'); lay(I, rough(field(24, 54, 23, 24), .22, 5, 33) > .74, '67523B'); lay(I, rough(field(12, 44, 24, 30), .18, 4, 34) > .90, '37352A'); lay(I, rough(field(10, 30, 26, 20), .18, 4, 36) > .935, 'B9AB82'); return I
def ru():
    p = 8; I = np.zeros((N, N, 3)) + hexc('6B7053'); f = lambda s, sx, sy: pix(rough(field(sx, sy, s), .55, 7, s + 9), p)
    lay(I, f(41, 24, 34) > .60, '414D36'); lay(I, f(42, 18, 26) > .74, '8C8560'); lay(I, f(43, 16, 24) > .80, '262B1F'); lay(I, f(44, 9, 9) > .93, '515E45'); return I
def cn():
    p = 4; f = lambda s, sx, sy: pix(rough(field(sx, sy, s), .75, 6, s + 9), p); a = pix(field(30, 22, 60), p)[..., None]; I = hexc('8F8D74') * (a > .45) + hexc('7B7C64') * (a <= .45)
    lay(I, f(61, 30, 20) > .64, '465A3C'); lay(I, f(62, 20, 13) > .84, '6E4C33'); lay(I, f(63, 16, 11) > .86, '2C2F22'); lay(I, f(64, 8, 7) > .94, 'A9A78F'); s = pix(np.random.default_rng(65).random((N, N)), p); lay(I, s > np.quantile(s, .985), 'B3B19A'); return I
def flags():
    W, H = 300, 190
    def new(c): im = Image.new('RGB', (W, H), c); return im, ImageDraw.Draw(im)
    im, d = new('#8E2A2A'); [d.rectangle((0, i * H / 13, W, (i + 1) * H / 13), fill='#C9C2AE') for i in range(1, 13, 2)]; d.rectangle((0, 0, W * .42, H * 7 / 13), fill='#26304E'); [d.ellipse((8 + c * 20 + (r % 2) * 10, 6 + r * 13, 14 + c * 20 + (r % 2) * 10, 12 + r * 13), fill='#D8D3C2') for r in range(7) for c in range(6 - r % 2)]; im.transpose(Image.FLIP_LEFT_RIGHT).save(f'{HERE}/flag_us.jpg', quality=92)   # stars lead on the right arm; drawn for the left it is turned back by the map
    im, d = new('#26304E'); [d.line(q, fill='#C9C2AE', width=36) for q in ((0, 0, W, H), (0, H, W, 0))]; [d.line(q, fill='#8E2A2A', width=13) for q in ((0, 0, W, H), (0, H, W, 0))]; d.rectangle((W / 2 - 30, 0, W / 2 + 30, H), fill='#C9C2AE'); d.rectangle((0, H / 2 - 30, W, H / 2 + 30), fill='#C9C2AE'); d.rectangle((W / 2 - 18, 0, W / 2 + 18, H), fill='#8E2A2A'); d.rectangle((0, H / 2 - 18, W, H / 2 + 18), fill='#8E2A2A'); im.save(f'{HERE}/flag_uk.jpg', quality=92)
    im, d = new('#CFCABB'); d.rectangle((0, H / 3, W, H * 2 / 3), fill='#2C4282'); d.rectangle((0, H * 2 / 3, W, H), fill='#9A2C2C'); im.save(f'{HERE}/flag_ru.jpg', quality=92)
    im, d = new('#A82A24'); star = lambda x, y, r: d.polygon([(x + r * (1 if i % 2 == 0 else .4) * np.sin(i * np.pi / 5), y - r * (1 if i % 2 == 0 else .4) * np.cos(i * np.pi / 5)) for i in range(10)], fill='#DDB93A'); star(55, 55, 32); [star(x, y, 11) for x, y in ((105, 22), (124, 45), (124, 74), (105, 96))]; im.save(f'{HERE}/flag_cn.jpg', quality=92)
if __name__ == '__main__':
    for n, f in dict(us=us, uk=uk, ru=ru, cn=cn).items(): I = f() * (.97 + .06 * field(3, 3, 99)[..., None]); Image.fromarray(np.clip(I, 0, 255).astype(np.uint8)).save(f'{HERE}/camo_{n}.jpg', quality=93)
    flags(); s = Image.new('RGB', (1640, 410)); [s.paste(Image.open(f'{HERE}/camo_{n}.jpg').resize((400, 400)), (i * 410, 0)) for i, n in enumerate(('us', 'uk', 'ru', 'cn'))]; import sys; len(sys.argv) > 1 and s.save(sys.argv[1])

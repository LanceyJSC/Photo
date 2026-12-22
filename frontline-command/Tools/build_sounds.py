"""Builds Art/sounds from real recordings in the FSD50K library (Freesound clips, CC0 or CC BY).
python build_sounds.py <cache dir>   needs numpy, curl and ffmpeg
Each clip is trimmed, levelled and, for the short dry gun recordings, given an open-field echo."""
import json, os, subprocess, sys, wave
from concurrent.futures import ThreadPoolExecutor
import numpy as np
BASE = 'https://huggingface.co/datasets/Fhrozen/FSD50k/resolve/main/'; SR = 44100
CACHE = sys.argv[1]; OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'Art', 'sounds')
# name: (Freesound id, what it is, echo amount, max seconds)
S = {
 'gun_abrams_1': (67519, 'M1A1 Abrams main gun', .5, 3), 'gun_abrams_2': (67521, 'M1A1 Abrams main gun', .5, 3), 'gun_abrams_3': (67522, 'M1A1 Abrams main gun', .5, 3),
 'gun_howitzer_1': (67505, 'Howitzer', .55, 3.5), 'gun_howitzer_2': (67508, 'Howitzer', .55, 3.5), 'gun_howitzer_3': (161343, 'Howitzer', .55, 3.5),
 'gun_apache_1': (67560, 'M230 chain gun, the Apache cannon', .3, 4), 'gun_apache_2': (67562, 'M230 chain gun, the Apache cannon', .3, 4),
 'gun_bradley_1': (67578, 'M242 chain gun, the Bradley cannon', .3, 4), 'gun_bradley_2': (67580, 'M242 chain gun, the Bradley cannon', .3, 4),
 'mg_m240_1': (67564, 'M240H machine gun', .25, 4), 'mg_m240_2': (67566, 'M240H machine gun', .25, 4), 'mg_50cal': (239138, '.50 calibre machine gun', .15, 4),
 'rifle_m16_1': (162398, 'M16 rifle, single shot', .3, 2.5), 'rifle_m16_2': (162397, 'M16 rifle, single shot', .3, 2.5), 'rifle_firefight': (67593, 'Rifle firefight', .2, 6),
 'mortar_fire': (426161, 'M224 mortar firing', .1, 3), 'mortar_impact': (426163, 'M224 mortar impact', .2, 4), 'rpg_fire': (249298, 'RPG launcher', .1, 4),
 'engine_leopard2': (161886, 'Leopard 2A4 tank accelerating', 0, 12), 'engine_tank_loop': (200303, 'Tank engine loop', 0, 10),
 'heli_apache_pass': (420442, 'Apache helicopter fly-over', 0, 7), 'heli_oh58_loop': (184412, 'OH-58 helicopter loop', 0, 6),
 'jet_f16_takeoff': (276291, 'F-16 taking off', 0, 14), 'jet_f35_pass': (431473, 'F-35A low fly-by', 0, 9), 'jet_f35c_pass': (162408, 'F-35C lift-off and fly-by', 0, 12), 'jet_f15_launch': (187708, 'F-15 launch', 0, 10), 'jet_a10_pass': (189644, 'A-10 fly-by', 0, 10),
 'explosion_1': (174281, 'Explosion', .3, 4), 'explosion_2': (182431, 'Explosive charge', .3, 4), 'explosion_grenade': (67470, 'M67 grenade explosion', .35, 3),
}
def fetch(p):
    f = os.path.join(CACHE, os.path.basename(p))
    if not os.path.exists(f): subprocess.run(['curl', '-sfL', '-m', '50', '-o', f + '.part', BASE + p], check=True); os.rename(f + '.part', f)
    return f
def read(f):
    b = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout; return np.frombuffer(b, '<f4').astype(float)
def field_echo(rng):
    """Open-field impulse response: a few distant slap-backs, then a dull tail (distance removes the highs first)."""
    n = int(2.4 * SR); t = np.arange(n) / SR; spec = np.fft.rfft(rng.standard_normal(n)); fr = np.fft.rfftfreq(n, 1 / SR); tail = np.fft.irfft(spec / (1 + (fr / 420) ** 2), n); tail *= np.exp(-t * 2.6) * np.minimum(1, t / .05); tail /= np.sqrt((tail ** 2).sum())
    for d, g in ((.11, .20), (.23, .16), (.41, .12), (.68, .07)): k = int(d * SR); tail[k:k + 90] += g * np.hanning(90) / 6
    return tail
def build(kv):
    n, (i, what, echo, sec) = kv; i = str(i); split = 'dev' if i in META['dev'] else 'eval'; m = META[split][i]; assert '/by-nc' not in m['license'] and 'sampling' not in m['license'], n
    x = read(fetch(f'clips/{split}/{i}.wav')); on = np.flatnonzero(abs(x) > .03 * abs(x).max()); x = x[max(0, on[0] - int(.004 * SR)):][:int(sec * SR)].copy(); k = min(len(x), int(.03 * SR)); x[-k:] *= np.linspace(1, 0, k)
    if echo:
        e = field_echo(np.random.default_rng(int(i))); L = len(x) + len(e); y = np.fft.irfft(np.fft.rfft(x, L) * np.fft.rfft(e, L), L); y *= echo * abs(x).max() / abs(y).max(); y[:len(x)] += x; x = y[:int((sec + 1.5) * SR)]; k = int(.25 * SR); x[-k:] *= np.linspace(1, 0, k)
    x *= .89 / abs(x).max()
    with wave.open(os.path.join(OUT, n + '.wav'), 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype('<i2').tobytes())
    return dict(file=n + '.wav', sound=what, title=m['title'], author=m['uploader'], license=m['license'], source=f'https://freesound.org/s/{i}/', changes='trimmed, levelled' + (', echo added' if echo else ''), seconds=round(len(x) / SR, 2))
os.makedirs(OUT, exist_ok=True); META = {s: json.load(open(fetch(f'metadata/{s}_clips_info_FSD50K.json'))) for s in ('dev', 'eval')}
with ThreadPoolExecutor(6) as ex: C = list(ex.map(build, S.items()))
json.dump(C, open(os.path.join(OUT, 'credits.json'), 'w'), indent=1); print(len(C), 'sounds'); [print(c['file'], c['seconds'], c['author'], c['license'].split('/licenses/')[-1].split('/publicdomain/')[-1]) for c in C]

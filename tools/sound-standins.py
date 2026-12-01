"""Stand-in sounds for Pip actions the museum set has no sound for.
Made from scratch with numpy at 22,050 Hz (the PS1 creek set's rate) so they sit with it.
They are placeholders: swap each for a generated sound later (prompts in docs/sound-plan.md).
usage: python3 standins.py OUTDIR"""
import sys, os, subprocess, numpy as np
from scipy.signal import butter, sosfilt
from scipy.io import wavfile

SR = 22050
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(7)

def t_(d): return np.arange(int(d * SR)) / SR
def noise(d): return rng.standard_normal(int(d * SR))
def env(n, a, d, curve=4.0):
    """attack a seconds, then exponential-ish decay over the rest"""
    t = np.arange(n) / SR; e = np.ones(n)
    ai = max(1, int(a * SR)); e[:ai] = np.linspace(0, 1, ai)
    rest = t[ai:] - t[ai] if n > ai else t[:0]
    e[ai:] = np.exp(-curve * rest / max(d, 1e-3))
    return e
def bp(x, lo, hi, o=2): return sosfilt(butter(o, [lo, hi], 'band', fs=SR, output='sos'), x)
def lp(x, f, o=2): return sosfilt(butter(o, f, 'low', fs=SR, output='sos'), x)
def hp(x, f, o=2): return sosfilt(butter(o, f, 'high', fs=SR, output='sos'), x)
def sweep_bp(x, f0, f1, q=3.0, steps=48):
    """band-pass whose centre moves from f0 to f1 (log), done in short overlapping chunks"""
    n = len(x); out = np.zeros(n); hop = n // steps; win = np.hanning(hop * 2)
    for i in range(steps):
        a = i * hop; seg = x[max(0, a - hop):a + hop]
        if len(seg) < 8: continue
        c = f0 * (f1 / f0) ** (i / (steps - 1)); lo, hi = c / (1 + 1 / q), min(c * (1 + 1 / q), SR / 2 - 50)
        y = bp(seg, lo, hi) * np.hanning(len(seg))
        out[max(0, a - hop):max(0, a - hop) + len(y)] += y
    return out
def tone(f, d, shape='sine'):
    t = t_(d); ph = 2 * np.pi * np.cumsum(np.broadcast_to(f, t.shape)) / SR if np.ndim(f) else 2 * np.pi * f * t
    return np.sin(ph) if shape == 'sine' else 2 * ((ph / (2 * np.pi)) % 1) - 1
def bell(f, d, partials=((1, 1), (2.76, .5), (5.4, .25), (8.93, .12)), decay=None):
    t = t_(d); y = np.zeros_like(t)
    for m, a in partials: y += a * np.sin(2 * np.pi * f * m * t) * np.exp(-t * (decay or 6) * (1 + m * .35))
    return y
def place(dst, src, at):
    i = int(at * SR); n = min(len(src), len(dst) - i)
    if n > 0: dst[i:i + n] += src[:n]
    return dst
def save(name, y, peak_db=-6.0):
    y = y - np.mean(y); y = y / (np.max(np.abs(y)) + 1e-9) * 10 ** (peak_db / 20)
    fade = min(len(y), int(.008 * SR)); y[-fade:] *= np.linspace(1, 0, fade)
    w = os.path.join(OUT, name + '.wav'); wavfile.write(w, SR, (y * 32767).astype(np.int16))
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', w, '-ac', '2', '-ar', str(SR), '-b:a', '80k', os.path.join(OUT, name + '.mp3')], check=True)
    os.remove(w)

# ---- sword swing: a quick airy whoosh that rises then falls; three takes so a combo never repeats ----
for k, (f0, f1, d) in enumerate([(700, 2600, .20), (600, 2300, .23), (800, 3000, .18)], 1):
    n = noise(d); x = sweep_bp(n, f0, f1, q=2.2) * np.sin(np.pi * np.linspace(0, 1, len(n))) ** 1.5
    x += .15 * hp(noise(d), 4000) * env(len(n), .01, d * .5)                    # a little edge of the blade
    save(f'pip_sword_swing_{k}', x, -8)

# ---- sword hits a creature: a cut, a thump and a short crunch ----
d = .32; y = np.zeros(int(d * SR))
place(y, hp(noise(.03), 2500) * env(int(.03 * SR), .001, .03), 0)
th = tone(np.linspace(140, 55, int(.16 * SR)), .16) * env(int(.16 * SR), .002, .12); place(y, th * 1.2, .004)
place(y, bp(noise(.12), 600, 2400) * env(int(.12 * SR), .002, .06) * .7, .01)
save('pip_sword_hit', y, -5)

# ---- sword hits rock, a wall or a shell: a bright clink ----
d = .45; y = bell(2300, d, ((1, 1), (1.47, .6), (2.09, .45), (2.97, .25)), decay=9)
place(y, hp(noise(.01), 3000) * .8, 0)
save('pip_sword_clink', y, -9)

# ---- a creature is beaten: a soft pop then a puff ----
d = .5; y = np.zeros(int(d * SR))
place(y, tone(np.linspace(300, 900, int(.06 * SR)), .06) * env(int(.06 * SR), .002, .05), 0)
pf = noise(.42); pf = sweep_bp(pf, 2500, 300, q=1.4) * env(len(pf), .02, .3, 3); place(y, pf * 1.3, .03)
save('foe_poof', y, -7)

# ---- chest opens: a wooden creak, a clunk, then a sparkle ----
d = 1.3; y = np.zeros(int(d * SR))
cn = int(.45 * SR); jit = 1 + .08 * np.sin(2 * np.pi * 23 * t_(.45)) + .05 * lp(rng.standard_normal(cn), 40) * 8
cr = tone(170 * jit * np.linspace(1, 1.35, cn), .45, 'saw'); cr = bp(cr, 300, 2200) * np.sin(np.pi * np.linspace(0, 1, cn)) ** .7
place(y, cr * .6, 0)
place(y, lp(noise(.08), 600) * env(int(.08 * SR), .001, .05) * 1.4, .45)          # lid thunks open
for i, f in enumerate([1568, 1976, 2349, 3136]):                                     # the sparkle (G6 B6 D7 G7)
    place(y, bell(f, .5, decay=7) * .35, .55 + i * .09)
save('chest_open', y, -6)

# ---- cracked wall breaks: a crack, a rumble, stones tumbling ----
d = 1.1; y = np.zeros(int(d * SR))
place(y, hp(noise(.02), 1500) * 1.2, 0)
rb = lp(noise(.9), 220, 3) * env(int(.9 * SR), .01, .6, 3); place(y, rb * 3, .01)
for i in range(16):
    at = .05 + rng.random() * .8; f = 500 + rng.random() * 1800
    place(y, bp(noise(.04), f * .7, f * 1.3) * env(int(.04 * SR), .001, .02) * (.5 + rng.random()) * (1 - at), at)
save('wall_break', y, -5)

# ---- small find (a findable item): three rising bell notes ----
d = 1.0; y = np.zeros(int(d * SR))
for i, f in enumerate([1047, 1319, 1568]): place(y, bell(f, .7, decay=5) * (.8 + i * .1), i * .1)
save('find_small', y, -7)

# ---- heart picked up: two warm notes ----
d = .7; y = np.zeros(int(d * SR))
for i, f in enumerate([784, 1175]):
    tt = t_(.5); place(y, (np.sin(2 * np.pi * f * tt) + .3 * np.sin(4 * np.pi * f * tt)) * env(len(tt), .005, .3, 3), i * .12)
save('heart_get', y, -8)

# ---- spikes spring up: a metal shink ----
d = .3; y = bell(3100, d, ((1, 1), (1.31, .7), (1.83, .4)), decay=14) * .6
sh = hp(noise(.12), 3500) * env(int(.12 * SR), .002, .07); place(y, sh, 0)
save('spikes_up', y, -10)

# ---- Pip rolls: a low whoosh with a scuff of dirt ----
d = .4; n = noise(d); y = sweep_bp(n, 300, 900, q=1.5) * np.sin(np.pi * np.linspace(0, 1, len(n)))
place(y, bp(noise(.15), 1500, 5000) * env(int(.15 * SR), .01, .1) * .4, .22)
save('pip_roll', y, -10)

# ---- foe spots Pip: a short rising chirp ----
d = .25; f = np.linspace(500, 1300, int(d * SR)); y = tone(f, d, 'saw'); y = lp(y, 3000) * env(len(y), .005, .2, 3)
save('foe_alert', y, -12)

# ---- map: pencil scribble (loop-able 1.2 s) and the map sheet unfolding ----
d = 1.2; n = noise(d); g = np.zeros(len(n))
for i in range(9):                                                                  # strokes
    a = int((.02 + i * .13) * SR); b = a + int((.06 + rng.random() * .05) * SR); g[a:b] = np.hanning(b - a)
y = bp(n, 2500, 7500) * g + .2 * bp(noise(d), 300, 900) * g
save('map_scribble', y, -14)
d = .7; n = noise(d); g = np.zeros(len(n))
for i in range(14):
    a = int(rng.random() * .6 * SR); b = a + int((.01 + rng.random() * .03) * SR); g[a:b] += np.hanning(b - a) * (.4 + rng.random())
y = bp(n, 1200, 6000) * g + .5 * lp(noise(d), 400) * env(len(n), .05, .6, 2)
save('map_unfold', y, -12)

# ---- survey pin pushed into the map: a wooden tock ----
d = .25; y = bell(900, d, ((1, 1), (2.3, .3)), decay=25); place(y, lp(noise(.02), 2000) * .5, 0)
save('map_pin', y, -9)
print('ok', len(os.listdir(OUT)))

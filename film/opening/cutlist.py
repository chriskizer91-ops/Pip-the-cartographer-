"""The film's clock. One line a shot: name, start (seconds), how it is drawn, what we see. Cuts sit on the song's bars."""
FPS = 24; END = 150.8
#   name   start    step  what (step 1 = every picture is drawn, 2 = every second one is drawn and the rest filled in)
SHOTS = [
 ('a1',   0.000, 2, 'the pen draws a coast, very close, by candle light'),
 ('a2',   3.390, 2, 'the Great Atlas on the desk; the ink bottle trembles and tips on the low note at 6.55'),
 ('a3',   6.770, 1, 'ink pours over the paper'),
 ('a4',  10.160, 1, 'ink races over the drawn lands and stops at the little drawn windmill'),
 ('b1',  13.520, 2, 'DROP. dawn over Windmill Rise'),
 ('b2',  16.900, 1, 'the cottage door, Pip steps out into the morning'),
 ('b3',  20.280, 2, 'Aunt Vellum gives him the spyglass, the blotted Atlas between them'),
 ('b4',  23.660, 2, 'quiet. Pip reads the map, looks up, north'),
 ('b5',  27.040, 1, 'he runs'),
 ('b6',  30.420, 1, 'up on the sail of the windmill'),
 ('b7',  33.800, 1, 'fast bits on the run of drum fills: 34.78 35.64 36.42'),
 ('b8',  37.190, 1, 'silence. he plants the spyglass on the pin and sees how big the world is'),
 ('c1',  40.570, 2, 'the cove: over his shoulder, the arch and the falls'),
 ('c2',  43.940, 2, 'riding the turtle'),
 ('c3',  47.320, 1, 'a sandstone block is a crab. roll, slash'),
 ('c4',  50.700, 2, 'the giant clam opens, light on his face'),
 ('d1',  54.080, 2, 'the mere in mist, a raft, the broken belfry'),
 ('d2',  57.460, 1, 'the bell rings and the tower rises whole out of the water'),
 ('d3',  60.830, 1, 'Pip leaps from stone to stone toward it'),
 ('e1',  64.220, 2, 'silence. Amberfall at dusk, Pip on a mossy hill, he lifts the horn'),
 ('e2',  67.600, 1, 'DROP. the hill stands up'),
 ('e3',  70.990, 1, 'Old Rootback walks among the giant trees, Pip on his back'),
 ('e4',  74.360, 1, 'Bramblehogs roll, Pip fights'),
 ('e5',  77.740, 1, 'silence. the edge of the crown, the feather, he leaps'),
 ('e6',  81.120, 1, 'he glides through the golden wood'),
 ('f1',  84.500, 1, 'down into the dark: the great cave opens under him'),
 ('f2',  87.880, 1, 'over the glowing lake on giant glowcaps, the moonbeam, the Vault'),
 ('f3',  91.260, 2, 'silence. he opens the map by lantern light, and the ink on it moves'),
 ('g1',  94.640, 1, 'DROP. the world of bare paper; the black tide rises'),
 ('g2',  98.020, 1, 'he runs, and where his boots land the ground turns real'),
 ('g3', 101.390, 1, 'from the side: Pip and the wave'),
 ('g4', 104.780, 1, 'arms of ink strike; the Clover Blade cuts one'),
 ('g5', 108.160, 1, 'from the front: his face, the wave behind him fills everything'),
 ('g6', 111.540, 2, 'from high above: one small fox, a sheet of paper, the black closing in'),
 ('g7', 114.910, 1, 'the edge of the last sheet. nowhere left to run'),
 ('g8', 118.300, 1, 'silence. the wave hangs over him. he lifts the brass pin'),
 ('h1', 121.670, 1, 'DROP. he plants it: colour bursts out over the paper'),
 ('h2', 125.060, 1, 'flying with the wave of colour: trees, hills, the windmill stand up out of the page'),
 ('h3', 128.440, 1, 'all the lands, all the friends'),
 ('h4', 131.820, 1, 'silence. Pip gets his breath back on a real hill; far north, one glint'),
 ('i1', 135.200, 2, 'the hero, the low sun, the whole world under him'),
 ('i2', 138.580, 2, 'TITLE'),
 ('j1', 141.950, 2, 'harp alone. night; the Atlas is whole again, but for the last sheet'),
 ('j2', 145.340, 2, 'on the blank sheet a teal line draws itself north. 149.41: one drop of ink falls'),
]
def table():
    r = []
    for i, (n, a, st, what) in enumerate(SHOTS):
        b = SHOTS[i + 1][1] if i + 1 < len(SHOTS) else END; f0, f1 = (int(-(-(x * FPS - 1e-6) // 1)) for x in (a, b)); r.append(dict(name=n, a=a, b=b, f0=f0, f1=f1, n=f1 - f0, step=st, what=what))
    return r
def seconds(name): q = next(x for x in table() if x['name'] == name); return q['n'] / FPS
def start(name): q = next(x for x in table() if x['name'] == name); return q['f0'] / FPS          # film time of the shot's first picture: a hit at film time H is at H - start(name) in the shot
FULL = {'a2': (36, 81), 'c1': (0, 30), 'c2': (48, 81), 'j2': (84, 114), 'i1': (26, 50)}      # step-2 shots that move fast for a moment: these pictures are all drawn
HARD = {'b7', 'g8', 'h3'}                                                    # shots with cuts inside
# name -> grade() options, or a function of the shot's own time
LOOK = {'a1': dict(exposure=1.15, sat=1.), 'a2': dict(exposure=1.05, sat=1.), 'a3': dict(exposure=1.12, glowk=.08), 'a4': dict(exposure=1.15, glowk=.07),
        'b1': dict(exposure=1.05, warm=.15, glowk=.12), 'b2': dict(exposure=1.08, sat=1.02), 'b3': dict(sat=1.05), 'b4': dict(exposure=1.03, glowk=.12), 'b5': dict(sat=1.04, warm=.2), 'b6': dict(exposure=1.05), 'b7': dict(sat=1.04, warm=.2), 'b8': dict(exposure=1.05, warm=.1, glowk=.12),
        'c1': dict(warm=.4, sat=1.08), 'c2': dict(warm=.3), 'c3': dict(warm=.4, contrast=1.13), 'c4': dict(exposure=.93, glowk=.12), 'd1': dict(exposure=1.04, sat=1.05, contrast=1.14, glowk=.11), 'd2': dict(contrast=1.14, glowk=.12, warm=.3), 'd3': dict(warm=.5, contrast=1.14),
        'e1': dict(exposure=1.10), 'e2': dict(exposure=1.10, sat=1.), 'e3': dict(exposure=1.05, sat=1.05), 'e4': dict(exposure=1.10, sat=1.03),
        'f1': dict(exposure=1.2, sat=1.1), 'f2': dict(exposure=1.1), 'f3': dict(exposure=1.12, warm=.3),
        'g1': dict(exposure=1.06, contrast=1.20, glowk=.10), 'g2': dict(exposure=1.05), 'g3': dict(exposure=1.25, contrast=1.16), 'g4': dict(exposure=1.05), 'g5': dict(exposure=1.15, contrast=1.14), 'g6': dict(sat=1.05), 'g7': dict(exposure=1.10, contrast=1.14),
        'h1': dict(exposure=1.05, glowk=.08), 'h2': dict(sat=1.06), 'h3': lambda t: dict(exposure=1.15 if t >= 2.54 else 1.), 'h4': dict(exposure=1.03, warm=.3), 'i1': dict(glowk=.05, contrast=1.2), 'i2': dict(glowk=.06, contrast=1.12, exposure=.95),
        'j1': dict(exposure=1.15), 'j2': dict(exposure=1.05, contrast=1.15)}
def look(name, t=0.):
    import importlib
    for k in (name, name[0]):
        v = LOOK.get(k)
        if v is not None: return v(t) if callable(v) else dict(v)
    return {}
if __name__ == '__main__':
    n = 0
    for q in table(): d = -(-q['n'] // q['step']); n += d; print(f"{q['name']} {q['a']:7.2f} {q['f0']:5d}-{q['f1']:5d} {q['n']:3d} pictures, {d:3d} drawn  {q['what']}")
    print(table()[-1]['f1'], 'pictures,', n, 'drawn')

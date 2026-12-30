"""Draws the finished film, shot after shot, on all processors. Stop it whenever you like: it goes on where it was.
   farm.py [shots…] [--spp 5] [--w 1280]"""
import subprocess, sys, os, time, cutlist
WHERE = {'a1': 'desk', 'a2': 'desk', 'j1': 'desk', 'j2': 'desk', 'a3': 'pour', 'a4': 'pour', 'h1': 'rise', 'h2': 'rise', **{f'b{i}': 'home' for i in range(1, 9)}, **{k: 'water' for k in ('c1', 'c2', 'c3', 'c4', 'd1', 'd2', 'd3')}, **{f'e{i}': 'amber' for i in range(1, 7)}, **{k: 'deep' for k in ('f1', 'f2', 'f3', 'h4', 'i1', 'i2')}, **{k: 'blank_a' for k in ('g1', 'g3', 'g5', 'g7')}, **{k: 'blank_b' for k in ('g2', 'g4', 'g6', 'g8', 'h3')}}
W0 = os.environ.get('PIPFILM', '/tmp/claude-0/s/749283666401/scratchpad'); H = os.path.dirname(os.path.abspath(__file__))
def wants(q):
    """the pictures Blender draws itself: every one, or every second plus the fast moments, and always the last"""
    a, b = cutlist.FULL.get(q['name'], (0, 0)); return sorted({i for i in range(q['n']) if i % q['step'] == 0 or a <= i < b} | {q['n'] - 1})
def sweep(d):
    """nobody else is drawing: left-over locks and point files of stopped runs go"""
    for p, e in ((d, '.lock'), (W0 + '/film/cache', '.pc2')):
        for f in (os.listdir(p) if os.path.isdir(p) else []):
            if f.endswith(e): os.remove(f'{p}/{f}')
def main():
    A = [a for a in sys.argv[1:] if not a.startswith('--')]; o = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d; A = [a for a in A if a not in (o('--spp', ''), o('--w', ''))]; T = {q['name']: q for q in cutlist.table()}
    for n in A or T:
        q = T[n]; d = f'{W0}/film/frames/{n}'; os.makedirs(d, exist_ok=True); ok = lambda i: os.path.exists(f'{d}/{i:04d}.exr')
        if all(ok(i) for i in range(q['n'])): print(n, 'is done', flush=True); continue
        t = time.time(); W = wants(q); print(time.strftime('%H:%M'), n, q['n'], 'pictures,', len(W), 'drawn', flush=True); a, b = cutlist.FULL.get(n, (0, 0))
        jobs = [['--every', str(q['step'])]] + ([['--from', str(a), '--to', str(b)]] if b else []) + [['--from', str(q['n'] - 1)]]
        for go in range(3):                                                  # a run that was stopped (memory) starts again where it was
            for j in jobs:
                L = range(*(int(j[j.index(k) + 1]) if k in j else z for k, z in (('--from', 0), ('--to', q['n']), ('--every', 1))))
                if all(ok(i) for i in L): continue
                sweep(d); r = subprocess.run([sys.executable, WHERE[n] + '.py', n, '--frames', *j, '--w', o('--w', '1280'), '--spp', o('--spp', '5')], cwd=H, env={**os.environ, 'NOSEAT': '1'}, stdout=open(f'{W0}/film/farm_{n}.log', 'a'), stderr=subprocess.STDOUT)
                if r.returncode: print('   ', n, 'stopped with', r.returncode, flush=True)
            if all(ok(i) for i in W): break
        else: print(n, 'FAILED', flush=True); continue
        if len(W) < q['n']: subprocess.run([W0 + '/rife/tv/bin/python', H + '/between.py', d] + (['--flip'] if n == 'j1' else []), stdout=subprocess.DEVNULL)
        m = [i for i in range(q['n']) if not ok(i)]; print('   ', n, f'{(time.time() - t) / 60:.1f} min', f'MISSING {m}' if m else '', flush=True)
if __name__ == '__main__': main()

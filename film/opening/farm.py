"""Draws the finished film, shot after shot, on all processors. Stop it whenever you like: it goes on where it was.
   farm.py [shots…] [--spp 5] [--w 1280]"""
import subprocess, sys, os, time, cutlist
WHERE = {'a1': 'desk', 'a2': 'desk', 'j1': 'desk', 'j2': 'desk', 'a3': 'pour', 'a4': 'pour', 'h1': 'rise', 'h2': 'rise', **{f'b{i}': 'home' for i in range(1, 9)}, **{k: 'water' for k in ('c1', 'c2', 'c3', 'c4', 'd1', 'd2', 'd3')}, **{f'e{i}': 'amber' for i in range(1, 7)}, **{k: 'deep' for k in ('f1', 'f2', 'f3', 'h4', 'i1', 'i2')}, **{k: 'blank_a' for k in ('g1', 'g3', 'g5', 'g7')}, **{k: 'blank_b' for k in ('g2', 'g4', 'g6', 'g8', 'h3')}}
W0 = os.environ.get('PIPFILM', '/tmp/claude-0/s/749283666401/scratchpad'); H = os.path.dirname(os.path.abspath(__file__))
def main():
    A = [a for a in sys.argv[1:] if not a.startswith('--')]; o = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d; A = [a for a in A if a not in (o('--spp', ''), o('--w', ''))]
    for q in cutlist.table():
        n = q['name']
        if A and n not in A: continue
        d = f'{W0}/film/frames/{n}'; have = len([f for f in os.listdir(d) if len(f) == 8]) if os.path.isdir(d) else 0
        if have >= q['n']: print(n, 'is done'); continue
        t = time.time(); print(time.strftime('%H:%M'), n, q['n'], 'pictures, step', q['step'], flush=True)
        for step in ([q['step'], None] if q['step'] == 2 else [1]):
            if step is None: r = subprocess.run([W0 + '/rife/tv/bin/python', H + '/between.py', d]); last = q['n'] - 1; r = r if os.path.exists(f'{d}/{last:04d}.exr') else subprocess.run([sys.executable, WHERE[n] + '.py', n, '--frames', '--from', str(last), '--w', o('--w', '1280'), '--spp', o('--spp', '5')], cwd=H, env={**os.environ, 'NOSEAT': '1'}, stdout=subprocess.DEVNULL)
            else: r = subprocess.run([sys.executable, WHERE[n] + '.py', n, '--frames', '--every', str(step), '--w', o('--w', '1280'), '--spp', o('--spp', '5')], cwd=H, env={**os.environ, 'NOSEAT': '1'}, stdout=open(f'{W0}/film/farm_{n}.log', 'a'), stderr=subprocess.STDOUT)
            if r.returncode: print(n, 'FAILED', r.returncode, flush=True)
        print('   ', n, f'{(time.time() - t) / 60:.1f} min', flush=True)
if __name__ == '__main__': main()

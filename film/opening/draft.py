"""A quick small moving draft of the film, to judge movement and cutting before the long drawing.   draft.py [shots..]"""
import subprocess, sys, os, time, cutlist, farm
from concurrent.futures import ThreadPoolExecutor
D = farm.W0 + '/film/draft'; os.makedirs(D, exist_ok=True); T = {q['name']: q for q in cutlist.table()}
def one(n):
    t = time.time(); r = subprocess.run([sys.executable, farm.WHERE[n] + '.py', n, '--frames', '--every', '1' if n in cutlist.HARD else '2', '--w', '512', '--spp', '2', '--threads', '2', '--out', D], cwd=farm.H, env={**os.environ, 'NOSEAT': '1'}, stdout=open(f'{D}/{n}.log', 'w'), stderr=subprocess.STDOUT); print(time.strftime('%H:%M'), n, r.returncode, f'{(time.time() - t) / 60:.1f} min', flush=True)
def queue(L): [one(n) for n in L]
if __name__ == '__main__':
    A = sys.argv[1:] or list(T); Q = [[n for n in A if n[0] in k] for k in ('ea', 'bcj', 'dfghi')]          # the heavy forest never runs twice at once
    with ThreadPoolExecutor(3) as P: list(P.map(queue, Q))

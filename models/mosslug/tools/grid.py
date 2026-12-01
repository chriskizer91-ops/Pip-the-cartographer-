# gridded crop of a sheet for reading coordinates: grid.py sheet(a|b) x0 y0 x1 y1 scale out.png
import sys, cv2, numpy as np
P = {'a': '/home/claude/work/refs/batch4/mosslug_turnaround.png', 'b': '/home/claude/work/refs/batch5/mosslug_turnaround_b.png'}
n, x0, y0, x1, y1, s, out = sys.argv[1], *map(int, sys.argv[2:7]), sys.argv[7]
im = cv2.imread(P[n])[y0:y1, x0:x1]; im = cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_NEAREST)
for x in range((x0 // 10 + 1) * 10, x1, 10):
    c = (0, 0, 255) if x % 50 == 0 else (90, 90, 90); X = (x - x0) * s
    if x % 50 == 0 or s >= 3: cv2.line(im, (X, 0), (X, im.shape[0]), c, 1)
    if x % 50 == 0: cv2.putText(im, str(x), (X + 2, 12), cv2.FONT_HERSHEY_SIMPLEX, .4, (0, 0, 255), 1)
for y in range((y0 // 10 + 1) * 10, y1, 10):
    c = (255, 0, 0) if y % 50 == 0 else (90, 90, 90); Y = (y - y0) * s
    if y % 50 == 0 or s >= 3: cv2.line(im, (0, Y), (im.shape[1], Y), c, 1)
    if y % 50 == 0: cv2.putText(im, str(y), (2, Y - 2), cv2.FONT_HERSHEY_SIMPLEX, .4, (255, 0, 0), 1)
cv2.imwrite(out, im)

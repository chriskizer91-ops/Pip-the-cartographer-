# zoomed crop of a sheet with a pixel grid, for reading coordinates. usage: grid.py sheet x0 y0 x1 y1 scale out
import sys, cv2, numpy as np
sys.path.insert(0, '/home/claude/work/models/puffcap/tools'); import seg
n, x0, y0, x1, y1, s, out = sys.argv[1], *map(int, sys.argv[2:6]), float(sys.argv[6]), sys.argv[7]
rgb = seg.load(f'/home/claude/work/refs/batch4/puffcap_turnaround_{n}.png')[y0:y1, x0:x1]
big = cv2.resize(rgb, None, fx=s, fy=s, interpolation=cv2.INTER_NEAREST)
for x in range((x0 // 20 + 1) * 20, x1, 20):
    X = int((x - x0) * s); cv2.line(big, (X, 0), (X, big.shape[0]), (0, 90, 255) if x % 100 else (255, 0, 255), 1)
    if x % 100 == 0: cv2.putText(big, str(x), (X + 2, 12), 0, .4, (255, 0, 255), 1)
for y in range((y0 // 20 + 1) * 20, y1, 20):
    Y = int((y - y0) * s); cv2.line(big, (0, Y), (big.shape[1], Y), (0, 90, 255) if y % 100 else (255, 0, 255), 1)
    if y % 100 == 0: cv2.putText(big, str(y), (2, Y - 2), 0, .4, (255, 0, 255), 1)
cv2.imwrite(out, cv2.cvtColor(big, cv2.COLOR_RGB2BGR))

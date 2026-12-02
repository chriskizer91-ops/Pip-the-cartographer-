#!/bin/sh
# cottage tile shrunk to 512 at pack time to keep the page under 450 KB (360-row game; the difference doesn't show)
cd /home/claude/work && python3 tools/epic/pack.py homestead --tile cottage=512,drawbridge=384 --kb 450 --title "Pip's homestead: the map cottage, farm props, the drawbridge and Aunt Vellum" --art "the H2 cottage sheet, the K3 farm kit and the C4 Aunt Vellum sheet"

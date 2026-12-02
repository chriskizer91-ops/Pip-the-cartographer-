#!/bin/sh
# belfry tile shrunk to 512 at pack time. This group is over the ~450 KB guideline (about 540 KB) because its mesh is big:
# two full belfry towers plus Fennimore, ~9,300 triangles in all.
cd /home/claude/work && python3 tools/epic/pack.py mere --tile belfry=512 --kb 545 --title "Mirrormere: the Sunken Belfry, the wetland kit, the Pondskater and Fennimore" --art "the H3 belfry sheet, the K4 wetland kit and the C5 and C6 sheets"

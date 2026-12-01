#!/bin/sh
# Packs the ten Cove works models into one atlas + mesh (watermill tile shrunk to 512 at pack time to keep the page under 450 KB)
cd /home/claude/work && python3 tools/epic/pack.py coveworks --tile watermill=512 --kb 450 --title "Conch Cove works: the watermill and the cove structures" --art "the H1 watermill sheet and the K2 cove structures kit"

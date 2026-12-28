#!/bin/sh
# Remakes src/extra/*.json from Christopher's libraries (they are only read). Needs python with numpy, scipy, pillow, meshoptimizer, xatlas.
#   tools/cast/all.sh <folder with the hare and fox GLBs> <fantasy-item-modeling-resource-> <The-cast-of-five…> <3d-model-construction…>/kit
cd "$(dirname "$0")" && python3 characters.py "$1" && python3 -W ignore blades.py "$2" "$3" && python3 ruins.py "$4"

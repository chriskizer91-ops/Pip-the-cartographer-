"""Expand section 6 of docs/epic-levels.md into one paste-ready prompt file (every block written out)."""
# usage: python3 tools/epic-image-prompts-gen.py docs/epic-levels.md docs/epic-image-prompts.md
import re, sys
src = open(sys.argv[1]).read()
sec = src[src.index('## 6. Shopping list'):]
STYLE = "Low-poly faceted 3D game model, flat-shaded triangular facets with visible hard edges, each facet filled with a chunky pixel-art texture (visible square pixels, light colour noise), PS1-era JRPG look, cute chibi proportions, bright saturated high-contrast colours, soft warm key light from upper left, plain warm tan background #E3BF95, centred, no text, no watermark."
KIT_G = STYLE.replace("plain warm tan background #E3BF95", "flat chroma-green #00FF00 background")
KIT_M = STYLE.replace("plain warm tan background #E3BF95", "flat magenta #FF00FF background")
TURN = "Turnaround sheet: front, three-quarter front, side, three-quarter back, back. Same scale, standing on one shared baseline, evenly spaced, orthographic camera, neutral standing pose with arms slightly away from the body."
TURN_C = "Turnaround sheet: front, three-quarter front, side, three-quarter back, back. Same scale, standing on one shared baseline, evenly spaced, orthographic camera."
TILE = "Seamless tileable pixel-art ground texture at 64×64 pixel scale, top-down, flat, no lighting or shadows, bright saturated colours, 16-colour palette, chunky pixels:"
WALL = "Seamless tileable pixel-art wall texture at 64×64 pixel scale, seen straight on, flat, no lighting or shadows, bright saturated colours, 16-colour palette, chunky pixels:"
STRIP = "Horizontal seamless panoramic strip, 4:1, tiles left to right, painterly with soft edges, bright storybook palette, no characters, no text:"
KIND = {'T': 'texture tile', 'B': 'backdrop layer', 'K': 'prop kit', 'H': 'building sheet', 'C': 'character sheet', 'I': 'item sheet'}
items = []   # (code, name, priority, prompt)
pack_p = None
for line in sec.splitlines():
    m = re.match(r'\*\*.*\((P\d)\)\*\*', line)
    if m: pack_p = m.group(1); continue
    m = re.match(r'- \*\*([A-Z]\d+) ([^*]+?)\.?\*\* *(.*)', line) or re.match(r'- \*\*([A-Z]\d+) ([^*(]+?) \(([^)]*)\)\.?\*\* *(.*)', line)
    if not m: continue
    m2 = re.match(r'- \*\*([A-Z]\d+) (.+?)\*\* *(.*)', line); code, head, body = m2.groups()
    head = head.rstrip('.')
    pm = re.search(r'\((P\d)[^)]*\)', head); pri = pm.group(1) if pm else pack_p
    magenta = 'magenta' in head
    name = re.sub(r'\s*\(.*?\)', '', head).strip()
    b = body.strip()
    creature = code in ('C2', 'C5', 'C9', 'C15')
    b = b.replace('[tile]', TILE).replace('[wall tile]', WALL).replace('[strip]', STRIP)
    b = b.replace('for the biome ', 'for a ').replace('flat chroma-green background', 'flat chroma-green #00FF00 background')
    b = b.replace('[kit block]', KIT_M if magenta else KIT_G).replace('[style block]', STYLE)
    b = b.replace('[turnaround block]', TURN_C if creature else TURN)
    b = b.replace('[orthographic three-quarter view]', 'Orthographic three-quarter view.')
    b = b.replace('[front, three-quarter, side, top-down]', 'Four views on one sheet: front, three-quarter, side, top-down. Same scale, orthographic camera.')
    b = b.replace('[three-quarter front and side]', 'Two views: three-quarter front and side, orthographic camera.')
    b = b.replace('[front, side, wings-spread pose]', 'Views: front, side, and a wings-spread pose. Same scale, orthographic camera.')
    b = b.replace('(used twice, as twins)', '')
    assert '[' not in b, (code, b)
    items.append((code, name[0].upper() + name[1:], pri, b, magenta))
# three new prompts for things the levels need that had no picture yet
EXTRA = [
 ('I1', 'Key items: Surveyor\'s Spyglass, Conch Horn, Wind Lens, Inkwell Quill', 'P1',
  "Four magic key items on one sheet, each shown from front, side and back, plus one image of a small orange fox in a teal scarf holding the spyglass to his eye and one of him blowing the horn: the Surveyor's Spyglass, a short brass telescope with three sliding sections, a teal leather grip and a small compass star on the end cap; the Conch Horn, a pink and cream spiral conch shell with a brass mouthpiece and a teal rope strap; the Wind Lens, a round glass lens in a brass ring with tiny swirling wind curls inside it and two small feather wings on the ring; the Inkwell Quill, a long white feather quill with a glowing golden nib and a drop of shining ink at its tip. " + STYLE),
 ('H7', 'The Weathercock Mill', 'P4',
  "A tall stone windmill for windy cliff tops: a slim grey-cream stone tower, a pointed red cap with a big brass rooster weathervane on top, six long cloth sails on a wooden hub, a small balcony with a rail around the cap, and kites tied to the balcony rail. Front, side, and three-quarter from above. " + STYLE),
 ('H8', 'The Great Amber Tree', 'P4',
  "A colossal ancient tree in an autumn forest, wide enough to hold a village: a huge red-brown trunk with deep furrows, roots like walls, shelf-fungus steps spiralling up the trunk, a rope bridge leading to a platform halfway up, and a vast crown of glowing amber and gold leaves. Front, side, and three-quarter from above. " + STYLE),
]
for c, n, p, b in EXTRA: items.append((c, n, p, b, False))
BATCH = {'P1': 'Batch 1: Conch Cove (build first)', 'P2': 'Batch 2: Windmill Rise and Mirrormere', 'P3': 'Batch 3: Lantern Deep and Bramblewick',
         'P4': 'Batch 4: Amberfall and Galecrest', 'P5': 'Batch 5: Meridian Vault, Starwatch Peak and the Blank Quarter'}
order = {'T': 0, 'B': 1, 'K': 2, 'H': 3, 'I': 4, 'C': 5}
out = ["# Pip the Cartographer: image prompts for the ten epic levels", "",
       f"Every prompt is written out in full, ready to paste. {len(items)} prompts in 5 batches, in the order they're needed. Batch 1 is everything for Conch Cove, the first level to build.", "",
       "**How to make them**",
       "- Attach the Pip concept picture (`art/reference/concept/pip_concept_34.png`) and the tropical cove picture (`art/reference/concept/tropical_cove_concept.png`) as references wherever the tool allows.",
       "- Make each prompt 2 to 4 times and keep the best one.",
       "- Name each file with its code first, for example `T1_beach_sand.png` or `C3_shellback.png`, so Claude can match it.",
       "- Put them in the repo under `art/reference/epic/` (one folder for all of them is fine), or upload them in the conversation that needs them.",
       "- Prop kits use a green background so the props can be cut out. The leafy kits and the jungle backdrops use **magenta** instead, because green leaves cut out badly from green.",
       "- Texture tiles should come out square and seamless. Backdrop strips should be about 4 times wider than they are tall.",
       "- Three prompts are new since the level plan: **I1** (the four new key items), **H7** (the Weathercock Mill) and **H8** (the Great Amber Tree). The levels need them and nothing had been drawn for them.", "",
       "| Batch | Count | For |", "|---|---|---|"]
for p in ['P1', 'P2', 'P3', 'P4', 'P5']:
    n = sum(1 for i in items if i[2] == p); out.append(f"| {p[1]} | {n} | {BATCH[p].split(': ',1)[1]} |")
out.append("")
for p in ['P1', 'P2', 'P3', 'P4', 'P5']:
    out += ["---", "", f"## {BATCH[p]}", ""]
    for code, name, pri, b, mag in sorted([i for i in items if i[2] == p], key=lambda i: (order[i[0][0]], int(i[0][1:]))):
        tag = KIND[code[0]] + (', magenta background' if mag or ('magenta' in b and code[0] == 'B') else '')
        out += [f"### {code} · {name} ({tag})", "```", b, "```", ""]
open(sys.argv[2], 'w').write('\n'.join(out))
print(len(items), 'prompts;', {p: sum(1 for i in items if i[2] == p) for p in BATCH})

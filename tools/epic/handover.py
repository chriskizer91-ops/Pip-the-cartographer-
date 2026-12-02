# Writes docs/models-epic.md: the hand-over sheet the level builder uses to swap its grey stand-ins for the real models.
#   python3 tools/epic/handover.py covefolk "Cove folk" coveworks "Cove works" ...
import sys, json, os, re
R = '/home/claude/work/'
pairs = list(zip(sys.argv[1::2], sys.argv[2::2]))
out = ["# Epic models: hand-over for the level builder", "",
       "Every model here is sculpted dense (a million triangles or more), painted from Christopher's pictures in "
       "`art/reference/epic/` and baked onto the small game model below. Built on branch `epic-models`.", "",
       "## How to use a group", "",
       "- Paste `models/<group>/<group>.js` into the game code (the viewer has it in `src/app.js` between `/* <<EPIC group>> */` markers) "
       "and merge `models/<group>/<group>.tex.json` into the texture data (`window.__TEX`).",
       "- Call the make function; it returns a `THREE.Group`. Units are metres (1 unit = 1 grid square), base at y = 0, facing +z.",
       "- Every model has `userData.anim(root, t, moving, dt)` (call it each frame), `play(name)` for the one-shots, "
       "`setFade(v)` (the camera dither fade) and `setFlash(v)` (hit flash).",
       "- `userData.floor` is where Pip can stand: `{ y, w, d }` (a box top, centred unless x/z are given), `{ y, r }` (round), "
       "or `{ profile: [[z, y], ...], w }` (a curved deck). `part` names the moving part a floor rides on.",
       "- `userData.parts` holds the named pivots the level can drive.", ""]
for g, label in pairs:
    order = [l.strip() for l in open(R + f'models/{g}/models.txt') if l.strip()]
    total = 0; rows = []
    for m in order:
        md = R + f'models/{g}/{m}/'
        if not os.path.exists(md + 'meta.json'): continue
        me = json.load(open(md + 'meta.json')); rp = json.load(open(md + 'report.json')) if os.path.exists(md + 'report.json') else {}
        tris = rp.get('tris') or rp.get('triangles') or me.get('tris')
        if isinstance(tris, dict): tris = tris.get('total') or sum(v for v in tris.values() if isinstance(v, int))
        total += int(tris or 0)
        acts = ', '.join(me.get('acts', [])) or 'none'
        rows.append((me['label'], me['make'], me['key'], tris, acts, me.get('doc', '')))
    tj = os.path.getsize(R + f'models/{g}/{g}.tex.json') // 1024 if os.path.exists(R + f'models/{g}/{g}.tex.json') else 0
    out += [f"## {label} (`{g}`)", "", f"{len(rows)} models, {total:,} triangles in all, {tj} KB of texture and mesh data. "
            f"List: `{g.upper()}_LIST`. Comparison pictures: `docs/screens/{g}_<key>_cmp.png`.", "",
            "| Model | Make (key) | Triangles | One-shots |", "|---|---|---|---|"]
    for lab, mk, key, tris, acts, doc in rows:
        out.append(f"| {lab} | `{mk}()` (`{key}`) | {tris:,} | {acts} |" if isinstance(tris, int) else f"| {lab} | `{mk}()` (`{key}`) | {tris} | {acts} |")
    out += ["", "Details (size, parts, floor):", ""]
    for lab, mk, key, tris, acts, doc in rows:
        out.append(f"- **{lab}:** {re.sub(r'^make\w+\([^)]*\):\s*', '', doc)}")
    out.append("")
open(R + 'docs/models-epic.md', 'w').write('\n'.join(out) + '\n')
print('docs/models-epic.md', len(out), 'lines')

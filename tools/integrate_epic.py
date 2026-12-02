# Adds (or refreshes) finished epic groups in the game's viewer source.
#   python3 tools/integrate_epic.py covefolk "Cove folk" coveworks "Cove works" ...
# For each group: puts models/<g>/<g>.js into src/app.js just before the TREES + PROPS line (between markers, so rerunning
# replaces it), adds a tab  epic_<g>: { label, group: [].concat(<G>_LIST), ... }  after the last tab line, and merges
# models/<g>/<g>.tex.json into src/tex.json (refuses key clashes with other groups). Then rebuild the viewer with src/build.py.
import sys, json, re
R = '/home/claude/work/'
pairs = list(zip(sys.argv[1::2], sys.argv[2::2]))
app = open(R + 'src/app.js').read(); texj = json.load(open(R + 'src/tex.json'))
MARK = '/* ======================= TREES + PROPS ======================= */'
for g, label in pairs:
    js = open(R + f'models/{g}/{g}.js').read().rstrip() + '\n'
    a, b = f'/* <<EPIC {g}>> */\n', f'/* <</EPIC {g}>> */\n'
    if a in app: app = re.sub(re.escape(a) + r'.*?' + re.escape(b), lambda m: a + js + b, app, flags=re.S)
    else: app = app.replace(MARK, a + js + b + MARK, 1)
    tab = f"  epic_{g}: {{ label: {json.dumps(label)}, group: [].concat({g.upper()}_LIST), target: .4, dist: 3, budget: 1000, note: '' }},\n"
    if f'  epic_{g}:' in app: app = re.sub(rf'  epic_{g}: .*\n', lambda m: tab, app)
    else:
        last = [m for m in re.finditer(r"^  (group\d+|epic_\w+): \{ label: .*\n", app, re.M)][-1]
        app = app[:last.end()] + tab + app[last.end():]
    new = json.load(open(R + f'models/{g}/{g}.tex.json'))
    for k in new:
        assert k.startswith(g + '_'), (g, k)
    texj.update(new)
    print(f'{g}: {len(js)//1024} KB of code, {sum(len(v) for v in new.values())//1024} KB of data, tab "{label}"')
# group items carry their own triangle budget (the task card's ceiling)
old_b = "info.target = c.y; info.dist = Math.max(1.6, h * 2.6); info.budget = h > 3 ? 1000 : 900;"
app = app.replace(old_b, "info.target = c.y; info.dist = Math.max(1.6, h * 2.6); info.budget = it.budget || (h > 3 ? 1000 : 900);")
# centre group items side to side too (leaning palms, bridges and lifts reach off their own origin)
old_c = "{ const b0 = new THREE.Box3().setFromObject(obj); obj.position.y = .06 - b0.min.y; }"
app = app.replace("obj.position.set(-c0.x, .06 - b0.min.y, -c0.z); }", "obj.position.set(-c0.x, it.sunk ? .06 : .06 - b0.min.y, -c0.z); }")
app = app.replace(old_c, "{ const b0 = new THREE.Box3().setFromObject(obj), c0 = b0.getCenter(new V3()); obj.position.set(-c0.x, it.sunk ? .06 : .06 - b0.min.y, -c0.z); }")
# group items with a walk cycle show the Walk button too
old = "document.getElementById('walkBtn').hidden = !(MODELS[m] && MODELS[m].walk);"
new = "document.getElementById('walkBtn').hidden = !(MODELS[m] && (MODELS[m].walk || (MODELS[m].group && MODELS[m].group[MODELS[m].pick || 0].walk)));"
app = app.replace(old, new)
open(R + 'src/app.js', 'w').write(app); json.dump(texj, open(R + 'src/tex.json', 'w'))
print('src/tex.json now', len(json.dumps(texj)) // 1024, 'KB')

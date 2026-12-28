"""Builds a small page with only Pip (and any model asked for) on a plain floor, for judging his look and his moves.
    python3 tools/tests/pip/studio.py <out folder> [app.js] [tex.json] [name]     -> <out folder>/<name>.html
The page has window.STUDIO: a renderer, a sun with a shadow map, MODELS and PIPMOTION. studio.js drives it."""
import json, os, re, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
out = sys.argv[1]; appf = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, 'src', 'app.js'); texf = sys.argv[3] if len(sys.argv) > 3 else os.path.join(ROOT, 'src', 'tex.json'); name = sys.argv[4] if len(sys.argv) > 4 else 'studio'
os.makedirs(out, exist_ok=True)
app = open(appf).read(); START, STOP = 'const V3 = THREE.Vector3', '/* ======================= RENDERER + BACKDROP'
models = app[app.index(START):app.index(STOP)]
loader = re.search(r'const loader = new THREE\.TextureLoader\(\);\nfunction tex\(.*?\n}\n', app, re.S).group(0)
names = re.findall(r'^function (make\w+)\s*\(', models, re.M) + [n for n in ('pipSetBlade', 'pipHold', 'pipMood', 'bakeSit', 'SIT') if re.search(r'^(?:function|const) ' + n + r'\b', models, re.M)]
motion = os.path.join(ROOT, 'shared', 'pipmotion.js'); motion = open(motion).read() if os.path.exists(motion) and 'PIPMOTION' in app else 'const PIPMOTION = null;'
html = '''<!doctype html><meta charset="utf-8"><style>body{margin:0;background:#cfd8c8}canvas{display:block}</style><canvas id="cv"></canvas>
<script>window.__TEX = %s;%s</script>
<script type="importmap">{"imports":{"three":"./three.module.js"}}</script>
<script type="module">
import * as THREE from 'three';
const MODELS = (() => { const TEX = window.__TEX;
%s
%s
return { pipPlay, tex, %s }; })();
%s
%s
</script>''' % (open(texf).read().replace('</', '<\\/'), 'window.__RETRO = true;' if 'retro' in name else '', loader, models, ', '.join(dict.fromkeys(names)), motion, open(os.path.join(HERE, 'studio-page.js')).read())
open(os.path.join(out, name + '.html'), 'w').write(html); shutil.copy(os.path.join(ROOT, 'levels', 'three.module.js'), out)
print(os.path.join(out, name + '.html'), len(html))

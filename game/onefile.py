"""Packs the whole game into ONE html file that needs nothing else (no folder, no internet): for keeping, sending and
playing by just opening it.

    python3 game/onefile.py [built game folder] [three.module.js] [out file]
                            (defaults: game/dist, levels/three.module.js, game/dist/pip-the-cartographer.html)

The seven pages repeat most of what they hold, so each different piece (a line of code, a picture, a sound) is kept once and
every page is a list of pieces; the words are also squeezed (gzip). Opening the file puts the title page together in a frame;
going to another level puts that page together in a fresh frame, so each level still starts clean and the last one's memory is
given back. In the packed pages `location` is PIPLOC, which asks the file for another page instead of the web."""
import sys, os, re, json, gzip, base64
HERE = os.path.dirname(os.path.abspath(__file__)); A = sys.argv[1:]
SRC = A[0] if A else os.path.join(HERE, 'dist'); THREE = A[1] if len(A) > 1 else os.path.join(HERE, '..', 'levels', 'three.module.js')
OUT = A[2] if len(A) > 2 else os.path.join(HERE, 'dist', 'pip-the-cartographer.html')
CAT = json.load(open(os.path.join(HERE, 'levels.json'))); PAGES = [L['file'] for L in CAT['levels'].values() if L.get('file')] + [CAT['builder']]
DATA = re.compile(r'(data:[a-z]+/[a-z0-9.+-]+;base64,[A-Za-z0-9+/=]{200,}|[A-Za-z0-9+/=]{400,})')   # pictures, sounds, and the models' shapes
three = 'data:text/javascript;base64,' + base64.b64encode(open(THREE, 'rb').read()).decode()
FONTS = '<style id="fonts">' + open(os.path.join(HERE, 'fonts', 'fonts.css'), encoding='utf-8').read() + '</style>'
words, wi, big, bi, pages = [], {}, [], {}, {}
for f in PAGES:
    s = open(os.path.join(SRC, f), encoding='utf-8').read()
    s, n = re.subn(r'(<script type="importmap">\{"imports":\{"three":")[^"]+(")', lambda m: m[1] + three + m[2], s)
    if n != 1: sys.exit(f + ': no import map found')
    s, n = re.subn(r'<link [^>]*href="https://fonts\.googleapis\.com/css2[^>]*>', lambda m: FONTS, s)
    if n != 1: sys.exit(f + ': the fonts line has moved')
    s = re.sub(r'<link rel="(?:preconnect|modulepreload)"[^>]*>\n?', '', s)
    s = re.sub(r'<link rel="artifact-thumbnail"[^>]*>\n?|<meta name="claude:search"[^>]*>\n?', '', s)
    s = re.sub(r'<head[^>]*>', lambda m: m[0] + '<script>window.PIPLOC = parent.PIPONE.loc; if (parent.PIPONE.mem) Object.defineProperty(window, "localStorage", { value: parent.PIPONE.mem });</script>', s, count=1)
    if 'parent.PIPONE.loc' not in s: s = s.replace('<meta charset', '<script>window.PIPLOC = parent.PIPONE.loc; if (parent.PIPONE.mem) Object.defineProperty(window, "localStorage", { value: parent.PIPONE.mem });</script><meta charset', 1)
    if 'parent.PIPONE.loc' not in s: sys.exit(f + ': no place for the first script')
    seq = []
    for part in DATA.split(s):
        if DATA.fullmatch(part):
            if part not in bi: bi[part] = len(big); big.append(part)
            seq.append(-1 - bi[part]); continue
        part = re.sub(r'(?<![\w.$])location(?=\.(?:hash|search|reload|href|pathname)\b)', 'PIPLOC', part)
        for line in part.splitlines(True):
            if line not in wi: wi[line] = len(words); words.append(line)
            seq.append(wi[line])
    pages[f] = seq
    web = set(re.findall(r'(?:src|href)="(https?://[^"]+)"|url\((https?://[^)]+)\)|import [^\n]{0,80}from [\'"](https?://[^\'"]+)', DATA.sub('', s)))
    if web: print('  %s still asks the web for: %s' % (f, sorted(x for t in web for x in t if x)))
pack = base64.b64encode(gzip.compress(json.dumps({'words': words, 'pages': pages}, ensure_ascii=False, separators=(',', ':')).encode(), 9)).decode()
html = '''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Pip the Cartographer</title>
<meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1, user-scalable=no">
<style>html,body{margin:0;height:100%;overflow:hidden;background:#f3e6c4;overscroll-behavior:none}iframe{position:fixed;inset:0;width:100%;height:100%;border:0}
#say{position:fixed;inset:0;display:flex;align-items:center;justify-content:center;text-align:center;padding:24px;font:600 18px/1.5 Georgia,serif;color:#5b4326}</style></head>
<body><div id="say">Unrolling the map…</div>
<script type="application/json" id="big">''' + json.dumps(big, separators=(',', ':')) + '''</script>
<script type="text/plain" id="pack">''' + pack + '''</script>
<script>
(async () => {
  const el = document.getElementById('say'), HOME = ''' + json.dumps(CAT['levels'][CAT['title']]['file']) + ''';
  // a browser that keeps nothing for a file opened from the phone: progress then lasts as long as the file stays open
  let mem = null; try { localStorage.setItem('pip.t', '1'); localStorage.removeItem('pip.t'); } catch (e) { const M = new Map(); mem = { getItem: k => M.has(String(k)) ? M.get(String(k)) : null, setItem: (k, v) => { M.set(String(k), String(v)); }, removeItem: k => { M.delete(String(k)); }, clear: () => M.clear(), key: i => [...M.keys()][i] ?? null, get length() { return M.size; } }; }
  const one = window.PIPONE = { mem, page: HOME, hash: '', search: location.search, next: 0, show: null };
  const go = href => { const m = String(href).match(/([\\w-]+\\.html)?(\\?[^#]*)?(#.*)?$/); if (m[1]) one.page = m[1]; one.hash = m[3] || ''; one.search = m[2] || ''; clearTimeout(one.next); one.next = setTimeout(() => one.show(), 0); };
  one.loc = { get hash() { return one.hash; }, get search() { return one.search; }, get pathname() { return '/' + one.page; }, get href() { return 'https://pip.invalid/' + one.page + one.search + one.hash; }, set href(h) { go(h); },
    reload() { if (one.hash !== '#title' && !(one.page === HOME && !one.hash)) one.hash = one.hash.startsWith('#from-') || one.hash === '#play' ? '#back' : one.hash; clearTimeout(one.next); one.next = setTimeout(() => one.show(), 0); } };
  try {
    const big = JSON.parse(document.getElementById('big').textContent), raw = Uint8Array.from(atob(document.getElementById('pack').textContent), c => c.charCodeAt(0));
    const { words, pages } = await new Response(new Blob([raw]).stream().pipeThrough(new DecompressionStream('gzip'))).json();
    document.getElementById('big').remove(); document.getElementById('pack').remove();
    let frame = null;
    one.show = () => { if (!pages[one.page]) one.page = HOME; if (frame) frame.remove(); frame = document.createElement('iframe'); frame.allow = 'autoplay; clipboard-write; fullscreen'; frame.title = 'Pip the Cartographer';
      try { location.replace('#' + one.page); } catch (e) { /* only so that opening it again finds this level */ }
      frame.addEventListener('load', () => { try { frame.contentWindow.focus(); } catch (e) { /* a click will do it */ } });
      frame.srcdoc = pages[one.page].map(i => i < 0 ? big[-1 - i] : words[i]).join(''); document.body.appendChild(frame); };
    const again = decodeURIComponent(location.hash.slice(1)); if (pages[again]) { one.page = again; one.hash = again === ''' + json.dumps(CAT['builder']) + ''' ? '' : '#back'; }
    addEventListener('focus', () => { try { frame.contentWindow.focus(); } catch (e) { /* fine */ } });
    one.show();
  } catch (e) { el.textContent = 'This browser could not open the game. Please try it in an up to date Chrome.'; console.error(e); }
})();
</script></body></html>
'''
open(OUT, 'w', encoding='utf-8').write(html)
print('%s: %.1f MB (%d pages, %d pictures and sounds kept once, %.1f MB of words)' % (OUT, os.path.getsize(OUT) / 1e6, len(pages), len(big), len(pack) / 1e6))

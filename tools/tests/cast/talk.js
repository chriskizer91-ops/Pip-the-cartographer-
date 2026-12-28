/* With the new screen (shared/hud.js) in the build: walk up, Talk, read the lines, then the Race or Dye scarf button.
     node tools/tests/cast/talk.js <dist> <out folder> [phone|laptop] */
const K = require('../../shots/kit.js'), path = require('path');
(async () => { const [dist, out, size = 'phone'] = process.argv.slice(2), s = await K.serve(dist);
  for (const [id, page, dx, dz, label] of [['europa', 'index.html', 1.9, .2, 'Dye scarf'], ['callisto', 'index.html', 1.5, 1.2, 'Race']]) { const g = await K.open(s, page + '?flags=#play', { size }); await g.run(5);
    if (!await g.eval("typeof HUD !== 'undefined' || !!document.getElementById('promptBtn')")) { console.log('no HUD in this build'); break; }
    await g.eval(`{ const s = document.createElement('style'); s.textContent = '#gCard{display:none!important}'; document.head.append(s); const G = LEVEL_TEST.game, W = G.world, n = window.N = W.npcs.find(n => n.id === '${id}'), q = n.m.position; W.pip.position.set(q.x + ${dx}, 0, q.z + ${dz}); W.py = W.surfAt(q.x + ${dx}, q.z + ${dz}); W.camPos.copy(W.pip.position); W.camPos.y = W.py; G.cam.yaw = .6; W.coins = 30; }`);
    const shot = async n => g.shot(path.join(out, id + '_' + size + '_' + n + '.png')), seen = [], press = () => g.eval("document.getElementById('promptBtn').dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, cancelable: true }))");
    await g.run(60); seen.push(await g.eval("document.getElementById('promptBtn').innerText.trim()")); await shot('1near'); await press(); await g.run(70); await shot('2talk');
    for (let i = 0; i < 8; i++) { await g.eval("document.getElementById('pipTalk').classList.contains('on') && document.getElementById('pipTalk').querySelector('.box, .next').dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, cancelable: true }))"); await g.run(12); if (!await g.eval("document.getElementById('pipTalk').classList.contains('on')")) break; }
    await g.run(40); seen.push(await g.eval("document.getElementById('promptBtn').innerText.trim()")); await shot('3offer'); await press(); await g.run(id === 'europa' ? 40 : 60); await shot('4go'); await g.run(id === 'europa' ? 5 : 230); await shot('5on');
    console.log(id, size, 'button said:', JSON.stringify(seen), seen[1].replace(/\s*E$/, '') === label ? 'ok' : 'BAD', g.errs.join('|').slice(0, 500)); await g.close(); }
  await s.close(); })();

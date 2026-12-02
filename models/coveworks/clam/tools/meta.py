# meta.json for the packer: key, make, one-shots, rig (hinge, shut / open lid angles, pearl), counts from the bake
import json
D = '/home/claude/work/models/coveworks/clam/'
rig = json.load(open(D + 'out/rig.json')); bk = json.load(open(D + 'out/bake.json'))
meta = {'key': 'clam', 'label': 'Giant clam', 'make': 'makeGiantClam', 'acts': ['open', 'close'],
        'note': 'Ribbed pink giant clam with a scalloped cream rim; open swings the lid up on its back hinge to show the faintly glowing pearl, close drops it shut.',
        'dense': bk['dense_tris'],
        'doc': 'makeGiantClam(): %.1f m wide, %.1f m tall shut; parts body (bottom shell, still), lid (top shell on a hinge pivot at the back: userData.setOpen(0..1), 1 = %.0f deg up) and pearl (own piece, faint glow); no floor; one-shots open / close' % (rig['size'][0], rig['size'][1], __import__('math').degrees(rig['open'])),
        'rig': {'hinge': rig['hinge'], 'closed': round(rig['closed'], 4), 'open': round(rig['open'], 4), 'pearl': rig['pearl'], 'pearlR': rig['pearlR'], 'lip': rig['lip']}}
json.dump(meta, open(D + 'meta.json', 'w'), indent=1); print('meta ok', bk['game_tris'])

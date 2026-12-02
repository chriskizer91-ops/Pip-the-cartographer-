# meta.json for the packer: key, make, rig (floor, length, stilt places), counts from the bake
import json, numpy as np
D = '/home/claude/work/models/mere/boardwalk/'
bk = json.load(open(D + 'out/bake.json')); g = np.load(D + 'out/game.npz'); rig = json.load(open(D + 'out/rig.json'))
p = g['pos_walk']; fl = rig['floor']
meta = {'key': 'boardwalk', 'label': 'Boardwalk on stilts', 'make': 'makeBoardwalk', 'acts': [],
        'note': 'A 4 m plank boardwalk section on six square stilts with bolted clamp blocks and mossy, stone-studded feet; sections tile end to end.',
        'dense': bk['dense_tris'],
        'doc': 'makeBoardwalk(opt): a %.1f m long, %.2f m wide plank deck (along z, ends flush at z = -2 / +2, so sections tile with origins 4 m apart), '
               'top %.2f m above the stilt feet (y = 0), centred on x = 0; six stilts in three pairs with clamp blocks, bolts and stones; one still piece; '
               'floor = the flat deck top between the stilt caps { y %.2f, w %.2f, d %.2f }; opt.sections = n builds n sections toward -z; no one-shots' % (rig['len'], rig['deckW'], fl['y'], fl['y'], fl['w'], fl['d']),
        'rig': {'floor': fl, 'deckW': rig['deckW'], 'len': rig['len'], 'stilts': rig['stilts'], 'stiltHalf': rig['stiltHalf'], 'stiltTop': rig['stiltTop'],
                'w': round(float(p[:, 0].max() - p[:, 0].min()), 3), 'd': round(float(p[:, 2].max() - p[:, 2].min()), 3), 'h': round(float(p[:, 1].max()), 3)}}
json.dump(meta, open(D + 'meta.json', 'w'), indent=1); print('meta ok', bk['game_tris'], meta['rig']['w'], meta['rig']['d'], meta['rig']['h'])

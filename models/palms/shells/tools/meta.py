# meta.json for the packer: key, make, rig (size, shell centres and radii for collision), counts from the bake
import json
D = '/home/claude/work/models/palms/shells/'
rig = json.load(open(D + 'out/rig.json')); bk = json.load(open(D + 'out/bake.json'))
meta = {'key': 'shells', 'label': 'Seashell cluster', 'make': 'makeShellCluster', 'acts': [],
        'note': 'A little cluster of seashells: a big pink-striped scallop standing at the back, an orange spiral conch, a small pink scallop and a small cream one.',
        'dense': bk['dense_tris'],
        'doc': 'makeShellCluster(opts): 0.6 m wide, %.2f m tall cluster of 4 shells centred on the origin; one still piece (cluster); no floor; no one-shots; opts { mat }' % rig['size'][1],
        'rig': {'size': rig['size'], 'shells': [{'c': rig['centres'][n], 'r': rig['r'][n]} for n in ('big', 'conch', 'pink', 'cream')]}}
json.dump(meta, open(D + 'meta.json', 'w'), indent=1); print('meta ok', bk['game_tris'], meta['rig']['size'])

# Lantern Deep (Level 5): progress

Third level builder, branch `levels-3`. The plan agreed with Christopher on Dec 2, 2026 is in the project as
`claude/pip-lantern-deep-plan.md`:
- **Size:** 5 times Level 0, built in stacked floors.
- **The Gale Feather is expected:** its glide is on the main path.
- **Challenge:** a Grandcap boss fight and puzzles.
- **The ink:** a hint only.

## Day 1 (Dec 2): the grey-box

**Size:** 248 × 252 m (62,496 m², 5 times Conch Cove Level 0).

**The floors, top to bottom:**
- **The mine door, 40 m** (north-west): in from Bramblewick. The cart waits at its platform.
- **The Echo Hall and the north ledge, 24 m** (north-east).
- **The west ledge and the crystal gallery, 20 m:** across the chasm from the north ledge.
- **The Puffcap grove, 12 m** (east): the Glowcap Lantern's pedestal and the cart's station.
- **The south caverns, 12 m:** Digby's camp, the stalagmite wood, the root curtain and the root chamber, and the unseen bridge.
- **The shore, 2 m:** round the glowing lake (0 m). It includes Grandcap's beach (south-west) and the waterfall grotto (south, in from Conch Cove).
- **The moonlit island, 3 m:** the Vault rock and its round door, with ink seeping round the frame.

**The main path:**
1. Ride the cart, 500 m, about 29 s.
2. Get the lantern.
3. Cross the lantern-only bridge up to the Echo Hall.
4. Go through the cracked wall onto the north ledge.
5. Glide 24 m over the chasm (needs the Gale Feather).
6. Walk the crystal gallery and its ramp down to Grandcap's beach.
7. Get past Grandcap.
8. Jump across five giant glowcaps to the island and the door.

**The cart ride:**
- It takes 29 s. It swoops low over the lake (4 m up) to the grove.
- **Lean left** (stand on the cart's left side) at the first fork and it runs to Digby's camp.
- **Lean right** at the second fork and it runs to a walled siding with a chest. It waits there while Pip is inside, then goes back and on to the grove.
- **Calling it:** stand still by either end and it comes. Stand on it at either end and it goes.

**Secrets laid out:**
- the second fork's siding (chest)
- the unseen bridge (to a chest on a pillar)
- the root curtain (to the root chamber, with a chest)
- the grotto chest
- Grandcap's chest
- one by the grove's east wall

### Numbers

| What | Result |
|---|---|
| Trap squares (dead ends) | **0** (trap map: `screens/greybox-traps-map.png`) |
| Main route, the mine door to the Vault door | **188 s** with no STUCK (cart 29 s, glide 6 s, five glowcap hops) |
| Way back, the island to the mine door | the glowcaps back, the shore, up to the south caverns and the grove, then call the cart and ride up: 70 s from the grove |
| South route (caverns, root chamber, unseen bridge, grotto, out) | **132 s** with no STUCK |
| Forks | lean left goes to Digby's camp (15 s), lean right to the walled siding (19 s) and back on to the grove |
| Triangles drawn at once | play views at most **264,000**; zoomed right out at most **272,000**; the top overview (test only) 290,000. Limit 600,000 |
| Draw calls | play views at most **35**; the top overview 39. Limit 80 |
| Page size | 3.8 MB |

**Tests** are in `tests/` (run with `levels/tests/run.sh lantern-deep <test>`):
- `route.py` plays a route with the game's own moves: walking, `'cart'` (ride to where it stops), and `['run' | 'hop', [x, z]]` (a running double jump, and the glide with the feather). Pick the route with `ROUTE=ROUTE | ROUTE_BACK | ROUTE_SOUTH`, and add `Q='?flags=item.gale_feather'`.
- `forks.py` checks both forks.
- `trapmap.py` is the shared trap map, taught the route's cart and jump steps.

**The page** starts Pip carrying the spyglass, the Conch Horn, the Thistle Shield and the Gale Feather (a line at the top of `index.html`), so the glide works when Christopher plays it.

### Stand-ins (in this level until shared code exists)
- **The dark:** a deep-blue fog and sky, the light dimmed and tinted blue, and the daylight sky bands hidden. The level does this once when it starts (`darken()`). The land's green skirt beyond the edges is recoloured into dark rock walls.
- **Glowing things** (glowcaps, crystals, the lantern, moss) are drawn at full brightness, so they glow in the dimmed light.
- **The glide:** with the Gale Feather, after the double jump, Pip falls at 2.6 m/s at most (in `update`).
- **The cart:** a moving floor along a track (`cart()` in level.js), with forks, calling and holding on.
- **Lantern-only bridges** (up to the Echo Hall; the unseen bridge) are see-through teal and always there.
- **Always as they will be once solved:**
  - the glowcaps are always solid (no lantern pulse yet)
  - the Echo Hall's cracked wall and the crystal gallery's gate are open
- **Characters:** Grandcap is a still dome, and Digby is a little stand-in by his tipped cart.

### Asks
1. **Shared darkness and the lantern's lit circle** (the brief's ask). When it exists, `darken()` goes.
2. **The Gale Feather's glide** in `shared/play.js`. Lantern Deep's main path needs it. The stand-in's numbers: 2.6 m/s fall after the double jump, which crosses a 24 m gap from 24 m to 20 m at a run.
3. **Things that exist only in lantern light:** bridges, the Vault door's lines, the ink seep.
4. **A lantern pulse** that wakes the glowcaps for 10 seconds.
5. **A cart on rails as shared code** (a moving floor along a path, with forks and fixed camera cuts), if other levels want one. Mine is in level.js.
6. **Glowing material:** a shared unlit, full-brightness material for glowing pieces.
7. **Texture tiles:** T11 cave rock, T12 wet cave floor and T13 glowing lake water (the brief's ask).
8. **A way to colour the land's skirt.** The level recolours it now.
9. **The cave camera:** rock in front of the camera fading, as the trees do. Some cave walls are 16 m tall.
10. **`levels/tests/trapmap.py`:** it can't draw a route with `'cart'`, `'run'` or `'hop'` steps. My copy in `tests/` does.
11. **`levels/upper-kit.js`:** `UPPER.traps` now honours `LAND.link` (the cart and the glowcap hops), so it should be shared when the upper layers are.
12. **Models wanted** (K6 cave kit):
    - giant glowcap (walkable cap, about 8 m across)
    - the Vault rock with its round door
    - the mine cart, and the track with trestles
    - Grandcap (the Puffcap at 4 times)
    - Digby the mole
    - stalagmites and crystals
    - echo stones
    - the root curtain
    - the lantern's pedestal
13. **For the hub, story:**
    - Lantern Deep expects the Gale Feather, so it comes after Amberfall in the journey. A player who reaches it without the feather can ride the cart and get the lantern but can't cross the chasm.
    - The cave needs its story section (Digby's lines, the echo stones' map reveal, Grandcap's fight) before the populate stage.

## Built for real (Dec 28, 2026). Still marked "still being built"

- **`levels/cave-kit.js`** is rebuilt after Christopher's cave sheet (`art/reference/epic/K6_cave_kit.png`): rock spikes and hanging spikes,
  crystals in a nest of rocks, glowcaps with bright gills, the timber mine door with a basket of embers, the plank cart, rails on trestles
  with stone feet, the Vault's round door (stone, brass, light), Digby's camp, the gate, the broken wall, bridges of light, the moonbeam.
- **Grandcap** sleeps by the first glowcap: a Puffcap as big as a house, breathing. His fight is still to come.
- **The Glowcap Lantern** (the real model on the real pedestal) can be taken: the button says Take, and it goes into the bag (`item.glowcap_lantern`).
- **Real chests** (six, ten coins each), about 120 coins along the main path, four Puffcaps in the grove, ferns, glimmering specks in the air.
- The ground is dark flags with living moss along the trodden paths.
- **The cart:** leaning has to be a little more on purpose (0.62 m from the middle, was 0.45), because Pip walking straight up to the cart
  stopped just far enough right to be taken down the side track.
- **Still stand-ins:** the lantern's bridges are always there, the gate and the broken wall are open, the echo stones do nothing yet, Digby is away.
- **Tests:** `route.py` (three routes), `forks.py`, and `node levels/lantern-deep/tests/take.js <built game>` for the lantern and the chests.

# Pip in the Honeysuckle Hollow

One big Pip the Cartographer level, a mile square, set in Christopher's Honeysuckle Hollow. Pip is a furry fox here, and he runs, jumps, dashes and glides through the wood to finish its map.

This is **round two**, finished Dec 31, 2026. Round one, "Pip in the Honeysuckle Wood", was a different game file with no jumping or ledges, and it isn't in this folder.

![Pip in the Hollow](pictures/new-level.jpg)

## Play it

Download **`Pip-in-the-Honeysuckle-Hollow.html`** and open it in Chrome on a phone or Edge on a laptop. Everything is inside that one file, so it works offline. It is 75 MB, so give it a moment to open. GitHub shows a file this size only as a download, not as a page.

| Move | Phone | Laptop |
|---|---|---|
| Walk and run | Left thumb | W A S D |
| Look | Right thumb | Mouse |
| Jump, and jump again in the air | Jump button | Space |
| Sword | Sword button | J |
| Dash | Dash button | K |
| Glide | Jump, then keep tapping Dash | Space, then keep tapping K |
| Roll | Small round button | L |

## What's in it

- **Mapping:** climb to a high spot and plant a survey pin. The mist opens and the ledges nearby are inked onto the map. There are 13 pins, and nine of them mark an X where a torn map corner is buried.
- **Story:** seven chapters, from pacing out a first line to signing the finished map.
- **Climbs and finds:** 180 climbs and crossings, 482 star coins, 30 chests and 65 boulders that break.
- **Foes:** 206, of 12 kinds, including three bosses.
- **Layout ideas** come from Amberfall, Windmill Rise and Mirrormere.
- **The look** comes from the Honeysuckle Hollow file: its trees, mushrooms, crystals, ground and light.

| Folder | What it holds |
|---|---|
| `pictures/` | Pictures from the game, and one beside the original Hollow |
| `source/src/` | The game's code |
| `source/assets/` | Its models, pictures, sounds and level data. `level.json` is where every climb, find and foe stands |
| `source/tools/` | The builder, the scripts that lay out the land and level, and the automatic players that test it |
| `source/fonts/`, `source/work/` | The two fonts, and data the tests need |

## Build it again

Needs Node 22 or newer.

```
cd levels/honeysuckle-hollow/source
npm install
npm run build
```

The new file lands in `source/out/`. Built from this folder on Dec 31, 2026, it came out identical to the one here.

`npm run check` tests that everything can be reached, then has an automatic player walk the whole story. The tools that take pictures need a Linux computer with `xvfb`.

The story lines are in `source/src/game/text.js`. After changing `tools/bake_level.mjs`, run `node tools/bake_level.mjs`, `node tools/dump_solids.mjs` (under `xvfb-run -a`) and `node tools/reach.mjs`, in that order.

## What was tested, and what wasn't

- An automatic player finished the whole story on foot with the real moves, with all 13 pins and nine torn corners, and no errors.
- A second check reached every pin, chest, coin, heart, boulder and ledge.
- Touch, wide screen and laptop keys were checked in the finished file.
- **It had not run on a real Pixel 7a or laptop when this was written.** Speed on the phone is unknown, and nobody had listened to the sound. Phone-size views draw about 0.6 to 1.5 million triangles, more than the 1 million per room in this repo's plan. The game lowers its own detail if it runs slowly.
- The story and several place names (Threadfall, Mill Down, The Needles, Toadstool Dell, Mirrormead, The Last Acre) were made up by Claude and are still a draft.

## Made with

three.js (MIT license) and the Alegreya fonts (SIL Open Font License).

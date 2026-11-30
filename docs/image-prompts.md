# Clover Hill: image prompts

Separate game from the other versions in this project. The art style is set by the faceted fox concept art of Pip. I build every model in code from these images, so clear turnarounds matter more than pretty single shots.

**How to use**
- Put the **style block** at the end of every prompt.
- For any sheet with several views, also add the **turnaround block**.
- Attach the Pip concept image as a reference whenever your image tool allows it. That keeps the character consistent.
- Generate each prompt 2–4 times and send me the best result. A sheet where every view clearly shows the same character beats a prettier single image.

---

## Style block
> Low-poly faceted 3D game model, flat-shaded triangular facets with visible hard edges, each facet filled with a chunky pixel-art texture (visible square pixels, light colour noise), PS1-era JRPG look, cute chibi proportions, bright saturated high-contrast colours, soft warm key light from upper left, plain warm tan background #E3BF95, centred, no text, no watermark.

## Turnaround block
> Turnaround sheet: front, three-quarter front, side, three-quarter back, back. Same scale, standing on one shared baseline, evenly spaced, orthographic camera, neutral standing pose with arms slightly away from the body.

---

## Part 1: Pip, high detail (main character, 2,500–5,000 triangles)

**Pip's description.** Paste this wherever a prompt says [PIP]:
> Pip, a small red fox adventurer with chibi proportions (the head is about 40% of the height, ears included). Very tall triangular ears with dark brown tips and outer edges and cream insides. A forelock of two flat orange shards on the forehead. Big glossy dark brown eyes with a white highlight and a thin white rim on the outer side, arched brown brows, pink blush with small diagonal hatch marks, a small dark triangular nose and a gentle smile. Cream lower face, with pointed cheek fluff sweeping out to each side (orange points above, cream below). A teal knitted scarf wrapped twice, with a fringed tail hanging down the front on his left. A brown leather cross-body strap from his right shoulder with a square gold buckle, and a brown satchel with a flap and a gold button at his left hip. A cream belly patch, dark brown mitten paws, short orange legs, and chunky brown boots with round cuffs and gold buttons. A big fluffy orange tail with a cream tip, sweeping up and out to his left.

### 1A. Full-body turnaround (the most important image)
> [PIP] [style block] [turnaround block]

### 1B. Head turnaround (the face is where the detail matters)
> Close-up head-and-shoulders turnaround of [PIP]: front, three-quarter, side profile, back, and top-down view of the head and ears. Show the facet edges clearly on the muzzle, cheeks and ears. [style block]

### 1C. Expression sheet
I'll turn these into swappable face textures.
> Front-facing face expression sheet for [PIP], head only, straight-on orthographic view, eight expressions in a grid: neutral smile, big happy (eyes closed in arcs), determined (attacking), hurt (one eye squeezed shut), surprised (small round mouth), sleepy, worried, and a mid-blink frame. Facial features drawn as crisp pixel art on the flat facets. [style block]

### 1D. Action pose sheet
These become the animation keyframes.
> Action pose sheet for [PIP] holding a short sword in his right paw, side and three-quarter views: idle breathing, run (two frames), jump, sword wind-up, sword strike, follow-through, dodge roll, hurt recoil, victory pose with the sword raised. Consistent scale on one baseline. [style block]

### 1E. Paws and gear detail
> Detail sheet for [PIP]'s gear, each item shown from front, side and back: a mitten paw open, closed in a fist and gripping a sword handle; the boot with its cuff and gold button; the satchel with its flap open and closed; the scarf knot and fringed tail; the gold strap buckle. [style block]

### 1F. Colour and texture swatches
These are the source for painting every facet.
> Flat square material swatches in pixel-art style, each 64×64 with a label colour bar only (no letters): orange fur, dark orange fur, cream fur, dark brown ear-tip fur, leather brown, light leather flap, teal knit, dark teal knit, gold metal, boot leather, mitten brown. Each swatch shows subtle fur or knit pixel patterning and light-to-shadow variation from left to right. [style block]

---

## Part 2: Sword and magic items

### 2A. Pip's sword, the Clover Blade
> The Clover Blade, a short stubby sword sized for a small fox: a broad leaf-shaped blade in pale steel with a faint green edge glow, a crossguard of two curled gold clover leaves, a brown leather-wrapped grip and a round emerald pommel. Low poly, chunky and readable from far away. Show it from the front, side, edge-on and top of the hilt, plus one image of [PIP] holding it in a ready stance. [style block]

### 2B. Magic items Pip can find
Each item gives Pip one ability.

**Ember Acorn: throw for a fire burst**
> Ember Acorn, a glowing acorn with an orange-red cracked shell and a gold cap, small flames flickering from the cracks. Front and side views, plus a version mid-throw with a fire trail. [style block]

**Gale Feather: dash or double jump**
> Gale Feather, a large swirling sky-blue feather with white tips and small wind curls spiralling around it, softly glowing. Front and side views, plus a version showing a wind gust burst. [style block]

**Glowcap Lantern: lights dark areas and reveals hidden paths**
> Glowcap Lantern, a small brass lantern with a glowing teal mushroom inside instead of a flame, a looped carry handle and tiny vine details. Front and side views, plus the lantern casting a soft teal glow circle. [style block]

**Thistle Shield: block and parry**
> Thistle Shield, a small round wooden shield with a purple thistle flower emblem, a gold rim and short green thorn studs around the edge. Front, side and back (strap) views. [style block]

**Star Compass: points toward hidden findables**
> Star Compass, a round gold compass with a glowing star-shaped needle, a cream face with clover markings and a small hinged lid. Shown open and closed. [style block]

### 2C. How findables are shown in the world
> Item presentation sheet: a small wooden treasure chest with gold corners (closed, opening, open with a light burst), a mossy stone pedestal with a floating item above it, a glowing pickup sparkle ring on the ground, and a cracked boulder hiding a secret. [style block]

### 2D. UI icons for the items
> Game UI icon sheet, each icon on its own square, readable at 48px, bold silhouettes, faceted pixel-texture style: Clover Blade, Ember Acorn, Gale Feather, Glowcap Lantern, Thistle Shield, Star Compass, heart, half heart, star coin, attack button (sword slash), dodge button (dash swoosh), map scroll, satchel inventory, pause. Plain dark background. [style block]

---

## Part 3: Enemies and NPCs

### 3A. Thornbug turnaround
> Thornbug, a round beetle enemy shaped like a domed turtle shell: glossy green shell made of large plates with a dark centre seam, about fifteen short orange cone spikes, olive underside, six jointed brown legs, a small dark green head tucked under the front lip, angry yellow eyes with slanted dark brows and two small tan mandibles. Grumpy but cute. [style block] [front, three-quarter, side, top-down]

### 3B. Creature roster
Each creature has its own combat role.

**Puffcap: spore lobber (ranged, controls the area)**
> Puffcap, a waddling mushroom creature with a big red cap with white spots, stubby cream legs, beady black eyes under the cap brim, and yellow spore puffs rising from the cap. [style block] [turnaround block]

**Bramblehog: charger (telegraphs, then rolls)**
> Bramblehog, a round hedgehog made of brambles: dark green thorny vine quills, a pale pink snout, tiny paws and determined squinting eyes. Add a second pose curled into a spiky rolling ball. [style block] [turnaround block]

**Glimmerwing: alerter (flees, flashes, calls allies)**
> Glimmerwing, a fluffy moth with a round cream body, big lavender wings with glowing yellow eye-spots, feathery antennae and big shy eyes. [style block] [front, side, wings-spread pose]

**Mosslug: tank (slow, guards with its shell)**
> Mosslug, a large slow snail with a mossy stone shell covered in tiny flowers, a teal body and eyestalks with sleepy half-lidded eyes. Bigger than Pip. [style block] [turnaround block]

**Old Rootback: mini-boss (much bigger than Pip)**
> Old Rootback, a giant ancient tortoise with a small oak tree, roots and boulders growing on its shell, a craggy grey-green face, glowing amber eyes and stumpy bark-textured pillar legs. About four times Pip's height. [style block] [three-quarter front and side]

### 3C. Friendly NPC
> Bramble, a plump badger shopkeeper with a black-and-white striped face, round spectacles, a mustard apron with pockets, a big backpack stacked with pots and scrolls, and a kind smile. [style block] [turnaround block]

---

## Part 4: World

### 4A. Environment kit
> Environment prop sheet, each prop separated: round oak tree, birch tree, pine tree, mossy boulder, small rock, flowering bush, wooden fence section, wooden arrow signpost, bouncy red-and-white mushroom pad, torch post with an iron brazier, stone windmill with a red tiled cone roof and wooden blades. [style block] [orthographic three-quarter view]

### 4B. Ground tiles (used directly in the game; I'll shrink them to 64×64)
> Seamless tileable pixel-art ground texture at 64×64 pixel scale, top-down, flat, no lighting or shadows, bright saturated colours, 16-colour palette, chunky pixels: [grassy meadow with clover | sandy dirt path with pebbles | grey cobblestone | mossy creek bank | wooden plank bridge | autumn leaf litter | dark mushroom-forest soil].

### 4C. Painted distant layers, one set per room biome
> Horizontal seamless panoramic strip, 4:1, tiles left to right: [layer] for the biome [biome], painterly with soft edges, bright storybook palette, no characters, no text.

- **Layers:** (a) sky gradient with a few clouds; (b) far mountain silhouettes on a flat chroma-green background; (c) near rolling hills with tiny trees on a flat chroma-green background.
- **Biomes:** Clover Hill meadow; Mirror Creek wetlands; Amber Woods in autumn; Glowcap Hollow at dusk with glowing mushrooms; Windmill Ridge with high windy cliffs.

### 4D. Combat effects
> Effect sprite sheet, three animation frames each, bright and readable on a small screen: sword slash arc (white with a green edge), hit spark burst, dust poof, sparkle pickup flash, fire burst, wind gust swirl, teal lantern glow pulse. Plain dark background. [style block]

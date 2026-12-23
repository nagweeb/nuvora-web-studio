# Assets and rights

What the built site contains, where it came from, and what was left out.

## Made for this site

| Asset | Files | Source |
| --- | --- | --- |
| Nuvora wordmark | `src/assets/brand/wordmark-*`, `src/data/wordmark*.json` | Outlines of Inter Tight, set to match the supplied banner. Metal drawn in code (`scripts/make-wordmark.py`, `make-surface.py`, `src/scripts/metal.ts`) |
| Titanium N | `src/assets/brand/n*`, favicon, touch icon | Youssef's supplied logo picture (`art/source/n-titanium.png`), cut out |
| Coupe, interior, wheels, speaker | `src/assets/car/` | Own Blender models (`art/blender/car.py`, `car-side.py`, `sub.py`), light graded in `scripts/make-car-assets.py`. Not a real make or model |
| Milkshake and pour | `src/assets/princess/`, `public/princess/pour.mp4` | Own Blender model (`art/blender/shake.py`) |
| Haircuts | `src/assets/palma/` | Own Blender models (`art/blender/hair.py`). Not photographs of people |
| Previews and share pictures | `src/assets/posters/`, `public/og/` | Taken from this site by `scripts/make-posters.mjs` |

## Carried over from the seven concepts

| Asset | Files | Source and rights |
| --- | --- | --- |
| Tire and wheel | `public/robs/`, `src/assets/robs/` | Made for the Rob's Tires concept (its `ASSET-LICENSES.md`, "Original work") |
| Burger, knife, counter | `src/assets/klines/` | **AI-generated** (Higgsfield Nano Banana 3, December 21, 2026). The burger and knife were generated from a guest's photo by Jeffrey Pawlak. The Kline's project records that Youssef confirmed permission for that photo on December 21, 2026. Keep the written permission. Disclosed on the Terms page |
| Crossroads map | `src/scenes/Village.astro` | Drawn in code for the Village Store concept |
| Village mark | `src/data/village-mark.json` | Drawn from Libre Caslon for that concept, not the store's registered logo |
| Sunburst, ticket, stamp | `src/scenes/KBar.astro` | Drawn in code |
| Menu and service names, prices | `src/data/`, `src/scenes/` | Facts copied from the concepts. They can go out of date |
| Screenshots of the live concepts | `src/assets/captures/` | Taken from the live sites, only views without uncleared photographs |

## Left out, because permission is not recorded

| Concept | Left out | Used instead |
| --- | --- | --- |
| Exotic | The shop's vehicle photos, the photo gallery with its filters and zoom | Own 3D coupe |
| Princess | The restaurant's and guests' photos, the photo of the old storefront | Own 3D milkshake |
| Kline's | Restaurant sign, building and mug photos, other guests' food photos | Burger animation only |
| Palma | The studio's Instagram, Google and Booksy photos | Own 3D haircuts |
| K Bar | Food and building photos | Type, ticket and stamp |
| Village | Food and building photos | Drawn map and menu |

The live concept sites still show those photos. That is a separate matter for each of those sites.

## Fonts and code

Inter Tight, Geist Mono, Fraunces, Oswald, Anton, Young Serif, Libre Caslon Display, Text and Condensed: SIL Open Font License 1.1, served from this site through Fontsource. Astro, three.js and Sharp's MIT/Apache licenses allow this use.

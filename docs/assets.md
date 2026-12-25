# Assets and rights

What the built site contains, where it came from, and what was left out.

## Made for this site

| Asset | Files | Source |
| --- | --- | --- |
| Wordmark, icons, share picture | `src/assets/brand/logo.svg`, `public/*.svg, *.ico, icon-*.png, apple-touch-icon.png`, `public/og/home.jpg` | The studio's own brand kit (`art/source/brand-kit/`) |
| Metal F | `src/assets/brand/f*.png` | The studio's own logo picture (`art/source/f-titanium.png`) and light maps made from it |
| Film of the F | `public/film/`, `src/assets/film/` | Own Blender scene (`art/blender/film.py`, run on the studio's logo picture), packed by `scripts/encode-film.py`. An original sequence; no carmaker's emblem, vehicle or footage is used |
| Mug, honey farm page, Corner Grill page, Kiln Street page | `src/components/demos/`, `src/scripts/mug.ts` | Made in code. The businesses are made up, and the Services page says so |
| Coupe, interior, wheels, speaker | `src/assets/car/` | Own Blender models (`art/blender/car.py`, `car-side.py`, `sub.py`), light graded in `scripts/make-car-assets.py`. Not a real make or model |
| Milkshake and pour | `src/assets/princess/`, `public/princess/pour.mp4` | Own Blender model (`art/blender/shake.py`) |
| Milkshake in four flavors | `src/assets/princess/chocolate.png`, `src/assets/princess/flavors/` | The same model with another color in the glass (`scripts/make-flavors.py`). The flavors are on the restaurant's menu |
| Honey jars | `src/assets/posters/village-store-diner.png` | Own Blender model (`art/blender/honey.py`, label from `label.mjs`). Not the store's product |
| Previews and share pictures | `src/assets/posters/`, `public/og/` | Taken from this site by `scripts/make-posters.mjs`, except the honey jars, the three Palma photographs and the home page's share picture (from the brand kit) |

## Licensed stock photographs

The haircuts are used in the Palma Cutz gallery and its previews, credited there, and described as stock, not as the studio's work. The burger is used in the redesign example and in the K Bar captures. Downloaded December 22, 2026. The [Pexels License](https://www.pexels.com/license/) and the [Unsplash License](https://unsplash.com/license) allow free commercial use and changes, without required credit. No picture shows a full face. Do not sell the pictures on their own or suggest the people in them recommend anyone.

| File in `src/assets/palma/` | Photographer | Source |
| --- | --- | --- |
| `high.jpg` | Ali Aliev | [Pexels 12074386](https://www.pexels.com/photo/back-view-of-man-with-black-hair-12074386/) |
| `classic.jpg` | Antoni Shkraba | [Pexels 4625626](https://www.pexels.com/photo/man-getting-a-haircut-4625626/) |
| `line.jpg` | Brian Silva | [Pexels 39559270](https://www.pexels.com/photo/barber-perfecting-a-fade-haircut-close-up-39559270/) |
| `curls.jpg` | Matheus Wladeka | [Pexels 6487911](https://www.pexels.com/photo/mans-close-crop-hairstyle-6487911/) |
| `balayage.jpg` | Lera Kogan | [Unsplash KBoUUqE97r8](https://unsplash.com/photos/person-with-grey-and-black-hair-KBoUUqE97r8) |
| `updo.jpg` | Enis Yavuz | [Unsplash Tzcj26-jHQI](https://unsplash.com/photos/a-woman-with-red-hair-is-getting-her-hair-done-Tzcj26-jHQI) |
| `highlights.jpg` | "Jessie Dee" Dabrowski | [Unsplash W6cwaL7PMSw](https://unsplash.com/photos/person-wearing-black-top-W6cwaL7PMSw) |
| `../details/burger.jpg` (also in the K Bar captures) | Nano Erdozain | [Pexels 19259150](https://www.pexels.com/photo/19259150/) |
| `waves.jpg` | Crystal Clark | [Unsplash z50YODyJU4c](https://unsplash.com/photos/a-close-up-of-a-person-with-wavy-hair-z50YODyJU4c) |

## Carried over from the seven concepts

| Asset | Files | Source and rights |
| --- | --- | --- |
| Tire and wheel | `public/robs/`, `src/assets/robs/` | Made for the Rob's Tires concept (its `ASSET-LICENSES.md`, "Original work") |
| Burger, knife, counter | `src/assets/klines/` | **AI-generated** (Higgsfield Nano Banana 3, December 21, 2026). The burger and knife were generated from a guest's photo by Jeffrey Pawlak. The Kline's project records that the studio's owner confirmed permission for that photo on December 21, 2026. Keep the written permission. Disclosed on the Terms page |
| Crossroads map | `src/scenes/Village.astro` | Drawn in code for the Village Store concept |
| Village mark | `src/data/village-mark.json` | Drawn from Libre Caslon for that concept, not the store's registered logo |
| Sunburst, ticket, stamp | `src/scenes/KBar.astro` | Drawn in code |
| Menu and service names, prices | `src/data/`, `src/scenes/` | Facts copied from the concepts. They can go out of date |
| Screenshots of the live concepts | `src/assets/captures/`, `src/assets/previews/` (the panels on the front page) | Taken from the live sites by `scripts/captures.mjs`. Where a site shows an uncleared photograph, the script puts one of the cleared pictures above in its place, and the caption says so. `src/assets/details/` holds three more views without photographs, and `mug.png`, a still of the mug model |

## Left out, because permission is not recorded

| Concept | Left out | Used instead |
| --- | --- | --- |
| Exotic | The shop's vehicle photos, the photo gallery with its filters and zoom | Own 3D coupe |
| Princess | The restaurant's and guests' photos, the photo of the old storefront | Own 3D milkshake |
| Kline's | Restaurant sign, building and mug photos, other guests' food photos | Burger animation only |
| Palma | The studio's Instagram, Google and Booksy photos | Licensed stock photographs |
| K Bar | Food and building photos | Type, ticket and stamp |
| Village | Food and building photos | Drawn map and menu |

The live concept sites still show those photos. That is a separate matter for each of those sites.

## Fonts and code

Inter Tight, Geist Mono, Fraunces, Oswald, Anton, Young Serif, Libre Caslon Display, Text and Condensed: SIL Open Font License 1.1, served from this site through Fontsource. Astro, three.js and Sharp's MIT/Apache licenses allow this use.

# Motion inventory

One row per animation. Source paths start at `skills/openmaic/`. Every scene has the same end state with motion on, with motion off (the visitor's own reduced-motion setting; the site has no switch) and without JavaScript, except where noted. "Off" below means the end state shows at once.

The film's liquid is shaped in code (moving surfaces merged as one skin, with peaks, strands and ripples as formulas) and rendered with path tracing. It is not a fluid simulation, and the amount of metal is only roughly constant.

Project scenes appear on `/work/<project>/`.

| Project | Animation | Source | Trigger | Duration | Easing | Layers | Final state | Replay | Phone | Motion off |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Exotic | Light passes over the car, headlight, red floor | `exotic-sound-tint-concept/src/scripts/light.ts`, `Hero.astro` | Fresh visit | 4.2 s | Smoothstep ramps, overhead pass 0.42 to 1.55 s | Photo, shop light, five light maps (WebGL) | The render itself | Button | Own taller crop | Off |
| Exotic | Window tint | `Tint.astro` | Choice | 0.6 s | cubic-bezier(.3,0,.2,1) | Clear glass over dark glass | Chosen percentage | Choose again | Same | Instant change |
| Exotic | Lights | `Tint.astro` | Switches | On 0.75 s, red 1.1 s, off 0.4 s | As source | Lamp and underglow | As switched | Switch | Same | Instant change |
| Exotic | Ride height | `Tint.astro` | Seen, then choice | 0.9 s, 1.1 s after arrival | cubic-bezier(.45,0,.15,1) | Body, wheels, ground | Chosen height | Choose again | Same | Instant change |
| Exotic | Bass pulse | `Sub.astro`, `sub.ts` | Button | 1.9 s, hits at 0, 420, 840, 1050 ms | As source | Speaker cone and rings | Still | Button | Same | No pulse |
| Princess | Milkshake pour | `princess-restaurant-concept/src/components/HeroShake.astro`, `shake.ts` | Seen; must start within 4 s or the still stays | 3.85 s clip | Rendered in the clip | First frame, video, still | Finished shake (still) | Button | Same clip, other crop | Off |
| Princess | Text and dates arrive | `motion.css`, `motion.ts` | Scrolled into view | 620 to 700 ms, 60 ms apart, three at most | cubic-bezier(.22,1,.36,1) | Text | In place | None | Same | Off |
| Rob's | 3D wheel turns | `robs-tires-baltimore/src/scripts/wheel.ts` | Scroll, drag, arrow keys, buttons | Follows the hand; 3.4 rad across the stage, stops at 1.22 rad | Damped | three.js model | Rests at −36°, −8° | Buttons | Sideways drag turns, up and down scrolls | Turns only when asked |
| Rob's | Wheel without 3D graphics | `turntable.ts` | Same | Same | Same | 73 pictures, one every 2° | Same angle | Buttons | Same | Same |
| Rob's | Tire size drawing | `robs-tires-baltimore` size guide | Width, profile, rim | Instant | None | SVG | Chosen size | Choose again | Same | Same |
| Kline's | Burger drops, layer by layer | `klines-restaurant-concept/src/components/Hero.astro`, `src/assets/hero/` | Once per tab, when pictures are ready within 800 ms | Bottom 0/560, lower patty 130/520, middle 250/600, upper patty 430/520, top 540/580 (start/fall in ms) | cubic-bezier(.4,0,.55,.8), press 240 ms | Five layers, five shades, ground shadow | Stacked burger | Button | Same timing | Off |
| Kline's | Steak knife lands | Same | After the stack, at 1320 ms | 420 ms, slit 120 ms, settle 420 ms | cubic-bezier(.5,0,.7,.75) | Knife, slit, whole stack at 97% | Knife in the bun | With the burger | Same | Off |
| Palma | Pictures rise | `palma-cutz-studio/src` | Page load | 0.8 s, 70 ms apart | cubic-bezier(.2,.7,.2,1) | Gallery pictures | In place | None | Same | Off |
| Palma | Scroll cue | Same | Page load | 2.2 s, six times (endless in the source) | As source | Line | Still | None | Same | Still |
| Palma | Filter | New: browser view transition | Choice | 420 ms | cubic-bezier(.3,.7,.2,1) | Every picture | New rows | Choose again | Same | Instant change |
| Palma | Zoom | Same idea as the source | Mouse over a picture | 0.7 s to 145%, centered on the pointer | cubic-bezier(.2,.7,.2,1) | Picture | Whole picture | Hover again | Not used on touch | No zoom |
| Palma | Full-screen view | New: browser view transition, scroll snapping | Choosing a picture | 420 ms out of the wall and back | cubic-bezier(.3,.7,.2,1) | The picture | Full picture | Choose again | Swipe; the strip follows the finger | Instant change |
| K Bar | Big type rises | `k-bar-cumberland/src` | Page load | 700 ms, 80 + 110 ms per line | cubic-bezier(.2,.8,.2,1) | Three lines, form | In place | None | Same | Off |
| K Bar | Order ticket arrives | Same (was the burger photo) | Page load | 900 ms after 120 ms | cubic-bezier(.2,.8,.2,1) | Ticket | In place | None | Same | Off |
| K Bar | Rubber stamp | Same | Button | 700 ms from −40° and 130% | cubic-bezier(.2,.8,.2,1) | Stamp | Rests at −12° | Stamp again | Same | Appears stamped |
| K Bar | Moving strip | Same | Always, 60 s a round | 60 s | Linear | Text | Runs | Pause button; also stops on hover and off screen | Same | Still |
| Village | Hand-drawn map settles | `village-store-diner/src` | Page load | 1.6 s from 103% | cubic-bezier(.22,1,.36,1) | SVG map | In place | None | Same | Off |
| Village | Text rises | Same | Page load | 0.9 s, 12 px | Same | Text | In place | None | Same | Off |
| Village | Menu search | `src/pages/menu.astro` | Typing | Instant | None | List | Matching dishes | Clear button | Search stays under the header | Same |
| Studio | Opening film: one pool of liquid metal, its peaks grow into the N, it hardens from corner to corner, opens on a hinge, closes | New: `art/blender/film.py`, `src/components/Hero.astro`, `src/scripts/opening.ts` | Page load, by itself. Scrolling never drives it | 8 s once, then an 8 s loop in which only the pool and the light move. Pauses off screen and in a hidden tab | In the render | Two muted videos over stills, 30 pictures a second; upright screens get a film with its own camera | The N above the seven links | Pause button; reload the page. Coming back within the visit shows the finished picture | Its own film, 7:5 | Finished picture; no film is loaded |
| Studio | Seven websites leave the letter | New: `src/scripts/fan.ts` | The film, from 5.2 s | 1.9 s, 120 ms apart, 1.15 s each | Slow start, long slowdown, a touch too far and back | The real links themselves. A cut-out of the raised diagonal lies over them, so they come from under it, first as dark slabs. They pass on either side of the button | Where the links are laid out anyway | With the film | Into the swipe row | Already in place |
| Studio | Gallery gives way to the pointer | New: `src/scripts/glint.ts` | Mouse over the opening, once the websites stand | Follows the hand, at most about 1.5% of the height | Damped | Near websites move more than far ones | Back in place | Move again | Not used on touch | Off |
| Studio | Row of websites on phones | New: `src/scripts/strip.ts` | Swipe, two buttons, Tab | Follows the hand | Browser scrolling | Panels bend toward the middle one | The chosen one in the middle | Any time | Only there | Moves at once |
| Studio | Light follows the pointer | New: `src/scripts/glint.ts`, `Hero.astro` | Mouse over the opening | Follows the hand | Damped | Small WebGL layer that adds blue light to the metal; two glints on the button's outline | Fades out | Move again | Not used on touch | Off |
| Studio | Selected work | New: `home/Selected.astro` | Scroll position | As scrolled | Linear | Phone frame, wheel | In place | None | Same | Still |
| Studio | Playground | New: `home/Playground.astro`, from the project scenes | Tab, then the piece's own button | As each project | As each project | One piece at a time; leaving a piece stops it | As each project | Button | Same | Tint, wheel, haircuts work; shake and burger show finished |
| Studio | A page assembles | New: `demos/Assemble.astro` | Seen | About 2 s | As CSS | Outlines, then type, color and picture | Finished page | By coming back to it | Own upright page | Finished page |
| Studio | A milkshake in four flavors | New: `home/Flavors.astro` | Picked, and once by itself when first seen | 1.25 s | Rises, swings, rests | The new flavor fills the glass from its foot | Full glass | Any flavor, any time | Same | Changes at once |
| Studio | Before and after | New: `demos/Compare.astro` | Slider | Follows the hand | None | Two real pages, the same size, one cut at the edge | Where it is left | Drag, tap, or arrow keys | Same | Same |
| Studio | Page that changes width | New: `home/Studio.astro` | Slider | Follows the hand | None | One real sample page | Where it is left | Drag, or arrow keys | Same | Same |
| Studio | Buttons turn blue | New: `global.css` | Hover | As CSS | As CSS | Slanted blue sheet | Blue button | None | Not used on touch | Instant change |
| Studio | Slanted opening | New: `src/scripts/wipe.ts` | Hero entrance, choosing a project | 700 ms after 150 ms; 460 ms in the list | Cubic ease out | Seven 34° crops of one picture | Whole picture | Choose again | Same | Instant change |
| Studio | Preview to project page | New: browser view transition | Opening a project | 420 ms | As CSS | The project picture | Project page | None | Same | Plain page change |
| Studio | Mug | New: `demos/Mug.astro`, `src/scripts/mug.ts` | Typing, glaze, drag, button | About 0.5 s | Damped | WebGL model | As chosen | Same controls | Same | Instant change |
| Studio | Process line lights up | New: `home/Process.astro` | Scroll position | As scrolled | None | Blue line over a metal line | Lit | None | Upright line | Lit |

The car light, the tint, the wheel, the burger, the stamp and the menu search use the timing of the original code. Pictures that could not be cleared were replaced, as listed in [assets.md](assets.md).

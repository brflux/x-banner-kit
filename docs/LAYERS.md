# Layers

`layout.json` has a `background` and a `layers` list. Layers draw in list order: the first is at the back and the last is on top.

## Naming convention: `NN_role_slot`
Every layer `id` has three parts:
- **NN** is a two-digit number that matches the stacking order. Lower numbers sit further back. Keep the list sorted by this number, and the build warns you if it isn't.
- **role** says what kind of thing the layer is: `photo`, `scrim`, `card`, `text`, `dot`, `label`, `shape`, and so on.
- **slot** is the fixed position the layer fills: `left`, `right`, `center`, `profile`, `wordmark`, `url`, `1`...`5`.

Suggested number bands:
| Band | Use |
|---|---|
| 10-19 | Extra background pieces (the main background is the `background` block) |
| 20-29 | Big edge-bleeding photos |
| 30-39 | Scrims (dark legibility panels) |
| 40-49 | Tilted prints and secondary cards |
| 50-59 | Profile-picture card |
| 60-69 | Main text: handle, wordmark, URL, links |
| 70-79 | Rows of small items: dots, icons, labels |
| 80-99 | Anything that must sit on top: badges, stickers |

Default layers: `20_photo_left`, `21_photo_right`, `30_scrim_center`, `31_scrim_top`, `40_card_print`, `50_card_profile`, `60_text_handle`, `61_text_wordmark`, `62_text_url`, `63_text_links`, `70_dot_1`-`70_dot_5` and `71_label_1`-`71_label_5`.

## Swap rules
1. **To swap art, change only `src`** (or replace the file in `art/` and keep its name). Position, size, crop and effects stay the same, so the alignment holds.
2. **Steer the crop with `focus`, not the box.** If the subject of a new photo is off-center, set `focus` (for example `[0.3, 0.2]` keeps the upper left). Leave `x`, `y`, `w` and `h` alone.
3. **Move art to fit the text, not the other way round.** Text layers are placed for the safe zones. If a photo fights the text, change the photo's box or `fade` instead.
4. **Keep photo subjects outside the safe box.** The center scrim darkens that band anyway, so faces and gear look best at the edges.
5. **To add a layer, pick an unused number in the right band** and insert it in the list at that spot. To hide one without deleting it, set `"visible": false`.
6. **To remove a layer, delete it from the list.** A missing image file also just skips that layer.

## Units and placement (all layers)
| Property | Meaning |
|---|---|
| `id` | `NN_role_slot` name |
| `type` | `image`, `text`, `shape` or `scrim` |
| `x`, `y` | Position in 1500x600 units (X's 5:2 banner) |
| `w`, `h` | Box size. Boxes can extend past the canvas edge to bleed off it. |
| `anchor` | Which point of the box `x,y` refers to: `tl`, `tc`, `tr`, `ml`, `mc`, `mr`, `bl`, `bc`, `br` (top/middle/bottom + left/center/right) |
| `rotate` | Degrees, counter-clockwise. Negative tilts clockwise. Rotates around the box center. |
| `opacity` | 0 to 1 |
| `visible` | `false` hides the layer |
| `shadow` | `true` or `{ "offset": [8, 8], "blur": 10, "opacity": 0.6, "color": "#000000" }` |

## Image layers
| Property | Meaning |
|---|---|
| `src` | File path relative to `art/` |
| `fit` | `cover` fills the box and crops; `contain` fits the whole image inside the box |
| `focus` | `[fx, fy]`, 0-1: which part of the image to keep when cropping (`[0.5, 0.5]` = center) |
| `border` | `{ "color": "#F4B23F", "width": 4 }` |
| `radius` | Corner radius |
| `fade` | Edge feather in px: `{ "left": 0, "right": 240, "top": 0, "bottom": 0 }`. The image fades to transparent over that distance from each edge. |
| `adjust` | Optional `{ "brightness": 0.9, "contrast": 1.08, "saturation": 1.1 }` |

## Text layers
| Property | Meaning |
|---|---|
| `text` | The words. Use `\n` for a line break. |
| `font` | `bold` or `regular` (Nimbus Sans) |
| `size` | Point size in design units |
| `color` | Hex, like `#F4F1E8` |
| `align` | `left`, `center` or `right`, for multi-line text |
| `superscript` | A small raised mark after the text, such as `®` or `™` (single-line text only) |
| `superscript_scale` | Size of the mark relative to `size` (default 0.33) |
| `w` | Optional maximum width. Text that's too wide shrinks to fit, and the build tells you. |
| `line_spacing` | Extra space between lines |

Text is positioned by its actual ink box, so `"y": 178, "anchor": "tc"` puts the top of the capital letters at y 178.

## Shape layers
| Property | Meaning |
|---|---|
| `shape` | `rect`, `rounded`, `ellipse` or `line` |
| `fill` | Hex color (`#RRGGBBAA` for transparency) |
| `outline` | `{ "color": "#FFFFFF", "width": 2 }` |
| `radius` | Corner radius for `rounded` |

## Scrim layers
A scrim is a dark panel that fades out at its edges, so text stays readable on top of photos.
| Property | Meaning |
|---|---|
| `color` | Usually the background color |
| `opacity` | Strength at the center (0.7-0.85 works well) |
| `feather` | A number, or per side `{ "left": 180, "right": 110, "top": 0, "bottom": 0 }`. The distance over which the panel fades from full strength to nothing, measured inward from each edge. |

Extend a scrim's box past the canvas on any side where you don't want a visible fade.

## Background
```json
"background": {
  "color": "#151418",
  "texture": { "src": "texture.jpg", "tint": "#2E3446", "opacity": 0.45, "focus": [0.5, 0.5] },
  "grain": 10,
  "scanlines": false
}
```
The texture is turned into a two-tone image that runs from the background color to `tint`, then laid over the background at `opacity`. Keep it low-key so it doesn't compete with the text. `grain` adds film noise (0 = none, around 10 is subtle), and `scanlines` adds faint horizontal lines.

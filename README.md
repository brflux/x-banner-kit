# X Header Banner Kit

A small toolkit for making an X (Twitter) header that stays readable on desktop, the iPhone app and Android. You describe the banner in one file, `layout.json`, and `build.py` renders a sharp 3000x1000 upload file plus previews that show what phone and desktop UI will cover.

It's built to be steered by an AI assistant. Hand your bot this folder and your images, tell it what you want ("make the left photo bigger", "move the links line down 10px"), and it edits `layout.json` and rebuilds. See `docs/BOT-GUIDE.md`.

The kit ships with **no images**. You bring your own art.

## Quick start
1. Install Python 3.10 or newer, then run `pip install -r requirements.txt`.
2. Put your images in `art/` (see `art/README.txt` for the default file names).
3. Edit `layout.json` to change the text, colors and placement, or ask your bot to do it.
4. Run `python3 build.py`.
5. Look at the previews in `output/`, go through `docs/CHECKLIST.md`, then upload `output/banner_3000x1000.png` to X.

With an empty `art/` folder the build still works. You get the background, text and shapes, and the console lists which image files to add. Nothing is ever drawn in place of a missing image.

## How it works
- Everything is placed in **1500x500 design units**, X's recommended header size. The build renders at 2x, so the upload file is 3000x1000.
- `layout.json` has a `background` (a color plus an optional texture image) and an ordered `layers` list, drawn back to front. Layer types are `image`, `text`, `shape` and `scrim` (a feathered dark panel that makes text readable over photos).
- `zones.json` holds the areas covered by phone and desktop UI: status bars, the Dynamic Island, nav buttons, the profile photo and side crops. It also holds the **safe box** for essentials, **x 300-1050, y 178-440**.
- After each build, the script warns you about any text that falls outside the safe box or under a UI zone.

## File map
| Path | What it is |
|---|---|
| `layout.json` | The one file you (or your bot) edit: canvas, background and layers |
| `zones.json` | Safe box and keep-out zones for iPhone, Android and desktop |
| `build.py` | Renders the banner and previews and prints warnings |
| `requirements.txt` | Python packages (Pillow, numpy) |
| `art/` | Your images go here. It ships empty. |
| `fonts/` | Nimbus Sans Bold and Regular, a free Helvetica-style typeface, plus its license |
| `output/` | Renders and previews (created by `build.py`) |
| `docs/SAFE-ZONES.md` | Every zone, why it exists, and how to re-measure from your phone |
| `docs/LAYERS.md` | The layer naming convention, every layer property, and swap rules |
| `docs/CHECKLIST.md` | Steps to go through before you upload |
| `docs/DESIGN-NOTES.md` | Design principles from studying high-engagement X headers |
| `docs/BOT-GUIDE.md` | How to customize the banner by talking to an AI assistant |

## Layer quick reference
```json
{ "id": "20_photo_left", "type": "image", "src": "photo-left.jpg",
  "x": -40, "y": -20, "w": 640, "h": 540, "anchor": "tl", "rotate": 0, "opacity": 1,
  "fit": "cover", "focus": [0.5, 0.5], "fade": { "right": 240 } }

{ "id": "61_text_wordmark", "type": "text", "text": "YOUR NAME", "superscript": "®",
  "x": 765, "y": 178, "anchor": "tc", "w": 530, "font": "bold", "size": 82, "color": "#F4F1E8" }
```
All properties are listed in `docs/LAYERS.md`.

## Fonts and art
The fonts are URW Nimbus Sans from the free URW base35 set; the license is in `fonts/LICENSE-URW-base35.txt`. Use only images you own or have permission to use.

# Safe zones

X shows the same header image differently on each device. Phones crop the sides and put the status bar, camera cutout and nav buttons on top of it. Every device puts your profile photo over the bottom left. These zones mark the areas you shouldn't rely on. All numbers are in 1500x500 design units and live in `zones.json`, which `build.py` reads.

## The safe box
**x 300-1050, y 178-440.** Put every essential inside it: your name, URL, links, labels and profile card. It clears every zone below. Photos, textures and decoration can run right to the edges, and it's fine if phone UI covers them.

The box sits left of center because the nav buttons on the right (from x 1041) and the island at the top push it there. The profile photo covers the bottom left.

## Zone table
| Zone | Area (1500x500 units) | Source | Why it exists |
|---|---|---|---|
| iPhone visible width | x 142-1353 | Measured | The X iPhone app crops both sides of the banner. |
| iPhone status bar | y 0-139, full width | Measured | The clock, signal and battery sit on top of the banner. |
| Dynamic Island keep-out | x 541-955, y 0-171 | Measured | The camera pill, plus a margin. Text under it gets cut. |
| Back button | x 191-309, y 222-340 | Measured | The round back button in the X app, top left. |
| More button | x 1041-1159, y 222-340 | Measured | The round "more" button, top right. |
| Search button | x 1185-1304, y 222-340 | Measured | The round search button, top right. |
| iPhone profile photo | x 168-411, from y 450 down | Measured | The avatar overlaps the bottom of the banner. |
| Android top band | y 0-150, full width | **Estimate** | Android status bars span the whole top and are at least as tall as the camera cutout. |
| Android punch-hole | x 690-810, y 0-150 | **Estimate** | Most Samsung, Pixel, OnePlus and Xiaomi phones have a round camera hole centered at the top. |
| Android curved edges | 30 px inside each visible side | **Estimate** | Phones with curved-edge screens can squeeze the far left and right. |
| Desktop profile photo | about x 40-381, from y 329 down | **Estimate** | On x.com the avatar is 136 px, 16 px from the left, and hangs half over the banner. |
| Desktop edge trim | up to about 54-60 px, top and bottom | **Estimate** | At some browser widths X trims the top and bottom. X's own help pages mention up to 60 px. |

### Where the numbers come from
- **iPhone numbers were measured** from real screenshots of a profile in the X iPhone app on a phone with a Dynamic Island. Phones with a notch or a different size will be close but not identical.
- **Android numbers are estimates** based on Android's display-cutout guidelines. Android has no single fixed safe area. Google only requires the status bar to be at least as tall as the cutout, so the real band varies by phone. They weren't measured in the X Android app, and the app's side crop is unknown, so `android.visible_x` is set to the full width.
- **Desktop numbers are estimates** from x.com in a desktop browser. X changes its layout from time to time.

## Re-measure from your own phone
Your phone is the one that matters, so check it.

1. Upload a banner with the default layout and open your profile in the X app.
2. Take a screenshot.
3. Find where the banner's left and right edges land, and work out the scale: `scale = 1500 / (width of the full banner in screenshot pixels)`. If the sides are cropped, use something in the banner you know the position of, such as the safe box corners or a text line, and work from there.
4. For each UI element (status bar bottom, camera cutout, buttons, avatar), convert its screenshot position to banner units: `banner_x = (screenshot_x - banner_left_edge_x) * scale`, and the same for y.
5. Update the numbers in `zones.json` and set `"estimate": false` for anything you measured. Then run `python3 build.py` again and check that the previews match your screenshot.

An AI assistant can do this for you. Give it the screenshot and ask it to re-measure the safe zones (see `BOT-GUIDE.md`).

If your measurements shift the safe box, update `safe_box` in `zones.json` too. It should stay clear of every zone you measured.

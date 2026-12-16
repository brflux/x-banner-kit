# Safe zones

X unified profile banners to a **5:2 aspect ratio** across iOS, Android and web, and published a template with the safe zones. X designer Alex Abraham posted it here: [x.com/alexabraham/status/2133274289201610958](https://x.com/alexabraham/status/2133274289201610958) ("psa we've unified the aspect ratio of profile banners across iOS, android, and web to 5:2. here's the new template with safe zones"). The zones below are measured from that template. All numbers are in 1500x600 design units and live in `zones.json`, which `build.py` reads.

## Size
- Design at **1500x600** (5:2). Upload **3000x1200** (2x) so it stays sharp after X's compression.
- The **full width is visible**. The old iPhone side crop is gone.

## The safe box
**x 240-870, y 175-415.** Put every essential inside it: your name, URL, links and profile card. It sits below the status bar, between the back button and the right button pill, and above the profile picture.

## The lower safe area
**x 400-1460, y 412-584.** Below the button row and to the right of the profile picture, the banner is clear all the way to the right edge. Use it for art, decoration and secondary details such as a row of projects. `build.py` prints a `[note]` for text there instead of a warning.

Photos, textures and decoration can run right to the edges anywhere, and it's fine if the app's UI covers them.

## Zone table
| Zone | Area (1500x600 units) | What it is |
|---|---|---|
| Status bar | y 0-160, full width | The clock (left) and signal, Wi-Fi and battery (right) sit on top of the banner. Keep essentials below about y 175. |
| Back button | x 59-224, y 231-396 | The round back button, left side. |
| Right button pill | x 887-1440, y 231-396 | One wide pill holding the buttons on the right. |
| Profile picture | x 42-382, from y 427 down | A rounded square in the bottom left that hangs below the banner. |
| Safe box | x 240-870, y 175-415 | Essentials. |
| Lower safe area | x 400-1460, y 412-584 | Art and secondary details. |

## Legacy: the old 3:1 banner
Before the change, banners were 1500x500 (3:1). The X iPhone app cropped the sides to about x 142-1353, the Dynamic Island covered the top center down to about y 171, nav buttons sat at y 222-340 near both edges, and Android punch-hole cameras were estimated over the top center. The safe box was x 300-1050, y 178-440. Those zones no longer apply to 5:2 banners. They are kept in `zones.json` under `legacy_3x1` for reference only, and `build.py` doesn't use them. If you have a 3:1 banner, rebuild it at 1500x600.

## Re-measure from your own phone
Your phone is the one that matters, so check it.

1. Upload a banner and open your profile in the X app.
2. Take a screenshot.
3. Find where the banner's left and right edges land, and work out the scale: `scale = 1500 / (width of the banner in screenshot pixels)`. The banner's height should be 0.4 times its width.
4. For each UI element (status bar bottom, buttons, profile picture), convert its screenshot position to banner units: `banner_x = (screenshot_x - banner_left_edge_x) * scale`, and the same for y.
5. Update the numbers in `zones.json` and set `"estimate": false` for anything you measured. Then run `python3 build.py` again and check that the previews match your screenshot.

An AI assistant can do this for you. Give it the screenshot and ask it to re-measure the safe zones (see `BOT-GUIDE.md`).

If your measurements shift the safe areas, update `safe_box` and `safe_lower` in `zones.json` too. They should stay clear of every zone you measured.

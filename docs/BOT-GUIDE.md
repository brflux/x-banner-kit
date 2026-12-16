# Customizing with an AI assistant

This kit is designed so you can describe what you want in plain words and let an AI assistant (any bot that can read files, edit JSON and run Python) do the editing. Give your bot this folder, your images and the request.

## Tell your bot this first
Paste something like this at the start:

> This is an X header banner kit. Read README.md, docs/LAYERS.md and docs/SAFE-ZONES.md. Only edit `layout.json` (and `zones.json` if I give you a screenshot to re-measure from). The banner is X's 5:2 size, and coordinates are 1500x600 design units. After every change, run `python3 build.py`, fix any `[warn]` lines, look at the images in `output/`, and show me `output/preview_phone.png` and `output/preview_desktop.png`. Keep every essential text layer inside the safe box (x 240-870, y 175-415). Secondary text can go in the lower safe area (x 400-1460, y 412-584), which prints a `[note]` instead of a warning. Never draw placeholder boxes for missing images.

## Example requests and what the bot should change
| You say | What changes in `layout.json` |
|---|---|
| "Here are my photos: put this one on the left and this one on the right." | Copy the files into `art/` and set `src` on `20_photo_left` and `21_photo_right`. |
| "Make the left photo bigger and let it bleed behind the profile card." | On `20_photo_left`, increase `w` and `h` (e.g. 640x540 to 760x620) while keeping `x`/`y` negative so it still bleeds off the edge. Push `fade.right` further right, past the card. The card (`50_...`) is later in the list, so it already sits on top. |
| "The guitar is cut off in the left photo." | Change `focus` on `20_photo_left` toward the guitar (e.g. `[0.2, 0.4]`) instead of moving the box. |
| "Move the links line down 10px." | `63_text_links`: `y` +10. Check that it still clears the bottom of the safe box (y 415). In the default layout the dots row (`70_*`) is in the lower safe area, around y 460-480. |
| "Swap my wordmark to NOVA STUDIO." | `61_text_wordmark`: `text` to `"NOVA STUDIO"`. Keep `w` so long names shrink to fit, and remove `superscript` if they don't want ®. |
| "Use ™ instead of ®." | `61_text_wordmark`: `superscript` to `"™"`. |
| "Make the accent color teal." | Change `#F4B23F` on `62_text_url` and the `border.color` of `50_card_profile` to the new color. |
| "Tilt the print card more and make it bigger." | `40_card_print`: `rotate` from -3 to -6, and `w`/`h` up (e.g. 360x250). Keep it bleeding off the bottom-right. |
| "I only have three projects." | Delete `70_dot_4`, `70_dot_5`, `71_label_4` and `71_label_5` (or set `"visible": false`), then re-space the rest evenly across the dots row (e.g. 600, 780, 960). |
| "Drop the links line." | Remove `63_text_links` and close the gap by moving the dots and labels up. |
| "The text is hard to read over my photo." | Raise `30_scrim_center` `opacity` (e.g. 0.8 to 0.9), widen its box, or lower the photo's `adjust.brightness`. |
| "No profile card, center everything." | Remove `50_card_profile` and `60_text_handle`, and set the text `x` values to the middle of the safe box (555). The dots row in the lower safe area can stay centered around x 1000. |
| "Here's a screenshot from my phone. Re-measure the safe zones." | Work out the scale from the screenshot (see `SAFE-ZONES.md`). Convert the status bar, back button, right button pill and profile picture into banner units. Update `zones.json`, set `"estimate": false` on measured parts, adjust `safe_box` and `safe_lower` if needed, rebuild, and move any text that now gets a warning. |
| "Add a small 'NEW ALBUM OUT NOW' badge." | Add a `shape` (rounded, accent fill) and a `text` layer in the 80s band (e.g. `80_shape_badge`, `81_text_badge`), inside the safe box and clear of the wordmark. Remind them that less copy usually works better (see `DESIGN-NOTES.md`). |

## The loop
1. **Render.** Run `python3 build.py`.
2. **Read the console.** Fix every `[warn]` and confirm the `[skip]` lines are expected.
3. **Check the previews.** Look at `preview_phone.png`, `preview_desktop.png`, `preview_600w.png` and `preview_safezones.png`.
4. **Upload and screenshot.** Upload `output/banner_3000x1200.png` to X and screenshot your profile on your phone.
5. **Adjust.** Tell the bot what's off ("the name is under the status bar", "the right photo is unrecognizable"). It edits `layout.json`, or `zones.json` if your phone differs from the defaults, and you go back to step 1.

Usually two or three rounds are enough.

## Rules for the bot
- Change the fewest properties needed, and say which layer and property changed.
- Keep layer ids in `NN_role_slot` form, and keep the list in number order.
- Move or resize art to suit the text, not the reverse.
- Don't put essential text outside the safe box, even if it looks fine on desktop. Secondary text may go in the lower safe area.
- Never add placeholder images or boxes. If an image is missing, leave the layer as it is; the build skips it and says which file to add.
- Only use images the person owns or has permission to use.

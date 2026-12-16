# Pre-upload checklist

Run `python3 build.py`, then go through these steps.

1. **No warnings.** The console should end with "All text inside the safe box and clear of every zone." Fix every `[warn]` line. A `[note]` line means text is in the lower safe area, which is fine for secondary text. Each `[skip]` line names an image you haven't added yet, so check that you meant to leave it out.
2. **Upload the sharp file.** Use `output/banner_3000x1200.png`. It's exactly 5:2, X's banner ratio on iOS, Android and web, and starting at 2x survives X's compression better than 1500x600.
3. **Phone UI.** Open `output/preview_phone.png`:
   - Nothing important sits in the status bar band (y 0-160). Essentials stay below about y 175.
   - Nothing important sits under the round back button on the left or the wide button pill on the right (both at y 231-396).
   - The profile picture in the bottom left (from x 42-382, y 427 down) doesn't hide anything important.
   - The full width is visible, so check that art at the left and right edges looks finished.
4. **Desktop.** Open `output/preview_desktop.png`. Nothing important should be inside the red profile-picture outline.
5. **Small size.** Open `output/preview_600w.png`. The name, URL and labels should still be readable at 600 px wide, which is roughly how big the header shows on desktop. If a line is hard to read there, make it bigger or cut it.
6. **Everything at once.** Open `output/preview_safezones.png` and check that every essential is inside the green safe box, and that anything in the blue lower safe area is clear of the profile picture.
7. **Rights.** Every image in `art/` is yours or one you have permission to use.
8. **After upload,** screenshot your profile on your phone (and on desktop) and compare it with the previews. X changes its layout from time to time. If anything is off, re-measure (see `SAFE-ZONES.md`) and rebuild.

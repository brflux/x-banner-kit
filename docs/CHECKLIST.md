# Pre-upload checklist

Run `python3 build.py`, then go through these steps.

1. **No warnings.** The console should end with "All text inside the safe box and clear of every zone." Fix every `[warn]` line. Each `[skip]` line names an image you haven't added yet, so check that you meant to leave it out.
2. **Upload the sharp file.** Use `output/banner_3000x1000.png`. It's exactly 3:1, and starting at 2x survives X's compression better than 1500x500.
3. **Desktop.** Open `output/preview_desktop.png`. Nothing important should be inside the red profile-photo circle, and nothing important should be in the light bands at the top and bottom, which some window widths trim.
4. **iPhone.** Open `output/preview_iphone.png`:
   - Nothing important is cut off at the sides.
   - Nothing sits under the status bar, the Dynamic Island pill or the round back, more and search buttons.
   - The profile photo below doesn't hide anything.
5. **Android top band.** Open `output/preview_android.png`:
   - Nothing important is in the red band (the top 150 units, full width).
   - The yellow punch-hole box in the center is clear.
   - No text is inside the orange curved-edge strips.
6. **Small size.** Open `output/preview_600w.png`. The name, URL and labels should still be readable at 600 px wide, which is roughly how big the header shows on desktop. If a line is hard to read there, make it bigger or cut it.
7. **Everything at once.** Open `output/preview_safezones.png` and check that every essential is inside the green safe box.
8. **Rights.** Every image in `art/` is yours or one you have permission to use.
9. **After upload,** screenshot your profile on your phone (and on desktop) and compare it with the previews. X changes its layout from time to time, and the Android numbers are estimates. If anything is off, re-measure (see `SAFE-ZONES.md`) and rebuild.

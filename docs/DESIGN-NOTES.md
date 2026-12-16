# Design notes

These principles come from studying the headers of high-visibility, high-engagement X accounts across brands, musicians, artists, sports, tech and media, and then testing the results on real phones. Size specs only tell you the canvas. Looking at what strong accounts actually do tells you what works inside it.

## 1. One focal point
The best headers have one thing your eye lands on first: a name, a photo or a single bold shape. Everything else supports it. When several elements compete at the same size, the banner reads as noise at the size X shows it, which is only about 600 px wide on desktop and about 200 px tall on a phone.

In practice, make the wordmark clearly the largest text and keep everything else at least two steps smaller.

## 2. A dark panel behind text
Text over a busy photo is the most common way headers become unreadable. Strong headers either keep text on a calm area or put a dark field behind it. This kit does that with a **scrim**, a dark panel that is solid behind the text and fades to nothing toward the photos. You don't see an edge, but the text area is calm. Light text on a dark background also holds up better under phone status bars and X's round buttons, which are dark and translucent.

## 3. Minimal copy, no tagline clutter
High-engagement headers say very little: a name, sometimes one link, sometimes nothing. Your bio already holds the details. Each extra line shrinks everything else and adds another thing to crop. A tagline in particular tends to end up as small, low-contrast text that nobody can read on a phone. If a line doesn't pass the 600 px check (`output/preview_600w.png`), cut it.

## 4. Big edge-bleeding photos, not small cards
Small framed photos scattered around the banner become unrecognizable on a phone. They're tiny to begin with, and the status bar, buttons and profile picture cover parts of the banner. Strong headers do the opposite. They use one or two **large photos that run off the edges of the canvas**, so the subject is big enough to recognize at phone size.

How this kit does it:
- The left and right photo layers have boxes that **extend past the canvas edge** (negative `x` or `y`, or wider than the canvas), so the photo bleeds off.
- Each photo has a **`fade`** on the side facing the text, so it melts into the background instead of ending at a hard edge.
- The **center scrim** sits on top of the photos and feathers into them, which darkens the text area while leaving the outer parts of the photos bright.
- Photos sit **behind** the profile card and text, so the layers overlap and the banner feels like one image, not a collage of boxes.
- Put the photo's subject in the outer area, outside the safe box, for example on the right side behind the button pill or in the lower safe area. It's fine if a phone button sits on top of a photo, but not on top of text.

A small accent card (like the tilted print) still works when it's a secondary detail that bleeds off a corner, not the thing that carries the banner.

## 5. Match the profile picture
The profile photo always sits over the banner's bottom left, so the two are seen together. The strongest profiles treat them as a set: shared colors, a shared subject or a frame color picked up from the avatar. If you include a profile card in the banner, use the same image as your X profile photo and frame it in your accent color, so the brand repeats rather than competes.

## 6. Benchmark against real accounts, not only size specs
"1500x600" (X's 5:2 size) is necessary but not enough. The useful questions are about what real, popular accounts do and what your banner looks like on your phone. Before you commit to a design:
- Look at a dozen headers from accounts with large, engaged followings, in and outside your field. Notice what they leave out.
- Check your design in the previews, then on your actual phone after upload.
- When something is cut off or hard to read, fix the layout rather than adding more.

## Color
- Use a dark, slightly warm or cool near-black background (the default is `#151418`). It lets photos glow and keeps light text readable.
- Use an off-white for the main text (`#F4F1E8`). It's softer than pure white and still high contrast.
- Use one accent color for one or two things, such as the URL and the profile-card frame. Using it everywhere stops it standing out.

## Type
Use a heavy, clean sans-serif for the name (Nimbus Sans Bold, a free Helvetica-style face, is included). Use regular weight for the secondary line. Superscript marks like ® should be small and raised so they don't break the wordmark's shape.

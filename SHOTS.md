# Screenshots

The page shows the app in two places:

- **`#shots`** ("Screenshots") — the four `shot-*.jpg` files at the repo root. Published.
- **`#walkthrough`** ("How it works") — the step-by-step set. It ships empty and carries
  `hidden`, waiting for the images. Nothing is drawn while it is empty.

## Adding a screenshot

1. Put the file in `/shots/` at the repo root: JPEG, 720 x 1600 (portrait phone),
   under about 300 KB. Name it in the order a new user meets the app:
   `01-paste-a-link.jpg`, `02-pick-a-format.jpg`, `03-download.jpg`, ...
2. In `index.html`, find `id="walkthrough-grid"`. Copy the `<figure>` block from the
   comment inside it, one per image, in order, and set `src`, `alt` and the
   `<figcaption>`.
3. Once at least one figure is in, delete `hidden` from `<section id="walkthrough">`
   and from `<div id="walkthrough-grid">`.
4. Commit.

Any `<img>` inside a `.shots` grid opens at full size when it is clicked
(`shots.js` and the `.lightbox` rules in `site.css`), so new images get that
behaviour with no extra markup.

Use only real screenshots of the published build. No stock photos, no mock-ups,
and nothing from a build that is not the one the page links to.

# ADR-002: Project images

- **Status:** Accepted and implemented, 2026-12-03 (proposed 2026-12-02). See "Outcome" at the end.
- **Context:** The owner wants to show images with projects (screenshots, diagrams). Today `projects.json` has no image field and no theme renders an image. Six themes, a random landing and a public repository raise four concerns: layout (every theme places images differently), weight (a heavy image slows every visitor), accessibility (every image needs alt text) and privacy (a screenshot can leak a token, email address, phone number or employer name).

## Decision (proposed)

1. **Storage.** Images live in `images/<project-id>/` at the repo root (a reserved folder name, so no theme can collide with it). They are committed as final files; the build does not process them in the first version.
2. **Formats and budget.** `webp`, `jpg`, `png` or `svg`. At most 1600 px wide and 200 KB each, no EXIF data. The build refuses a file over budget.
3. **Data.** An optional `images` list on a project:
   ```json
   "images": [
     {"src": "images/daka/portal.webp", "alt": "DAKA portal showing the ranked do-next queue",
      "caption": "The do-next queue.", "width": 1600, "height": 900}
   ]
   ```
   `alt` is required and non-empty. `width` and `height` are required so the page does not jump while loading. The build checks that `src` exists and that the real dimensions match.
4. **Rendering.** A shared macro `figure(image)` in `themes/_shared/` renders `<figure><img loading="lazy" decoding="async" width height alt>` with an optional caption. Each theme chooses where to use it (Editorial: a figure in the case study; Bento: a tile image; Dashboard: a thumbnail column; Repo: an image in the README; Evidence wall: a polaroid card; Swiss: shown on row hover). **Every theme must still look right with zero images**; images are optional, never required.
5. **Privacy review.** Each new image is reviewed by the owner for tokens, email addresses, phone numbers, names of people and employers, and internal URLs before it is committed. The build cannot detect these in pixels, so this step is human and is part of the flow.
6. **No hot-linking.** Images are never loaded from another site.
7. **Tests.** New tests: every referenced file exists; `alt`, `width`, `height` present; size and dimension budget; no orphan files in `images/`; no `<img>` without `alt` in any built page; the browser check confirms no layout shift and no overflow with images present.

## Alternatives considered

- **Resize and convert at build time (Pillow).** Better results from one large original, but adds a dependency, build time, and non-deterministic output across machines. Possible later (version 2).
- **Git LFS or an external image host.** Unnecessary at this scale and adds a third-party request.
- **Base64 images inside the HTML.** Bloats every theme page and defeats caching.
- **Let each theme embed its own `<img>`.** Fast to do but loses consistency and checks, and would break the "same data, any theme" promise.

## Consequences

- A new content type touching all six themes, so it is built in two steps: (1) the data field, the build checks, the shared macro and the tests, with no theme using images yet; (2) each theme's placement, one theme at a time, each re-checked at 390, 820 and 1440 px.
- The repository grows with each image; the budget keeps it small. Removing an image later does not shrink git history.
- `FIELD-USAGE.md` and `DATA-REFERENCE.md` must be updated with the new fields.

## Open questions (answered, see Outcome)

- Who prepares the images (owner supplies final files, or the build should resize)?
- Light and dark variants of a screenshot, or one image for both?
- Which projects get images first?
- Are diagrams drawn as SVG by hand acceptable (they are the safest for privacy and size)?

## Acceptance

Done when a project with two images renders correctly in all six themes, a project with none looks the same as today, the new tests pass, and the owner has reviewed every image in the repository.

## Outcome (2026-12-03)

Built in two steps, as proposed: first the data field, the build checks, the shared macro and the tests, then each theme's placement.

**Answers to the open questions** (the owner asked for the feature to be built and left these to the proposal's defaults):

- The owner supplies final files. The build does not resize or convert anything (no new dependency).
- One image serves both colour modes. There are no light and dark variants.
- Resume Workshop is the first project with images. It first received two still screenshots, then one animated tour (see the addendum).
- Hand-drawn SVG is allowed. The build refuses an SVG that contains script or loads from another site.

**What was built**

- `site-src/imagecheck.py` (standard library only): reads the width, height and EXIF flag from the file header of a PNG, JPEG or WebP, and refuses a missing file, a path outside `images/<project-id>/`, an unsupported type, a file over 200 KB, an image wider than 1600 px, a size in the data that differs from the file, an EXIF block, or empty alt text. `orphans()` lists files nobody references (a test fails on any).
- `build.py` validates `images`, gives every project an `images` list (empty by default) and copies `images/` next to the pages when it builds into a folder other than the repository root. `site.json` is unchanged.
- `themes/_shared/figure.html`: the `figure(image, root, caption, cls)` macro renders `<img>` with `width`, `height`, `alt`, `loading="lazy"`, `decoding="async"` and an optional caption.
- Placement, one decision per theme: Bento shows the first image cropped inside the project tile; Dashboard shows the first as a thumbnail under the description (hidden at phone width with that column); Editorial shows all images with captions under the summary; Evidence wall pins the first as a photograph at the top of the card; Repo lists all images with captions under the projects table; Swiss shows all images in the project's right-hand column. A project with no images looks the same as before in every theme.
- Tests in `tests/test_images.py` cover each rule with tiny synthetic files, and check that every `<img>` in every built page has alt text, a size and a local source that exists.

**Still human:** the build cannot see inside the pixels. Whoever adds an image looks at it first for tokens, email addresses, phone numbers, names of people or employers, and internal addresses.

**Addendum, same day: animation.** The owner asked for a slideshow of the Resume Workshop screens. A GIF of it was 526 KB, over the budget, so the tour is an animated WebP of 184 KB at 1000 x 720 px, which fits the existing rules without a new format or pipeline (the file header parser already reads animated WebP). Two accessibility rules came with it:

- An optional `still` field names a still image of the same size. The shared figure macro wraps such an image in `<picture>` with a `prefers-reduced-motion: reduce` source, so people who ask their system for less motion see the still, not the animation.
- The animation plays three times and then rests on the draft editor, instead of looping for ever.

Known limit: a plain animated image has no pause button, so it does not fully meet WCAG 2.2.2 (pause, stop, hide) for motion lasting more than five seconds. The reduced-motion fallback and the three-play limit reduce the harm; a real `<video>` with controls would be the next step if this matters. The only generator is `scripts/make_slideshow.py` in the Resume Workshop repository (`--webp` and `--still`).

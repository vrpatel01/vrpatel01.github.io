# ADR-002: Project images (proposed)

- **Status:** Proposed, 2026-12-02. **Not implemented.** Nobody should add images to the repository until this is built and accepted.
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

## Open questions for the owner

- Who prepares the images (owner supplies final files, or the build should resize)?
- Light and dark variants of a screenshot, or one image for both?
- Which projects get images first?
- Are diagrams drawn as SVG by hand acceptable (they are the safest for privacy and size)?

## Acceptance

Done when a project with two images renders correctly in all six themes, a project with none looks the same as today, the new tests pass, and the owner has reviewed every image in the repository.

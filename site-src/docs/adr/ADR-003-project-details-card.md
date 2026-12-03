# ADR-003: Project details card

- **Status:** Accepted and implemented, 2026-12-03.
- **Context:** In Bento a click on a project tile went straight to its repository, and no theme showed the longer `body` text, the tags or the images in full. The owner asked for a card that opens on click, shows more detail and offers the link to the repository.
- **Decision:**
  1. **One shared card, not six.** `themes/_shared/details.html` renders one native `<dialog class="pd" id="pd-<project id>">` per non-featured project, on every page. `details.css` styles it from each theme's own colour variables through a fallback chain, so a theme only sets a corner radius (and the Evidence wall and Swiss set a few more) in `theme.css`.
  2. **Any element can open it.** An element with `data-project="<project id>"` opens that project's card. A small script in `details.html` handles the click, ignores modified clicks (new tab, new window) and does nothing when no card exists for the id.
  3. **Content.** Kind, year and status; the title; one button per link (the first is the main one, placed directly under the title so it is visible without scrolling); every image with its caption; the `body` paragraphs; the tags.
  4. **Where each theme puts the trigger.** Bento: the whole tile, through the title (a link when the project has one, otherwise a button, stretched over the tile). Dashboard and Repo: the project name. Editorial, Evidence wall and Swiss: a "Details" button.
  5. **Without JavaScript** nothing opens. A trigger that is a link still goes to the repository, as before. A button does nothing.
  6. **Accessibility.** A native `<dialog>` opened with `showModal()` traps focus, closes on Escape and returns focus to the trigger. The close button has a 44 px hit area and a label. The card scrolls inside itself with a slim themed scrollbar, and the page behind it does not scroll.
- **Consequences:** the `body` field is now published on every page, so it is public copy and the private-strings test checks it. The browser check opens the card in every theme and tests the open, fit, repository link, Escape, focus return and outside-click behaviours. Bento's grid changed so the Resume Workshop tile spans two rows and shows the full-size tour.
- **Not done:** the featured project has no card (it already has its case study on every page).

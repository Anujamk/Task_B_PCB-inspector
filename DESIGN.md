# DESIGN.md: PCB Missing-Component Inspector

Visual rules for everything in `static/`. Adapted from the Vercel-inspired analysis in
VoltAgent/awesome-design-md (MIT). Not an official Vercel design system.

If code and this file disagree, this file wins. For API fields, `ARCHITECTURE.md` wins.
Section 7 decides how results look.

## 1. Principles

1. **The verdict is the loudest thing on screen.** Readable at a glance over screen share.
2. **Colour means status.** The interface is black, white and grey. Green, red and amber
   appear only for results and problems. Blue only for focus, selection and links.
3. **Photos are the content.** Chrome stays quiet around them.
4. **Never colour alone.** Every status also has a word and an icon or line style.

## 2. Tokens (paste into `static/css/style.css`)

```css
:root {
  /* surfaces */
  --bg: #fafafa;            /* page */
  --surface: #ffffff;       /* cards, panels, inputs */
  --surface-inset: #f5f5f5; /* canvas surround, hover */
  --border: #ebebeb;        /* decorative dividers, card edges */
  --border-input: #8a8a8a;  /* inputs, upload zone, secondary buttons */

  /* text */
  --text: #171717;
  --text-secondary: #4d4d4d;
  --text-muted: #666666;    /* lightest allowed text */
  --on-dark: #ffffff;

  /* action */
  --primary: #171717;
  --primary-hover: #383838;
  --blue: #0070f3;          /* focus ring, selected box */
  --link: #0761d1;

  /* status */
  --ok: #107a37;       --ok-bg: #e6f6ea;
  --missing: #c50000;  --missing-bg: #fdecec;
  --warn: #8f4a08;     --warn-bg: #ffefcf;   --warn-line: #f5a623;

  /* type */
  --font: "Geist", system-ui, "Segoe UI", sans-serif;
  --mono: "Geist Mono", ui-monospace, Consolas, monospace;

  /* spacing, 4px base */
  --s1: 4px;  --s2: 8px;  --s3: 12px; --s4: 16px;
  --s5: 24px; --s6: 32px; --s7: 48px; --s8: 64px;

  /* shape */
  --r-control: 6px;
  --r-card: 8px;
  --r-large: 12px;

  /* elevation */
  --ring: 0 0 0 1px #00000014;
  --shadow-card: var(--ring), 0 1px 1px #00000005, 0 2px 2px #0000000a;
  --shadow-float: var(--ring), 0 2px 2px #0000000a, 0 8px 16px -4px #0000000a;
}
```

## 3. Typography

Geist and Geist Mono (SIL Open Font License), vendored as `.woff2` in `static/fonts/`
with their licence file, loaded by `@font-face` with relative paths and
`font-display: swap`.

| Role | Size / line | Weight | Tracking | Use |
|---|---|---|---|---|
| Verdict | 48 / 56 | 600 | -0.04em | "OK", "2 missing" |
| Page title | 24 / 32 | 600 | -0.03em | One per screen |
| Section title | 20 / 28 | 600 | -0.02em | Panel and card headings |
| Body | 16 / 24 | 400 | 0 | Default, missing part names |
| UI | 14 / 20 | 400 or 500 | 0 | Buttons, inputs, lists, labels. Smallest size |
| Numbers | 14 / 20 mono | 400 | 0 | Scores, drops, k, sizes. `tabular-nums` |

Weights: 400, 500, 600 only. Sentence case. No all-caps.

## 4. Layout

- Target: laptop browser, 1366x768 up to 1920x1080. No mobile layout.
- Header 56px: app name left, tabs centre, saved-board dropdown and "New board" right.
- Content max width 1400px, centred, 24px side padding.
- Annotation: canvas takes the remaining width; parts panel fixed at 320px, scrolls itself.
- Results: up to 3 equal columns, one per photo. Verdict sits above its photo and is
  visible without scrolling at 1366x768.
- Gaps: 8px inside a group, 16px inside a card, 24px between cards.
- Photos keep their aspect ratio. Never crop or stretch.

## Screen flow

Two screens behind numbered tabs: **1 Set up** and **2 Inspect**.

- **Tabs.** 40px, UI 500. Active: `--text` with a 2px `--primary` underline. Inactive:
  `--text-secondary`. Locked: `--text-muted`, with the reason beside it ("Save parts first").
- **Inspect is locked** until the board has saved, calibrated parts and no unsaved changes.
- **Set up:** upload zone, then canvas and parts panel, "Save board", progress, part
  warnings, "Go to inspect".
- **Inspect:** upload up to 3 photos, result columns, "Check more photos".
- The app opens on Set up. Picking a ready saved board opens Inspect.
- Results stay in page memory when switching tabs. Changing or switching boards clears them.
- Warn before refresh or board switch when boxes are unsaved.
- A failed save keeps the boxes and offers a retry.

## 5. Components

**Buttons.** 40px high, `--r-control`, UI 500, 16px side padding.
Primary: `--primary` fill, white text. One per screen.
Secondary: `--surface`, 1px `--border-input`.
Destructive: secondary with `--missing` text.
Disabled: 40% opacity, `not-allowed`, and a short reason nearby.

**Inputs.** 40px high, 1px `--border-input`, `--r-control`. Error: `--missing` border and
a message below saying how to fix it.

**Focus.** `outline: 2px solid var(--blue); outline-offset: 2px;` on every control.

**Upload zone.** 1px dashed `--border-input`, `--r-large`, 48px padding, centred title,
accepted formats and limits (JPG, PNG, WebP; 30 MB; 50 MP; up to 3 test photos).
Drag-over: `--surface-inset`, `--blue` border. Also works by click and keyboard.

**Parts list row.** 40px: name, delete button. Selected row: `--surface-inset` plus 2px
`--primary` left bar; its box turns selected. Calibration warnings show under the row in
`--warn` with the API's text. Long names truncate with an ellipsis and a `title` tooltip.

**Cards.** `--surface`, `--r-card`, `--shadow-card`, 16px padding.

**Result card, top to bottom:** verdict block, warning banner (if any), photo with boxes,
file name, "Details" toggle.

**Verdict block.** Full card width, status background, status text, icon plus word.
- OK: check icon, "OK".
- OK on an untrustworthy photo: warning icon, "OK, check photo", `--warn` on `--warn-bg`.
- Missing: cross icon, "N missing", then the part names in Body 500, wrapping.

**Warning banner.** `--warn-bg`, 3px `--warn-line` left bar, `--warn` text. One line per
caveat. High severity goes first.

**Error banner.** `--missing-bg`, `--missing` text: what failed and what to do next.

**Progress.** For calibration (about 6 to 16 s): bar from done/total, text "Preparing
board", controls disabled. For inspection: small spinner inside the button.

**Details panel.** Collapsed by default. Table: part, verdict, ZNCC drop, core drop, k,
trigger. Numbers right-aligned in mono.

**Empty state.** One sentence on what to do and one primary button.

## 6. Boxes on photos

PCBs are often green, so every box has a white outer stroke (1.5px each side) to stay
visible. Stroke widths are screen pixels and do not scale with the image.

| State | Stroke | Fill | Label |
|---|---|---|---|
| Drawing (box being dragged) | 2px dashed `--primary` (6 on, 4 off) over the white outer stroke | none | none |
| Annotating | 2px `--primary` | none | name, dark chip, white text |
| Selected | 2px `--blue`, handles | blue 8% | name, blue chip |
| Present | 2px solid `--ok` | none | on hover only |
| Missing | 4px solid `--missing` | red 15% | always, drawn cross plus part name, red chip |
| Unreliable part | dashed `--warn-line` | none | on hover, with reason |

Labels sit above the box, move inside if they would leave the image. Missing labels draw on
top of everything.

## 7. Status mapping

| API `display` | `results_trustworthy` | Headline | Verdict colour | Banner |
|---|---|---|---|---|
| `ok_green` | true | OK (check icon) | green | none |
| `ok_amber` | true | OK (check icon) | green | amber, lists caveats |
| `ok_amber` | false | OK, check photo (warning icon) | amber | amber, says retake or check the photo |
| `missing` | true | N missing (cross icon) | red | amber, only if there are caveats |
| `missing` | false | N missing (cross icon) | red | amber, says retake or check the photo |

The banner always sits between the verdict block and the photo. `ok_amber` does not by
itself make the verdict amber.

## 8. Motion

Hover and focus: 120ms ease-out. Panels and banners: 180ms ease-out, opacity and
transform only. Verdicts appear immediately. Honour `prefers-reduced-motion`.

## 9. Never

- External URLs of any kind in HTML, CSS or JS: no CDNs, web fonts or remote images.
- Gradients, glassmorphism, heavy shadows, decorative illustrations.
- Emoji as icons. Use inline SVG, 16 or 20px, `currentColor`.
- Pill-shaped buttons.
- New colours or sizes outside this file. Add them here first.
- React, Tailwind, or any build step.

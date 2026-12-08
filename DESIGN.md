---
name: Software Factory
description: A quiet, dense review console where every status says who acts next.
colors:
  canvas: "#f7f7f8"
  surface: "#ffffff"
  surface-sunken: "#f2f2f4"
  hover: "#f4f4f6"
  hairline: "#e6e6ea"
  hairline-strong: "#d7d7dd"
  field-edge: "#8b8b96"
  ink: "#17171c"
  ink-muted: "#5d5d6a"
  accent: "#2b54d4"
  accent-soft: "#edf1fd"
  danger: "#c42d1d"
  danger-soft: "#fdeeec"
  agent: "#6b3fd1"
  agent-soft: "#f3effd"
  ship: "#9a5300"
  ship-soft: "#fcf3e3"
  done: "#157a3e"
  done-soft: "#e9f6ee"
  queued: "#6b6b78"
typography:
  title:
    fontFamily: "Geist, ui-sans-serif, system-ui, 'Segoe UI', sans-serif"
    fontSize: "22px"
    fontWeight: 600
    lineHeight: "28px"
    letterSpacing: "-0.01em"
  headline:
    fontFamily: "Geist, ui-sans-serif, system-ui, 'Segoe UI', sans-serif"
    fontSize: "16px"
    fontWeight: 600
    lineHeight: "24px"
  subhead:
    fontFamily: "Geist, ui-sans-serif, system-ui, 'Segoe UI', sans-serif"
    fontSize: "14px"
    fontWeight: 600
    lineHeight: "20px"
  body:
    fontFamily: "Geist, ui-sans-serif, system-ui, 'Segoe UI', sans-serif"
    fontSize: "13px"
    fontWeight: 400
    lineHeight: "20px"
  prose:
    fontFamily: "Geist, ui-sans-serif, system-ui, 'Segoe UI', sans-serif"
    fontSize: "15px"
    fontWeight: 400
    lineHeight: "24px"
  label:
    fontFamily: "Geist, ui-sans-serif, system-ui, 'Segoe UI', sans-serif"
    fontSize: "12px"
    fontWeight: 500
    lineHeight: "16px"
  overline:
    fontFamily: "Geist, ui-sans-serif, system-ui, 'Segoe UI', sans-serif"
    fontSize: "11px"
    fontWeight: 500
    lineHeight: "16px"
    letterSpacing: "0.06em"
  stat:
    fontFamily: "Geist, ui-sans-serif, system-ui, 'Segoe UI', sans-serif"
    fontSize: "26px"
    fontWeight: 500
    lineHeight: "32px"
    letterSpacing: "-0.02em"
  mono:
    fontFamily: "'Geist Mono', ui-monospace, 'SF Mono', Menlo, Consolas, monospace"
    fontSize: "12px"
    fontWeight: 400
    lineHeight: "18px"
rounded:
  sm: "4px"
  md: "6px"
  lg: "10px"
  full: "999px"
spacing:
  "1": "4px"
  "2": "8px"
  "3": "12px"
  "4": "16px"
  "6": "24px"
  "8": "32px"
  "12": "48px"
components:
  button-primary:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.surface}"
    typography: "{typography.body}"
    rounded: "{rounded.md}"
    padding: "0 12px"
    height: "34px"
  button-primary-hover:
    backgroundColor: "{colors.ink-muted}"
  button-accent:
    backgroundColor: "{colors.accent}"
    textColor: "{colors.surface}"
    rounded: "{rounded.md}"
    padding: "0 12px"
    height: "34px"
  button-secondary:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.md}"
    padding: "0 12px"
    height: "34px"
  button-secondary-hover:
    backgroundColor: "{colors.hover}"
  button-ghost:
    backgroundColor: "transparent"
    textColor: "{colors.ink}"
    rounded: "{rounded.md}"
    padding: "0 12px"
    height: "34px"
  button-danger:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.danger}"
    rounded: "{rounded.md}"
    padding: "0 12px"
    height: "34px"
  button-danger-hover:
    backgroundColor: "{colors.danger}"
    textColor: "{colors.surface}"
  button-sm:
    height: "28px"
    padding: "0 10px"
    typography: "{typography.label}"
  input:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.md}"
    padding: "0 10px"
    height: "34px"
  panel:
    backgroundColor: "{colors.surface}"
    rounded: "{rounded.lg}"
  stat-tile:
    backgroundColor: "{colors.surface}"
    rounded: "{rounded.lg}"
    padding: "14px 16px"
  status-pill:
    backgroundColor: "{colors.accent-soft}"
    textColor: "{colors.accent}"
    typography: "{typography.label}"
    rounded: "{rounded.full}"
    padding: "2px 8px"
  issue-row:
    backgroundColor: "{colors.surface}"
    height: "44px"
    padding: "0 16px"
  issue-row-hover:
    backgroundColor: "{colors.hover}"
  issue-row-stacked:
    backgroundColor: "{colors.surface}"
    padding: "12px 16px"
  kbd:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink-muted}"
    rounded: "{rounded.sm}"
    padding: "0 5px"
---

# Design System: Software Factory

## Overview

**Creative North Star: "The Flight Console"**

A calm operations desk for one operator. Agents work in the background and the page shows only what changed and who acts next. It is dense but never loud: cool-grey canvas, white panels outlined by hairlines, Geist at 13px, and one saturated colour per kind of next actor. Nothing decorates. When something needs a person, the page says so with shape, label and colour together.

The system is quiet, precise and without flourish. Brand lives in small details: the two-tone wordmark square (ink with an accent corner), Geist and Geist Mono, tabular numerals on every count. The reading column (plans, issue context, PR bodies) is the one place type grows to 15px, because that is where the operator actually thinks.

It rejects marketing gloss, decorative gradients, glassmorphism, hero-metric dashboards, and any colour that doesn't map to a status or an action.

**Key Characteristics:**
- Hairline-bordered panels on a cool-grey canvas; flat at rest.
- Six status families, one per next actor, each carried by colour, icon shape and a text label.
- Dense rows (44px), 13px body, mono for ids, counts, paths and times.
- Light by default; dark follows the system setting or `data-theme="dark"`, with every token redefined.
- A single sticky decision bar is the only floating, shadowed element.

## Colors

A cool neutral field with one blue accent and four status hues, each paired with a soft tint for fills. Values below are the light theme; dark redefines every token with the same roles (accent `#86a8ff`, canvas `#0c0d10`, surface `#141519`).

### Primary
- **Operator Blue** (`#2b54d4`): the person's turn. Links, "to review" status, the selected window on Metrics, every focus ring, the wordmark corner. Soft fill: **Review Wash** (`#edf1fd`).

### Secondary
- **Alarm Red** (`#c42d1d`): needs attention or blocked, destructive actions, error text. Soft fill: **Alarm Wash** (`#fdeeec`).
- **Agent Violet** (`#6b3fd1`): an agent is working; also merged PRs. Soft fill: **Agent Wash** (`#f3effd`).
- **Ship Amber** (`#9a5300`): in the PR, merge and deploy leg, and paused or at-risk meters and "what to weigh" panels. Soft fill: **Ship Wash** (`#fcf3e3`).
- **Done Green** (`#157a3e`): deployed or released, open PR, added diff lines. Soft fill: **Done Wash** (`#e9f6ee`).

### Neutral
- **Console Grey** (`#f7f7f8`): page canvas.
- **Panel White** (`#ffffff`): panels, rows, inputs, tabs.
- **Sunken Grey** (`#f2f2f4`) and **Hover Grey** (`#f4f4f6`): table headers, code, meter tracks; row and button hover.
- **Hairline** (`#e6e6ea`) and **Hairline Strong** (`#d7d7dd`): panel and row dividers; kbd and tracker-state edges.
- **Field Edge** (`#8b8b96`): the border of inputs and secondary buttons, dark enough to be seen as a control edge.
- **Ink** (`#17171c`): text and the primary button. **Ink Muted** (`#5d5d6a`): secondary text, labels, timestamps. **Queued Grey** (`#6b6b78`): waiting work.

### Named Rules
**The Next Actor Rule.** A colour answers "who acts next?": blue is you, violet is an agent, amber is the ship pipeline, red is blocked, green is finished, grey is waiting. A hue is never used for emphasis alone.

**The Never Colour Alone Rule.** Every status carries a shape-coded icon (filled, ringed, half, spinning, dashed) and a text label. Colour reinforces; it is never the only signal.

## Typography

**Display Font:** Geist (with ui-sans-serif, system-ui, Segoe UI)
**Body Font:** Geist
**Label/Mono Font:** Geist Mono (with ui-monospace, SF Mono, Menlo, Consolas)

**Character:** A neutral grotesque for text and its monospaced sibling for everything the operator might copy or compare: ids, counts, branches, times. Small sizes, tight tracking on large numbers, and weights from 400 to 600 only.

### Hierarchy
- **Title** (600, 22px/28px, -0.01em): the page `h1` (Issues, issue title).
- **Headline** (600, 16px/24px): section heads on the issue page.
- **Subhead** (600, 14px/20px): panel and group headers, PR titles. A group's count sits beside its name at the same 14px in mono, weight 500.
- **Body** (400, 13px/20px): the default for rows, forms and rail panels.
- **Prose** (400, 15px/24px, capped at 72ch): plans, issue context, agent messages. The reading size. Headings inside prose stay below the page's own section heads: `h1` and `h2` take the Headline size (16px), `h3` and `h4` stay at 15px and stand apart by weight 600 alone.
- **Label** (500, 12px/16px): field labels, status text, meta, table headers, and the facts in a group header ("2 blocked · 4 to review").
- **Overline** (500, 11px/16px, +0.06em, uppercase): rail section labels.
- **Stat** (500, 26px/32px, -0.02em, mono tabular): the number on a summary tile (Metrics, transcript header). Never on the home board, which counts in group headers instead.
- **Mono** (400, 12px/18px, tabular figures): ids, paths, code, tool calls.

### Named Rules
**The Reading Size Rule.** Only text a person reads to decide (plans, context, agent messages) is 15px. Everything operable stays at 13px or smaller.

**The Mono For Data Rule.** Anything that is an identifier or a measurement (BEI-27, `3/5`, 4m, branch names) is set in Geist Mono with tabular figures.

## Layout

A 4px base grid with a spacing scale of 4, 8, 12, 16, 24, 32 and 48. The page is a centred column capped at 1360px with 24px side padding (16px under 640px). Reading pages (`is-reading`) cap at 880px.

The home board is a bar (title, filter, load meters), any failed-deploy banners, then one panel per group of 44px issue rows with an activity rail beside them. Each group header carries its own count and one fact worth acting on, so there is no separate tile row. Groups with nothing in them shrink to header lines that share one quiet strip. Rows use a five-column grid: status (156px), id (72px), title, slot and age (102px), next step (112px). The issue page uses a main column you read and decide in, plus a 360px rail you check while reading. From 1200px wide they sit side by side; narrower, the rail follows in one 880px column. The transcript page repeats that pattern with a main steps column and a 320px rail. Wide data tables (agent runs, verification) scroll horizontally in their own container instead of reflowing.

Wrapping is by flex-basis, not by breakpoint. Three widths change the layout:
- **820px, measured on the row group itself** (a container query, not the viewport): below it each issue row stacks into three lines. Status and next step sit on top, the id sits beside a title clamped to two lines, and slot and age go underneath. A phone and a desktop window squeezed by the activity rail get the same treatment.
- **1200px viewport:** the issue page's rail moves under the main column, and the page narrows to 880px.
- **640px viewport:** padding tightens, the filter goes full width, the group-order hint drops, summary tiles go two across, and banner actions move under their message.

## Elevation & Depth

Flat by default. Depth comes from tonal layering (canvas, surface, sunken) and 1px hairlines, not from shadow. The single exception is the sticky decision bar that floats at the bottom of a plan waiting for review.

### Shadow Vocabulary
- **Pop** (`box-shadow: 0 1px 2px rgba(16,17,20,0.06), 0 8px 24px rgba(16,17,20,0.10)`; darker in dark mode): the sticky decision bar only.
- **Focus ring** (`box-shadow: 0 0 0 2px #ffffff, 0 0 0 4px #2b54d4`): every focusable control, with a transparent outline kept for forced-colors.
- **Inset focus ring** (`box-shadow: inset 0 0 0 2px <accent>, inset 0 0 0 4px <surface>`): the same ring drawn inward. Use it for a control that fills a box that clips its overflow: the whole issue row, reading tabs, a PR's "Full description" toggle, transcript tool-call rows.

### Named Rules
**The Unclipped Ring Rule.** A focus ring is never cut off. If a control sits flush against the edge of a container that clips overflow, its ring is drawn inward; if its hit area is larger than its label, the ring circles the label.

**The Flat Until Floating Rule.** A surface gets a shadow only when it floats above content that scrolls under it. Cards, panels and rows never do.

## Shapes

Gently rounded, never pill-shaped except for status. Controls use 6px, panels and tiles 10px, small details such as code and kbd 4px, and status pills and meter bars are fully round. Borders are always 1px, and tabs mark the selected one with a 2px underline. A focus ring on something that fills a panel's last edge follows the panel's inner corner (9px). Stage nodes in the pipeline are 16px circles joined by a 2px line.

## Components

### Buttons
- **Shape:** 6px radius, 34px tall (28px small), 12px horizontal padding, weight 500. A link styled as a button carries no underline.
- **Primary:** Ink fill, white label; hover steps to Ink Muted. The one confirming action per surface.
- **Accent:** Operator Blue fill; hover brightens 8%.
- **Secondary:** white fill, Field Edge border; hover fills Hover Grey.
- **Ghost:** transparent; hover fills Hover Grey.
- **Danger:** white fill with red label; hover floods red with a white label.
- **States:** disabled is 50% opacity with `not-allowed`; loading swaps the icon for a 14px spinner. Focus is the shared ring.

### Chips and status
- **Status:** an icon plus label in 12px weight 500. The tinted variant sits in a full-round pill filled with the status wash and uses the status colour for its label.
- **Tracker state:** a 24px bordered tag, prefixed with the tracker's name in muted text, dashed while syncing. The name comes from the tracker integration, never from the template.

### Panels and tiles
- **Corner Style:** 10px. **Background:** Panel White on Console Grey. **Border:** 1px Hairline. **Shadow:** none.
- **Summary tile:** static, not a control. Label in the status colour with its icon, a 26px mono number, a 12px caption. Used for run and metric summaries; the home board does not use tiles.

### Group header (home board)
- Status icon, a 14px name, then its count in mono, then at most one fact in 12px muted text. A blocking fact ("2 blocked", "3 failed to deploy") turns Alarm Red at weight 600. A short hint that explains the group's order sits at the right and drops on phones.
- **Empty groups** don't get a panel. Consecutive empty groups share one strip of header lines, with muted name and count. While a filter is active, the strip and any group with no matches are hidden.

### Inputs and fields
- **Style:** 34px high, white fill, 1px Field Edge, 6px radius, with a leading icon and an optional `kbd` hint.
- **Focus:** the ring appears on the wrapper (`:focus-within`).
- **Error:** the border and hint turn Alarm Red; labels stay Ink.

### Navigation and tabs
- A 48px top bar on a white surface with a bottom hairline: wordmark left, Metrics link and notification toggle right. Reading tabs are 44px tall with a 2px ink underline for the selected tab and mono counts in a pill. Transcript view modes use a segmented control on a sunken track.

### Issue row
- 44px, five columns, hairline divider above, hover fills Hover Grey. Titles are weight 500; the reason a row is blocked appears under it in 11px red. The next step is right-aligned blue text with an arrow.
- **One link per row.** The title is the row's only link to the issue. It stretches over the whole row, so a click anywhere opens the issue and the row is a single Tab stop. Screen readers hear the next step as part of the link's name. A link that goes elsewhere (the PR) sits above the stretched layer.
- **Focus:** the row's own edge, drawn with the inset ring; the row also fills with Hover Grey while anything in it has focus.
- **Stacked** (row group under 820px): three lines with 12px padding, as in Layout. The next step keeps its compact look but gets a 44px tall hit area, and its focus ring circles the label.

### Pipeline (signature component)
- A row of 16px stage nodes on a 2px track: past stages are filled and checked, the current stage has a status-coloured ring with a 4px soft halo, a blocked stage is a red alert node. Each stage shows an actor line below the label, and a second row of bands maps stages to the tracker's states.

### Decision bar (signature component)
- A sticky panel on the issue page with a stronger border and the Pop shadow. Copy on the left says what is being decided; actions on the right, with rework expanding into a form in place.

### Banners
- Icon, bold lead, body, optional action. Warn, danger and success use the matching wash with no border; the neutral variant is bordered.

### Transcript steps
- Agent messages in 15px prose down the middle; tool calls fold into one-line groups, each call opening to a mono input and output block. Diffs use red and green washes with a signed gutter. Errors tint the summary row.

## Do's and Don'ts

### Do:
- **Do** colour by next actor (blue, violet, amber, red, green, grey) and always pair it with an icon shape and a label.
- **Do** set ids, counts, paths and times in Geist Mono with tabular figures.
- **Do** keep panels flat, 1px Hairline, 10px radius; use the Pop shadow only on a floating bar.
- **Do** use `var(--…)` tokens and redefine every one for dark mode.
- **Do** keep prose to 72ch and 15px for text a person reads to decide.
- **Do** put the consequence beside an action (the "Other actions" rows) so the button never stands alone.
- **Do** show one focus ring everywhere (2px surface, 2px accent) and keep it visible on every control; draw it inward where a container would clip it.
- **Do** put a group's count and its one actionable fact in its header, and give each row exactly one link to its issue.

### Don't:
- **Don't** use a status hue for decoration or emphasis that isn't a status.
- **Don't** convey state by colour alone.
- **Don't** add gradients, glass blur, glow, or large hero numbers.
- **Don't** put a row of summary tiles above the home board's groups; the counts belong in the group headers.
- **Don't** introduce a second font family or weights outside 400–600.
- **Don't** shadow cards or rows, or nest panels inside panels.
- **Don't** round controls past 6px or panels past 10px; only status pills and meter bars are full-round.
- **Don't** use tracker-specific wording or logos as part of the system's own vocabulary; a tracker's names belong to its integration (see PRODUCT.md).

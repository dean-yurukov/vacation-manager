---
name: Vacation Manager
description: Calm, dependable leave management for one company. Quiet surfaces, one steady blue, a small morning sun.
colors:
  primary: "#2457d6"
  primary-hover: "#1e4bbd"
  primary-active: "#1a41a4"
  primary-soft: "#ebf1fd"
  primary-soft-hover: "#dfe8fc"
  primary-border: "#c8d7f7"
  sun-from: "#fbbf24"
  sun-to: "#f97316"
  bg: "#f4f6fa"
  sidebar: "#ebeff6"
  surface: "#ffffff"
  surface-muted: "#f8f9fc"
  hover: "#f2f5f9"
  border: "#e0e5ed"
  border-soft: "#eceff4"
  border-strong: "#cdd4df"
  ink: "#141c2b"
  text: "#2a3344"
  muted: "#5a6475"
  icon: "#6b7689"
  placeholder: "#667085"
  success: "#15803d"
  success-hover: "#11692f"
  success-active: "#0e5a28"
  success-soft: "#e7f5ec"
  success-border: "#bfe2cc"
  success-ink: "#14532d"
  warning-soft: "#fdf4dd"
  warning-border: "#f3dba3"
  warning-ink: "#854d0e"
  danger: "#c42b34"
  danger-hover: "#a8222b"
  danger-soft: "#fdeeef"
  danger-border: "#f5c7ca"
  danger-ink: "#9f1d26"
  info-ink: "#1d3f99"
  away: "#c2410c"
  away-soft: "#fff3e9"
  away-border: "#fbd5b8"
  away-ink: "#9a3412"
  paid-soft: "#e2f1fc"
  paid-ink: "#0b5a85"
  unpaid-soft: "#f1e9fd"
  unpaid-ink: "#6327a0"
  sick-soft: "#fde7ea"
  sick-ink: "#9d1a3a"
typography:
  headline:
    fontFamily: "IBM Plex Sans, system-ui, -apple-system, Segoe UI, Roboto, sans-serif"
    fontSize: "1.5rem"
    fontWeight: 600
    lineHeight: 1.25
    letterSpacing: "-0.012em"
  title:
    fontFamily: "IBM Plex Sans, system-ui, -apple-system, Segoe UI, Roboto, sans-serif"
    fontSize: "1rem"
    fontWeight: 600
    lineHeight: 1.35
  body:
    fontFamily: "IBM Plex Sans, system-ui, -apple-system, Segoe UI, Roboto, sans-serif"
    fontSize: "0.9375rem"
    fontWeight: 400
    lineHeight: 1.55
  body-dense:
    fontFamily: "IBM Plex Sans, system-ui, -apple-system, Segoe UI, Roboto, sans-serif"
    fontSize: "0.875rem"
    fontWeight: 400
    lineHeight: 1.55
    fontFeature: '"tnum" 1'
  control:
    fontFamily: "IBM Plex Sans, system-ui, -apple-system, Segoe UI, Roboto, sans-serif"
    fontSize: "0.875rem"
    fontWeight: 500
    lineHeight: 1.45
  caption:
    fontFamily: "IBM Plex Sans, system-ui, -apple-system, Segoe UI, Roboto, sans-serif"
    fontSize: "0.8125rem"
    fontWeight: 400
    lineHeight: 1.4
  label:
    fontFamily: "IBM Plex Sans, system-ui, -apple-system, Segoe UI, Roboto, sans-serif"
    fontSize: "0.75rem"
    fontWeight: 600
    lineHeight: 1.35
rounded:
  sm: "6px"
  md: "8px"
  lg: "12px"
  pill: "999px"
spacing:
  xs: "4px"
  sm: "8px"
  md: "12px"
  lg: "16px"
  xl: "20px"
  "2xl": "24px"
  "3xl": "32px"
  "4xl": "40px"
components:
  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.surface}"
    typography: "{typography.control}"
    rounded: "{rounded.md}"
    padding: "7px 14px"
  button-primary-hover:
    backgroundColor: "{colors.primary-hover}"
  button-primary-active:
    backgroundColor: "{colors.primary-active}"
  button-default:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    typography: "{typography.control}"
    rounded: "{rounded.md}"
    padding: "7px 14px"
  button-default-hover:
    backgroundColor: "{colors.hover}"
  button-approve:
    backgroundColor: "{colors.success}"
    textColor: "{colors.surface}"
    typography: "{typography.control}"
    rounded: "{rounded.md}"
    padding: "7px 14px"
  button-approve-hover:
    backgroundColor: "{colors.success-hover}"
  button-reject:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.danger-ink}"
    typography: "{typography.control}"
    rounded: "{rounded.md}"
    padding: "7px 14px"
  button-reject-hover:
    backgroundColor: "{colors.danger-soft}"
  button-delete-confirm:
    backgroundColor: "{colors.danger}"
    textColor: "{colors.surface}"
    typography: "{typography.control}"
    rounded: "{rounded.md}"
    padding: "7px 14px"
  button-icon:
    textColor: "{colors.icon}"
    rounded: "{rounded.md}"
    size: "32px"
  input:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    typography: "{typography.body}"
    rounded: "{rounded.md}"
    padding: "8px 12px"
  panel:
    backgroundColor: "{colors.surface}"
    rounded: "{rounded.lg}"
    padding: "20px"
  panel-footer:
    backgroundColor: "{colors.surface-muted}"
    padding: "14px 20px"
  nav-link:
    textColor: "{colors.text}"
    rounded: "{rounded.md}"
    padding: "6px 10px"
    height: "36px"
  nav-link-active:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
  tab:
    textColor: "{colors.muted}"
    typography: "{typography.control}"
    padding: "14px 0 12px"
  tab-active:
    textColor: "{colors.ink}"
  pill-approved:
    backgroundColor: "{colors.success-soft}"
    textColor: "{colors.success-ink}"
    typography: "{typography.label}"
    rounded: "{rounded.pill}"
    padding: "2px 8px"
  pill-pending:
    backgroundColor: "{colors.warning-soft}"
    textColor: "{colors.warning-ink}"
    typography: "{typography.label}"
    rounded: "{rounded.pill}"
    padding: "2px 8px"
  pill-away:
    backgroundColor: "{colors.away-soft}"
    textColor: "{colors.away-ink}"
    typography: "{typography.label}"
    rounded: "{rounded.pill}"
    padding: "2px 8px"
  pill-paid:
    backgroundColor: "{colors.paid-soft}"
    textColor: "{colors.paid-ink}"
    typography: "{typography.label}"
    rounded: "{rounded.pill}"
    padding: "2px 8px"
  pill-unpaid:
    backgroundColor: "{colors.unpaid-soft}"
    textColor: "{colors.unpaid-ink}"
    typography: "{typography.label}"
    rounded: "{rounded.pill}"
    padding: "2px 8px"
  pill-sick:
    backgroundColor: "{colors.sick-soft}"
    textColor: "{colors.sick-ink}"
    typography: "{typography.label}"
    rounded: "{rounded.pill}"
    padding: "2px 8px"
  avatar:
    textColor: "{colors.ink}"
    typography: "{typography.label}"
    rounded: "{rounded.pill}"
    size: "32px"
---

# Design System: Vacation Manager

## 1. Overview

**Creative North Star: "The Well-Run Office"**

Vacation Manager should feel like a well-run office on a calm morning: everything has its place, the paperwork is in order, and the person who decides is easy to find. The interface stays quiet so that people, dates and decisions carry each page. One steady blue marks what can be acted on; the morning sun lives in the logo and almost nowhere else.

The density is moderate and work-shaped. A fixed sidebar sits on a cool gray layer, a content column of at most 1240px sits on a light gray-blue floor, and white panels with hairline borders hold every table, list and form. Hierarchy comes from type weight, spacing and small status pills, not from colour blocks, gradients or oversized numbers. Motion only confirms that something changed: 160ms with a soft ease-out, and nothing at all when reduced motion is requested.

The system explicitly rejects the stock Bootstrap admin template look named in PRODUCT.md: default navbar and buttons, plain tables dropped into floating cards, uppercase section labels, nothing that feels designed for this product.

**Key Characteristics:**
- A 248px left sidebar on a cool gray layer; below 992px it becomes a slide-in drawer under a sticky top bar.
- White panels with 12px corners and a 1px hairline on a light gray-blue floor.
- One accent: Steady Blue for primary actions, selection, links and focus.
- Status always written out inside a soft pill (Approved, Pending, On leave), never shown by colour alone.
- One type family, IBM Plex Sans, in sentence case everywhere.
- Tables that turn into stacked blocks on phones, so nothing scrolls sideways.

## 2. Colors: The Steady Blue Palette

A restrained, cool palette: tinted neutrals carry almost every surface, Steady Blue marks what is actionable, and soft status washes say what state things are in.

### Primary
- **Steady Blue** (#2457d6): primary buttons, links, the active tab underline, focus rings, checked switches, the current page number and the Approvals count. It deepens on hover (#1e4bbd) and on press (#1a41a4). White text on it reaches 6.2:1.
- **Blue Mist** (#ebf1fd): the soft blue fill for count pills on active tabs, the Team lead pill, soft buttons and information notices, edged with Blue Mist Edge (#c8d7f7) where a border is needed.

### Secondary
- **Morning Sun** (#fbbf24 to #f97316): the warm gradient of the brand mark and favicon. It is the identity, not an interface colour.

### Tertiary
- **Approved Green** (#15803d): the Approve button. Approved Wash (#e7f5ec) with Approved Ink (#14532d) forms the Approved pill and success notices.
- **Pending Amber**: Pending Wash (#fdf4dd) with Pending Ink (#854d0e) forms the Pending pill and warning notices.
- **Reject Red** (#c42b34): only the final "Delete" confirmation button. Reject Wash (#fdeeef) and Reject Ink (#9f1d26) serve the soft Reject and Delete buttons, error notices and field errors.
- **Away Orange** (#c2410c): the dot inside the "On leave" pill, set on Away Wash (#fff3e9) with Away Ink (#9a3412) text.
- **Leave type washes**: Paid Sky (#e2f1fc with #0b5a85 text), Unpaid Lilac (#f1e9fd with #6327a0 text) and Sick Rose (#fde7ea with #9d1a3a text) for type pills and the leave-type icons.

### Neutral
- **Clean White** (#ffffff): panels, inputs, default buttons and the active sidebar item.
- **Office Air** (#f4f6fa): the page floor behind all panels.
- **Corridor Gray** (#ebeff6): the sidebar layer and the track of the segmented switch.
- **Soft White** (#f8f9fc): table headers, panel footers and list footers.
- **Hover Haze** (#f2f5f9): row and option hover.
- **Hairline** (#e0e5ed): panel borders and dividers. **Row Line** (#eceff4) separates rows inside a panel. **Field Edge** (#cdd4df) outlines inputs and default buttons.
- **Night Ink** (#141c2b): headings, names and values. **Slate Ink** (#2a3344): body text.
- **Quiet Slate** (#5a6475): secondary text; it keeps at least 5:1 on every surface, including Office Air.
- **Icon Gray** (#6b7689): icons only. **Hint Gray** (#667085): placeholders.

### Named Rules
**The One Blue Rule.** Steady Blue is the only interaction colour. If something is blue, it can be clicked, is selected or has focus; nothing decorative is ever blue.

**The Sun Stays in the Logo Rule.** Morning Sun appears only in the brand mark and the favicon. Warmth elsewhere comes from plain words and the small orange "On leave" dot.

**The Words Before Colour Rule.** Every status pill carries its word, and Approved and Pending also carry an icon. Colour only reinforces what the text already says.

## 3. Typography

**Display Font:** none; this is product UI, so headings use the body family
**Body Font:** IBM Plex Sans (with system-ui, -apple-system, Segoe UI, Roboto, sans-serif)

**Character:** One sans family does everything. IBM Plex Sans is businesslike with a little character in its letterforms, and it covers Latin and Cyrillic equally well, so Bulgarian names sit naturally next to English labels. Weights 400, 500 and 600 carry all of the hierarchy.

### Hierarchy
- **Headline** (600, 1.5rem / 24px, line height 1.25, -0.012em): page titles such as "Approvals" or a person's name.
- **Title** (600, 1rem / 16px, line height 1.35): panel headings and option titles.
- **Body** (400, 0.9375rem / 15px, line height 1.55): running text and form values; page subtitles stop at 70ch.
- **Body Dense** (400, 0.875rem / 14px, tabular figures): table cells and list rows.
- **Control** (500, 0.875rem / 14px): buttons, form labels and status tabs.
- **Caption** (400, 0.8125rem / 13px): the second line under names, help text, meta lines and breadcrumbs.
- **Label** (600, 0.75rem / 12px, sentence case, no tracking): pills, counts and sidebar group labels.

### Named Rules
**The Sentence Case Rule.** No uppercase labels and no letter-spaced eyebrows. Headings, table headers, tabs, pills and buttons are all sentence case.

**The Tabular Numbers Rule.** Tables, counts and pagination use tabular figures, so numbers line up in columns.

## 4. Elevation

The system is nearly flat and layered by tone. Depth comes from three neutral layers (the Corridor Gray sidebar, the Office Air floor, Clean White panels) and from 1px hairlines. Shadows are small and structural: they say "this is a surface", never "look at me".

### Shadow Vocabulary
- **Resting surface** (`box-shadow: 0 1px 3px rgba(20, 28, 43, 0.06), 0 1px 2px rgba(20, 28, 43, 0.04)`): every panel.
- **Control lift** (`box-shadow: 0 1px 2px rgba(20, 28, 43, 0.05)`): buttons, inputs, the active sidebar item and the selected segment.
- **Popover** (`box-shadow: 0 8px 8px -4px rgba(20, 28, 43, 0.08), 0 4px 6px -2px rgba(20, 28, 43, 0.06)`): dropdown menus only.
- **Focus ring** (`box-shadow: 0 0 0 3px rgba(36, 87, 214, 0.24)`): keyboard focus on buttons and fields; other links get a 2px Steady Blue outline.

### Named Rules
**The Hairline First Rule.** Separate things with a 1px Hairline or Row Line before reaching for a shadow. A border is never paired with a shadow blur of 16px or more.

## 5. Components

### Buttons
Quiet and solid: a clear primary, plain neighbours, nothing glossy.
- **Shape:** gently rounded corners (8px; 6px on small buttons).
- **Primary:** Steady Blue fill, white 14px/500 text, 7px 14px padding and a faint inner highlight. One primary action per page area.
- **Hover / Focus:** colours shift in 160ms with an ease-out curve: hover deepens the blue, press deepens it again, and keyboard focus adds the 3px blue ring.
- **Default:** white with a Field Edge border and Night Ink text; hover turns it Hover Haze. Used for Cancel, Review, Apply and Edit.
- **Approve:** Approved Green fill with white text and a check icon.
- **Reject / Delete:** white with a light red border and Reject Ink text; hover adds Reject Wash. The solid Reject Red button is reserved for the final "Delete" on a confirmation page.
- **Icon buttons:** 32px squares (40px on touch screens), transparent with Icon Gray glyphs; hover adds a faint gray fill, or a red one for delete. Used for row actions such as edit and delete.
- **Quiet:** a text-only gray button for secondary actions such as "Clear".

### Chips
- **Style:** fully rounded pills with 12px/600 sentence-case text, 2px 8px padding and a 1px border tinted to match the fill.
- **Status:** Approved (green wash with a check), Pending (amber wash with a clock), On leave (orange wash with a dot), Team lead (Blue Mist).
- **Leave type:** Paid (sky), Unpaid (lilac) and Sick (rose), written as one short word.
- **Role:** CEO in near-black (#1d2636) with white text, Team Lead in Blue Mist, Developer in a green wash (#e6f4ee with #17603a text), Unassigned as a dashed outline, and any custom role in neutral gray.

### Cards / Containers
Panels, not cards: each one does one job.
- **Corner Style:** 12px.
- **Background:** Clean White on the Office Air floor.
- **Shadow Strategy:** the resting surface shadow (see Elevation).
- **Border:** a 1px Hairline.
- **Internal Padding:** 20px. A panel header is at least 52px tall with a Hairline below it; a panel footer sits on Soft White with a Hairline above it and holds the actions, right-aligned.
- **Structure:** a list panel always runs status tabs, then the filter toolbar, then the table, then the footer with "1–10 of 16", the pages and "Rows per page".

### Inputs / Fields
- **Style:** white fill, 1px Field Edge border, 8px corners, 8px 12px padding, 15px text and the control lift shadow. Labels sit above in 14px/500 Night Ink; required fields end with a small red asterisk; help text is 13px Quiet Slate.
- **Focus:** the border turns Steady Blue and the 3px focus ring appears.
- **Error / Disabled:** a Reject Red border (with a red ring on focus) and the message underneath in Reject Ink with an icon.
- **Switches:** yes/no settings such as "Half day only" are switches, not checkboxes.

### Navigation
- **Sidebar:** 248px on Corridor Gray, grouped under "Leave" and "Organisation" with 12px/600 sentence-case group labels. Links are 36px tall, 14.4px/500, icon plus label. Hover adds a faint gray fill; the current page is a raised white pill with a hairline, a Steady Blue icon and 600 weight. Approvals shows a blue count pill. The account menu sits at the bottom and opens upward.
- **Mobile:** below 992px the sidebar becomes a slide-in drawer opened from a sticky top bar, which is translucent Office Air with an 8px blur.
- **Breadcrumbs:** 13px Quiet Slate with › separators above detail-page titles.
- **Status tabs:** underline tabs at the top of list panels, with a 2px Steady Blue underline and a Blue Mist count when active.

### Data Tables
The signature component, where most of the work happens.
- **Header:** sentence-case 13px/500 Quiet Slate labels on Soft White, with a Hairline below.
- **Rows:** 14px text, 12px vertical padding, Row Line separators and Hover Haze on hover. The main entity is Night Ink at 500 weight with a 13px caption line underneath, for example a name over "@username".
- **Actions:** icon buttons aligned right, or Approve and Reject buttons on approval rows.
- **Phones:** below 768px each row becomes a stacked block. The main cell comes first with its actions beside it, and the other values follow with small labels such as "Team: Phoenix". Approval rows keep Approve and Reject last, after the details being decided on.

### Segmented Switch
The leave-type switch (Paid, Unpaid, Sick) on the request form: a Corridor Gray track with 10px corners and 3px inset, where the selected option is a raised white segment with a hairline.

### Empty States
Centered in the panel: a round icon well, a short Night Ink title, one line saying what will appear here or what to do next, and an optional default button.

## 6. Do's and Don'ts

### Do:
- **Do** keep Steady Blue (#2457d6) for actions, selection, links and focus only.
- **Do** build every list as one panel: status tabs, then the filter toolbar, then the table, then the footer with the count, the pages and "Rows per page".
- **Do** show every status as a pill with a word, plus an icon for Approved and Pending.
- **Do** keep text at 4.5:1 contrast or better. Quiet Slate (#5a6475) is the lightest text colour allowed; Icon Gray (#6b7689) is for icons only.
- **Do** write in sentence case and plain words: "Request leave", "Waiting for your decision".
- **Do** keep transitions at 160ms with the cubic-bezier(0.22, 1, 0.36, 1) ease-out, and switch them off for reduced motion.
- **Do** give every empty list a title and a next step.

### Don't:
- **Don't** bring back the stock Bootstrap admin template look: default navbar and buttons, plain tables dropped into floating cards, uppercase section labels, nothing that feels designed for this product.
- **Don't** use the Morning Sun gradient outside the brand mark and the favicon.
- **Don't** build dashboards from big-number stat tiles; summarise in one line and list the actual items instead.
- **Don't** nest panels, or put a card inside a card.
- **Don't** use coloured side stripes (a border-left wider than 1px) on notices, rows or panels.
- **Don't** pair a 1px border with a shadow blur of 16px or more.
- **Don't** put uppercase, letter-spaced labels above sections.
- **Don't** show the type of someone else's leave, such as "Sick", in shared views like "Away today".

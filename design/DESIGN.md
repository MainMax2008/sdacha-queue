# Sdacha Queue — design system

> Category: Productivity & SaaS
> An Open Design package (`od-design-system-project/v1`): `manifest.json` + `DESIGN.md` + `tokens.css`.
> Values live only in [`tokens.css`](tokens.css); [`tokens.json`](tokens.json) is its mirror in the
> Design Tokens format, and `python3 design/check_tokens.py` catches any divergence. Components are
> in [`kit.html`](kit.html), screens in [`screens/`](screens/), the link to the API in
> [`state-map.md`](state-map.md).

Inputs: [PRD](../docs/product/PRD.md), [reglament REG-QUEUE-2](../docs/reglament/REG-QUEUE-2.md),
[the contract](../api/openapi.yaml). The design introduces no rules of its own: every constraint on
the screen is a reglament clause, every component variant is an API field or an error code.

## 1. Purpose and mood

A student comes in for 30 seconds: find a free slot, book it, leave. An assistant keeps the screen
open for the whole session and marks attendance every 15 minutes. Hence two requirements: **the slot
grid is read at a glance**, and **the day schedule does not tire you out over three hours**.

The image is a paper sign-up ledger replacing a spreadsheet: warm paper, ink, monospaced time. No
gradients, no illustrations, no "dashboard" metric cards: this is a working tool, not a landing page.

## 2. Colour and roles

One brand colour — **ink** `--accent`. It means "an action or your choice is here": the primary
button, the selected slot, your booking, the focus ring. At most two large spots of accent on a
screen (a button + the selected slot).

- Background and card — `--bg`, `--surface`, `--surface-warm`: paper, panels, taken slots.
- Text — `--fg`, `--fg-2`, `--muted`: body, headings, secondary (≥ 4.5:1 everywhere).
- Outline — `--border` (≥ 3:1) and `--border-soft`: the outline of controls and, only where needed,
  separators.
- Action — `--accent`, `--accent-hover`, `--accent-active`, `--accent-tint`: a button, a selection,
  "mine".
- States — `--success`, `--warn`, `--danger` and their `*-tint`: attended, a refusal by a rule, an
  error and a no-show.

**Slot states** (a C-extension `--slot-*`) differ on four channels at once — fill, outline, hatching,
label — so colour is not the only signal (WCAG 1.4.1):

- **Free** — paper fill, a solid `--border` outline, the label “Free”.
- **Selected** — ink fill, no outline, the label “Selected”.
- **Taken** — `--surface-warm` with diagonal hatching, a soft outline, the label “Taken”.
- **Yours** — `--accent-tint`, a 2 px ink outline, a check icon and the label “Yours: HW-3”.
- **Booking closed (< 2 h)** — background fill, a dashed outline, a lock icon and the label “Booking
  closed” (this variant covers only the §3.4 lead-time cutoff, not temporary window closure or other
  `blockReason` values — see [state-map.md](state-map.md) §1 and §7).

Why `--warn` rather than `--danger` for refusals by a rule: "someone just took the slot", "you are
already booked", "too late" are normal operation, not a failure. Red marks only a no-show, the
no-show restriction and a technical error.

## 3. Typography

- **Headings** — `--font-display` (Iowan Old Style / Charter / Georgia): a paper ledger, not a SaaS
  template.
- **Body and controls** — the system sans `--font-body`.
- **Time and error codes** — `--font-mono` with `tabular-nums`: the column «15:00 / 15:15 / 15:30»
  stays straight, and the time stands out from the text.
- A 1.2 scale from 16 px: 12 / 14 / 16 / 18 / 22 / 28 / 34 / 40. Body text 16 px, never below 14 px
  in the interface; 12 px only for uppercase labels with letter-spacing.
- All dates and times are Moscow time, with an explicit “MSK” in the header (reglament §1.2; the
  server stores UTC).

## 4. Spacing, grid, sizes

- A 4 px grid: `--space-1…12`. Inside a card 16–24 px, between blocks 32 px.
- Container 1120 px; the student screen has two columns (windows | form and my bookings), one column
  below 920 px.
- The slot grid: `auto-fill, minmax(112px, 1fr)`; on a phone exactly 3 columns — the 12 slots of a
  window give 4 even rows.
- Touch targets ≥ 44 px (`--touch-min`) for buttons, fields and slots; secondary buttons in a list
  ≥ 36 px (WCAG 2.5.8 requires ≥ 24).
- Radii 6 / 10 / 14 px; a "pill" only for status tags.

## 5. Components

All variants are in [`kit.html`](kit.html). Names match the future React components.

- `SlotChip` — free, selected, taken, mine, closed, lost; data: `Slot.taken`, `Slot.mine`,
  `Slot.bookable`, `Slot.blockReason`, `X-Server-Time`.
- `SlotGrid` — a `fieldset` with a radio group and a legend; data: `Window.slots[]`.
- `WindowHeader` — open, cancelled (temporary booking-closed variant pending — see
  [state-map.md](state-map.md) §7); data: `Window.startsAt/endsAt/hostId/status`.
- `BookingCard` — active (can cancel), active with confirmation, active (too late), cancelled, past
  with attendance; data: `Booking.*`.
- `AttendanceRow` — awaiting start, running (mark), marked (read-only), cancelled, free; data:
  `DayEntry.*`.
- `Banner` — warn, error, info, success; data: `Error.code` → [state-map.md](state-map.md).
- `Button` — primary, secondary, danger-quiet, disabled (`aria-disabled`), pending.
- `Field` — select, textarea, field error; data: `REASON_REQUIRED`.

Rules:
- A slot is a native radio button inside a `<label>`; unavailable slots are `disabled`, but the label
  stays readable.
- An unavailable “Cancel booking” button is `aria-disabled="true"` + `aria-describedby` pointing at
  the explanation: it is visible and reachable from the keyboard, so the reason can be read.
- A destructive action (cancellation) is a quiet red button and a confirmation inside the card, with
  no modal.

## 6. States and errors

By the Open Design `state-coverage` craft rule every surface has five states: loading, empty, error,
data, edge case. For the MVP:

- **Loading** — a skeleton of 12 grey slots with `aria-busy`; the booking button shows a spinner.
- **Empty** — “No windows this week. A teacher publishes windows in advance — check back later”; in
  the day schedule — “No windows on this day”.
- **Error** — the banner answers three questions: what happened, why (a reglament clause), what to
  do. The user's choice survives an error. The text comes from [state-map.md](state-map.md) by
  `code`, not from the server's `message`: the interface does not depend on backend wording.
- **Edge cases** — a long assignment title wraps, a student name > 30 characters does not break the
  row, a 24-slot window (6 hours) gives 8 rows of the grid.

## 7. Accessibility

- Contrast: text ≥ 4.5:1, outlines and focus ≥ 3:1 — checked by `python3 design/check_contrast.py`
  (21 pairs, all pass).
- Focus: `--focus-ring` = 2 px of paper + 2 px of ink, visible on any background; for the attendance
  segment an inner 3 px ring.
- Keyboard: the “Skip to content” link first; Tab order = reading order; slots form one radio group
  (arrows inside, Tab out).
- Colour is never the only signal: labels, icons, hatching, strikethrough.
- `prefers-reduced-motion` zeroes animation durations.
- Check: `node design/shoot.mjs` takes 1280 and 390 px PNGs and looks for horizontal scrolling, small
  targets and elements without a focus ring.

## 8. Responsiveness

- above 920 px — two columns for a student, a list for the host;
- 721–920 px — one column, the booking form below the windows;
- 720 px and below — 16 px fields, the slot grid in three columns, the list turns into row cards, the
  attendance segment full width, the server time in the header moves to its own line.

## 9. Interface texts

- Address the user as “you”; button labels are verbs: “Book 15:30”, “Cancel booking”, “Yes, cancel”,
  “Keep”.
- Numbers of a rule come from the reglament, no liberties: “no later than 2 hours before the slot
  starts”, “less than 2 hours” (the boundary is inclusive — §3.4, §4.1).
- Not “Error 409” but what happened and what to do. The machine code is small at the bottom of the
  banner — for support and debugging.
- Do not invent features outside the MVP: a waiting list, a one-button reschedule, notifications
  (PRD §6).

## 10. Prompt for an agent

When an agent generates a screen or a React component by this system:

1. Include `tokens.css` as it is; introduce no new colour values, use `var(--*)`.
2. Choose the component variant by the API fields from [state-map.md](state-map.md) and distinguish
   `Slot.blockReason` / `Booking.cancelBlockReason` values instead of collapsing them into `closed`;
   if an API state has no row in the map — stop and ask the designer.
3. Do not compute the right to book or cancel yourself from the browser clock: show what the server
   returned (`Slot.bookable`, `Slot.blockReason`, `Booking.cancellable`, `Booking.cancelBlockReason`
   — see [state-map.md](state-map.md) §1–§2).
4. Before submitting, run `check_contrast.py`, `check_tokens.py` and `shoot.mjs`.
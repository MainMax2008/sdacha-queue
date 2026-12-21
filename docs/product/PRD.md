# PRD: Sdacha Queue (MVP)

Sources: [the owner's idea](idea.md), [owner decisions](owner-decisions.md) D-01…D-21, the reglament
in force [REG-QUEUE-2](../reglament/REG-QUEUE-2.md) (editions index —
[docs/reglament/README.md](../reglament/README.md)). Terms — [glossary](glossary.md).

The reglament sets the booking, cancellation and attendance rules. The PRD references its clauses and
does not repeat numbers where they are not needed for understanding. If the reglament changes, the
PRD is not edited: the specs and the checks are.

## 1. Goal and problems

Replace a shared spreadsheet for signing up to submit assignments with a service where:

- Simultaneous booking overwrites other people's rows → a slot is taken atomically: a second request
  for a taken slot is refused (REG-QUEUE-2 §3.3).
- One student takes three slots → at most one active booking per assignment (§3.2).
- Last-minute cancellations → self-cancellation closes 2 hours before the slot starts (§4.1–4.2).
- No-shows → attendance marking; after two no-shows, booking only through a teacher (§3.5, §5).
- A day schedule is needed → a list of the day's bookings for the host (§6.2–6.3).
- Assistants host too → a window has a host: a teacher or an assistant (§2.1, §2.3).

**MVP success criterion:** a teacher runs one week of submission sessions without a spreadsheet:
opens windows, students book and cancel on their own, an assistant sees their day schedule and marks
attendance.

## 2. Roles

- **Student** — see windows and slot occupancy, book, cancel their own booking, see their bookings.
  Cannot see who booked someone else's slot (§6.1) and cannot book after two no-shows (§3.5).
- **Assistant** — see the day schedule for their own windows, mark attendance in their windows,
  cancel bookings in their windows with a reason. Cannot open or cancel windows (§2.1, §2.5).
- **Teacher** — everything an assistant can, across all windows; open and cancel windows; book a
  student; correct attendance; lift the no-show restriction.

Signing in in the course version is picking a user from a list, no password (D-12). The server still
checks the current user's role on every operation.

## 3. Scenarios

1. **A teacher opens a window.** Thursday 15:00–18:00 MSK, 15-minute slots, assistant Petrov hosts →
   12 free slots.
2. **A student books.** Picks a window, a free slot and the assignment "HW-3". If they already hold an
   active booking for HW-3 — a refusal with an explanation.
3. **Two people at once for one slot.** One gets the booking, the other gets "the slot is already taken" and the
   current occupancy.
4. **A student cancels a booking.** Three hours before — allowed; exactly two hours before — allowed;
   1 h 59 min before — refused, with a hint to contact the host.
5. **An assistant opens the day schedule** and, after each slot starts, marks "attended" or "no-show".
6. **A second no-show.** The student is refused when trying to book; the teacher can book them or lift
   the restriction.
7. **A teacher cancels a window** (illness): all bookings of the window are cancelled with a reason
   and do not count as no-shows.

## 4. Functional requirements

### Windows and slots
- **FR-01.** A teacher creates a window: start and end date and time, slot length (15 minutes by
  default), host (a teacher or an assistant). — §2.1–2.3, D-06, D-07
- **FR-02.** The window length is a multiple of the slot length; otherwise the window is not created.
  The window is split into slots with no gaps. — §2.2
- **FR-03.** Booking a window is open right after it is created. — §2.4
- **FR-04.** A teacher cancels a window; the window's active bookings get the status "cancelled" with
  the reason "window cancelled" and do not count as no-shows. — §2.5

### Booking
- **FR-05.** A student books a free slot, naming an assignment from the course list. — §3.1, D-04
- **FR-06.** At most one active booking per student per assignment, for slots that have not started —
  both when booking themselves and through a teacher. After a cancellation or once the slot has
  started, they can book again. — §3.2, D-04, D-19
- **FR-07.** A slot holds at most one active booking; with simultaneous requests exactly one succeeds.
  — §3.3
- **FR-08.** Self-booking — if at least 2 hours remain before the slot starts, boundary inclusive. The
  time comes from the server. — §3.4, §1.2
- **FR-09.** A student with two or more no-shows in the course does not book themselves; a teacher
  books them. — §3.5, D-02

### Cancellation
- **FR-10.** A student cancels their own active booking if at least 2 hours remain before the slot
  starts, boundary inclusive. — §4.1
- **FR-11.** Otherwise — a refusal saying to contact the host or the teacher. — §4.2
- **FR-12.** A window host and a teacher cancel any active booking at any time, a reason being
  mandatory; that is not a no-show. — §4.3, D-17

### Attendance
- **FR-13.** After the slot starts, the window host marks attendance: "attended" or "no-show"; before
  the slot starts — a refusal. — §5.1
- **FR-14.** A teacher corrects the attendance mark. — §5.2
- **FR-15.** A student's no-show counter = the number of bookings marked "no-show"; cancelled
  bookings do not count. A teacher can reset the counter. — §5.3–5.4

### Viewing
- **FR-16.** A student sees windows, slot occupancy (free/taken) and their own bookings; they do
  not see other people's names. — §6.1, D-09
- **FR-17.** The day schedule: the day's slots, the student, the assignment, the status, attendance.
  An assistant — for their own windows, a teacher — for all. — §6.2–6.3

## 5. API operations (MVP, 12)

Contract — [`api/openapi.yaml`](../../api/openapi.yaml). The current user comes in the `X-User-Id`
header (course sign-in, D-12).

1. `GET /api/me` — anyone; the current user, role, no-show counter.
2. `GET /api/users` — anyone; the list of users for the course sign-in.
3. `GET /api/assignments` — anyone; the course assignments (FR-05).
4. `POST /api/windows` — teacher; create a window (FR-01–03).
5. `GET /api/windows` — anyone; windows for a period with slots and occupancy (FR-16).
6. `POST /api/windows/{windowId}/cancel` — teacher; cancel a window (FR-04).
7. `POST /api/bookings` — student or teacher; book a slot (FR-05–09).
8. `GET /api/bookings/my` — student; my bookings (FR-16).
9. `POST /api/bookings/{bookingId}/cancel` — student, host or teacher; cancel a booking (FR-10–12).
10. `PUT /api/bookings/{bookingId}/attendance` — host or teacher; mark or correct attendance
    (FR-13–14).
11. `GET /api/schedule/day` — assistant or teacher; the day schedule (FR-17).
12. `POST /api/students/{userId}/no-shows/reset` — teacher; reset the no-show counter (FR-15).

## 6. Out of MVP

Waiting list (D-13), a separate reschedule operation, notifications (D-17), grades, real
authorisation (D-12), multiple courses, delayed opening of booking.

## 7. Open questions

1. Is a change log needed (who cancelled a booking and when) to settle disputes? In the MVP only the
   latest cancellation reason is stored.
2. Can attendance be marked retroactively with no time limit (for example, a week later)?
3. Should a student see their no-show counter in advance, before a booking refusal? In the MVP — yes,
   via `GET /api/me`.
4. ~~Does the 2-hour threshold (§3.4) apply when a teacher books a student?~~ Closed by decision
   D-21: the threshold does not apply, but nobody books a slot that has started (`TOO_LATE`).
5. ~~Does an active booking whose slot has already started block a new booking for the assignment?~~
   Closed by decision D-19: it does not.
6. **Temporary booking closure — existing bookings (§2.4, §4.1, §4.3, §5.1).** When a teacher
   temporarily closes booking for a window (without cancelling it), do existing active bookings stay
   active and remain cancellable/markable, or are they blocked? (Booking transfer is out of scope.)
7. **Temporary booking closure — roles (§2.1, §2.5, D-11).** Can any teacher close and reopen booking
   for any window (like cancellation under D-11), or only the teacher who hosts it? Can an assistant
   host close or reopen their own window?
8. **Temporary booking closure — reason and repeat operations (§2.5, §4.3).** Is a non-empty reason
   mandatory (min/max length; `CancelRequest.reason` currently has no `required` or `minLength`),
   shown verbatim to students, and preserved or cleared on reopen? Are repeated close/reopen calls
   idempotent or `409`? What happens to the closure reason if the window is later cancelled?
9. **Temporary booking closure — time limits (D-21).** Can booking be closed or reopened for a
   window that has already started or ended?
10. **Temporary booking closure — teacher booking (§3.5).** Does temporary closure block a teacher
    from booking a student via `studentId`, or only student self-booking?
11. **Temporary booking closure — refusal precedence (`booking_block` / `Slot.blockReason`).**
    Currently `NO_SHOW_LIMIT` is checked before `WINDOW_CANCELLED`, and `ASSIGNMENT_ALREADY_BOOKED`
    is checked after `booking_block`. What precedence should temporary closure have against
    `FORBIDDEN`, `NO_SHOW_LIMIT`, `WINDOW_CANCELLED`, `SLOT_TAKEN`, `TOO_LATE` and a student's own
    existing booking (`mine = true`)?
12. **Temporary booking closure — status model.** Should temporary closure be a new `Window.status`
    value (breaking-change risk; `day_schedule` currently filters `w.status = 'open'`) or separate
    fields on `Window` while keeping `status = open`?
13. **Temporary booking closure — host schedule and UI entry point (§6.2–6.3).** `DayEntry` has no
    window status or closure reason, and `TeacherDay` currently has no window management controls
    (create/cancel/close/reopen). Where does the teacher trigger close/reopen, and should `DayEntry`
    expose closure state?
14. **Temporary booking closure — UI label language.** The task specifies the Russian label
    «Запись закрыта», while the repository UI is in English (`AGENTS.md`). Which English label
    distinguishes it from the existing «Booking closed» (`< 2 h`, §3.4), or should Russian be used?
15. **Pending OpenSpec proposals.** Should `openspec/changes/keep-window-cancel-reason/` (storing
    and returning a window reason) and `openspec/changes/day-schedule-shows-cancelled/` be decided
    together with temporary closure so window reasons use one consistent contract shape?

# UI overhaul plan: "Passport"

Brief from the owner: fun and engaging, **not AI-looking**, follows HCI principles, visually satisfying.
Drafts of six key screens: `docs/design/drafts.html` (open in a browser; phone-sized frames).

## What good apps get right, and what we take

| App | What it does well (human factors) | What we take | What we leave |
|---|---|---|---|
| Duolingo | Instant, physical feedback; one idea per screen; a character with personality | Tactile buttons, sub-100 ms feedback, bite-sized lessons | Streak guilt, nagging notifications, hearts that block learning |
| Headspace | Warm illustration, calm motion, friendly copy | Warm palette, gentle motion, a human voice in copy | Heavy animation on every screen |
| Brilliant | Interaction is the explanation; clean typography | Grammar shown with tappable examples, not walls of text | |
| Drops | Bold colour, almost no chrome, 5-minute sessions | Strong colour blocks for meaning, short lessons | Hiding grammar entirely |
| Finch | Kind, non-punitive progress; cosy tone | "Days practised", no loss framing | |
| Apple Fitness | A clear daily target you can close | One "Up next" card with a time estimate | |
| Things 3 | Craft: typographic hierarchy, tiny delightful details | Restraint; detail in transitions, not decoration | |

## Why most apps now look "AI-made", and how we avoid it

The look to avoid: purple-blue gradients, glassy blurred cards, sparkle icons, Inter everywhere, every block
a centred rounded card with a soft grey shadow, emoji as icons, copy like "Unlock your potential".

Our counter-moves:
- **A concept, not a template.** Learning a language is a trip: units are **postcards** on an itinerary, a
  finished unit gets a **passport stamp** with the date. The stamp is the reward; there are no XP numbers.
- **Typography with character.** *Fraunces* (a soft serif with personality) for headings and the words
  being learnt; *Atkinson Hyperlegible* (designed by the Braille Institute for low-vision readers) for
  everything else; Japanese uses the device's own Japanese font (Hiragino, Yu Gothic, Noto Sans CJK), which
  saves megabytes of download. Both web fonts are free (OFL) and self-hosted, so no requests to Google.
- **Print, not glass.** Warm paper background with a faint dot grain, 2 px ink outlines, **solid offset
  shadows** that move when pressed, like a stamp or a key. No blur, no gradients.
- **Colour only carries meaning.** Chrome is ink navy on paper. Green = right, sun yellow = almost / up next,
  tomato = stamps and "not yet". Each language gets a tint for its postcards (Spanish warm, Japanese indigo).
- **Hand-made icons and spot illustrations** (a cup for the café, a house for family), drawn in the same
  2 px line as the outlines. No emoji in the UI.
- **Copy in a person's voice**, short and specific: "You can order a coffee now." not "Great job! 🎉".

## HCI principles, applied

| Principle | How it shows up |
|---|---|
| Visibility of system status (Nielsen 1) | Segmented progress in lessons; "Up next · 6 min"; audio button shows loading/playing |
| Match with the real world (2) | Trip, postcards, stamps; examples instead of jargon ("vosotros", "el móvil" rather than "es-ES") |
| User control and freedom (3) | Leave a lesson any time (asks only if >3 answers given); undo on "skip"; switch language variant without losing progress |
| Consistency (4) | One button style per role; feedback sheets look the same in every exercise type |
| Error prevention (5) | Accent keyboard under typed answers; "Check" disabled until there's an answer; no destructive action without confirm |
| Recognition over recall (6) | Labelled tab bar (icon + word); variant picker shows example words; hints one tap away |
| Flexibility (7) | Number keys 1–4 and Enter on desktop; IME, kana or romaji input for Japanese |
| Minimalist design (8) | One primary action per screen; grammar notes collapsible |
| Error recovery (9) | The "almost" state highlights exactly what differs; mistakes come back at the end of the lesson |
| Help (10) | "Why?" link on every feedback sheet opens the grammar point |
| Fitts's law | Primary buttons full width, ≥54 px tall, in the bottom third (thumb zone); every target ≥44×44 px |
| Hick's law | Home shows one "Up next" card; paywall shows two plans |
| Gestalt | The itinerary line groups units; feedback sheet shares colour with its verdict |
| Peak-end rule | The lesson ends on the stamp and "what you can say now"; mistakes practice is offered, not forced |
| Self-determination theory | Autonomy (choose what's next, no forced daily goal), competence (can-do statements, stamps), relatedness (Kai, later sharing a postcard) |
| Response times (100 ms feels instant; Doherty's 400 ms keeps flow) | Every tap shows a visible pressed or checking state within 100 ms; verdicts (checked on the server by `answers.py`) arrive within 400 ms, measured on the launch server |

## Accessibility (WCAG 2.2 AA, a requirement, not a nice-to-have)

Checked contrast of the palette: ink on paper 13.4:1, muted text 5.4:1, white on green 5.1:1, white on
tomato 4.9:1, ink on yellow 8.9:1. Tomato as text on paper is 4.5:1 only at its darker shade (`#BF3F2A`).
Also: never colour alone (icons + words on every verdict), visible focus rings, `prefers-reduced-motion`
turns the stamp and sheet animations into fades, text scales to 200% without breaking layout,
screen-reader labels on icon buttons and the progress bar, `lang` attributes on Spanish and Japanese text so
screen readers pronounce them properly. Dark mode: the same system with ink as background and paper as text,
for evening learners.

## Motion (small, quick, meaningful)

- Button press: 3 px down, 60 ms. Feedback sheet: slides up 180 ms with a slight overshoot.
- Correct: the progress segment fills green; a short soft "tock" sound (sound on by default, one toggle off).
- Stamp: drops in with a 250 ms scale-and-settle and a faint ink spread; once per lesson.
- No confetti, no looping animation, nothing that delays the next question.

## Information architecture

Bottom tab bar on mobile, left rail on desktop: **Learn · Review (due count) · Speak · Talk · Me**.
Read moves into Learn (graded readers as postcards between units), Progress moves into Me. Talk shows Kai
with a clear Pro label. Paywall appears when opening a locked unit, never as a pop-up on launch.

## Build plan (small, verified steps)

Each step ends with `npx tsc --noEmit && npm run build`, Playwright screenshots of the touched screens
at phone and desktop sizes, an axe accessibility scan, and a code review pass, before it's committed.

1. **Tokens and type**: CSS variables for colour, spacing, radius, shadow; self-hosted fonts via
   `next/font`; base button, icon button, chip, label, sheet components. Old pages keep working.
2. **App shell**: tab bar / rail, page header, dark mode.
3. **Learn home** (done): Up next card, itinerary of postcards, stamps, days-practised dots.
4. **Lesson player** (done): exercise layouts, feedback sheets (right, almost, not yet), keyboard support, sounds,
   reduced motion.
5. **Lesson complete** (done): stamp, can-do sentence, words added, next / practise mistakes.
6. **Onboarding** (done) (with "Which Spanish?") and **paywall** (with entitlements from `BUSINESS_MODEL.md`).
7. **Review, Speak, Talk, Me** (done) restyled with the same parts.
8. **Illustrations** (done): one line drawing per unit (`Motif.tsx`), behind the shutters or in the station stamp.
9. **A look per language** (done, drafts in `design/worlds.html`): the postcards and passport stamps became a street
   with house numbers for Spanish (tiles for Spain, cut paper for Latin America) and a railway line with station
   signs and stamps for Japanese. Dark mode is night there. The parts, sizes and places of buttons are shared.

## Open questions for the owner

- Sound on by default?
- Should Kai have a visible character (an illustrated travel companion), or stay a voice?

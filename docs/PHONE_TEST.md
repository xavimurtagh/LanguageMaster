# The short test: three people, on their own phones

**The question:** should the units after 5 become stories with a mission, like unit 5, or stay exercises, like unit 6?

**Why bother:** the answer decides how units 6–10 and all later ones are built. Only people who don't know the app can give it:
you and Claude know what every button is for. Three people are enough to see a big difference or a screen that loses everyone.

**It costs you** two video calls of about five minutes per person, and a laptop that stays on while they do a unit. It costs them
two units (30 to 40 minutes each is a guess: your own try will show it) and the two calls.

The five-person test in [METHOD_TEST.md](METHOD_TEST.md) is more thorough. Use it only if this one leaves you in doubt.

## Step 1: you, today
1. Update the app and start it for phones, as in [LEARNER_TEST.md](LEARNER_TEST.md), *On a phone*.
2. On the laptop, open <http://localhost:8000/test/> and choose a Spanish: the same one for everybody.
3. Copy the link in the **Try-out** row under *Unit 5* and send it to yourself. Do the unit on your phone, out loud, without stopping.
4. Write down how long it took, and up to three things that annoyed you. Tell Claude. Anything broken is fixed before step 2.

You need nobody for this step. It is also the test of the phone link itself, which nobody has tried on a real phone yet.

## Step 2: one person
Don't look for three. Send this to **one** person who had some Spanish at school or on holiday:

> Hi! I'm building an app for learning Spanish, and I need honest people more than nice ones. It's on your phone: one unit
> tomorrow, one the day after, about 40 minutes each, and a 5-minute video call after each. A little Spanish is enough. I'm testing the
> app, not you. Would tomorrow at 7 work?

They fit if they know *hola* and *gracias* but couldn't order a coffee and ask for the bill in Spanish without thinking.
**Agree a time**, because the app runs on your laptop: it has to be on, with the window open, while they learn.

| | A | B | C |
|---|---|---|---|
| Day 1: send the link | Unit 5 | Unit 6 | Unit 5 |
| Day 2: call about day 1, then the link | Unit 6 | Unit 5 | Unit 6 |
| Day 3: call about day 2 | | | |

The links change each time you start the app, so copy them fresh from the test page. Don't explain anything and don't help. If they
write "I'm stuck", ask where, note it, then help. The test page shows how many lessons they did and how long each took.

## Step 3: the five-minute call
First the role-play of the unit they did **the day before**, without warning. Speak normally. Hint in English after 10 seconds of silence.
**2** = right without the hint, **1** = with it, **0** = not said. Accent doesn't matter. The most is 10.

**Café (after unit 5).** "You're in a café and I'm the waiter."

| | You | They should |
|---|---|---|
| 1 | "¡Hola! ¿Qué quieres?" | order a drink |
| 2 | "¿Con leche?" (water: "¿Con gas o sin gas?") | answer it |
| 3 | "¿Algo más?" | order something, or *nada más* |
| 4 | Hold up some bread: "El pan está muy bueno." | ask *¿cuánto cuesta?* |
| 5 | "¿Todo bien?" and look at your watch | ask for *la cuenta* |

**Numbers (after unit 6).** "We're friends, on our way to a class." Write 3:30, 10:15 and 20 on paper first.

| | You | They should |
|---|---|---|
| 1 | Hold up 3:30. "¿Qué hora es?" | *las tres y media* |
| 2 | Hold up 10:15. "¿Y ahora?" | *las diez y cuarto* |
| 3 | "Hoy tengo clase." | ask *¿a qué hora?* |
| 4 | Hold up 20 | *veinte* |
| 5 | "El café cuesta cincuenta." | show or write 50 |

Then ask, and write down their words:
- Day 2: "Was there a moment you felt lost? A moment you enjoyed?"
- Day 3: the same, and: "The two units worked differently. If both had been about the same topic, which way would you want for your next
  ten lessons? Why?"

## Score sheet

| | A | B | C |
|---|---|---|---|
| Unit 5: lessons done, minutes | | | |
| Unit 6: lessons done, minutes | | | |
| Café, next day (0–10) | | | |
| Numbers, next day (0–10) | | | |
| Stuck: where | | | |
| **Wants for the next ten lessons: 5 or 6** | | | |

## Decide with this (fixed before you start)
Read from the top; the first line that fits counts.

| What you see | Do next |
|---|---|
| 2 or 3 people stuck, or giving up, in the same place | Fix that place, then ask one more person |
| 2 or 3 want unit 5's way, and at least 2 did as well at the café as with numbers | Turn units 6–10 into stories with a mission |
| 2 or 3 want unit 5's way, but at least 2 did worse at the café | Keep the story, add more practice after it, ask three more people |
| 2 or 3 want unit 6's way | Leave the units as they are. Read their reasons before writing anything |

If someone can't choose, ask one more person (D, then E).

**Someone doesn't finish, or never starts?** That counts too. Ask where they stopped and why; it is often the most useful answer you get.

## What it can't tell you
- **How many** people would like it. Three people show what is badly wrong or clearly better, not percentages.
- **How much the app taught them**, because nobody is asked to speak before the unit. The longer test does that.
- **Whether the topic decided it:** food is more fun than telling the time. That's why the last question says "the same topic".

## Afterwards
Tell Claude the score sheet, then delete `backend/learner-test.db`: it holds their progress. Their voices are never stored.

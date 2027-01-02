# Learner test: Spanish unit 1

*Start with [PHONE_TEST.md](PHONE_TEST.md), the short test on people's own phones. This guide tests unit 1 with complete beginners. The
set-up at the end is the same for all tests.*

**The question:** after two lessons (about 15 minutes of learning, to be confirmed), can a complete
beginner greet someone, say their name and ask for the other person's, out loud, without the app?
And can they still do it the next day?

**You need:** 5 people, one laptop with a microphone and Chrome, a quiet room, 40 minutes each, and
a 5-minute call the next day.

## Who to ask
- Adults who have never studied Spanish. "Hola" and "gracias" from TV are fine.
- People who will be honest with you. Avoid anyone who helped with the app.
- Different ages and phone habits. At least one who says they are "bad at languages".

## Before the first person
1. Have the app running with real voices (see *Set-up* below).
2. Do lessons 1 and 2 yourself on that laptop. The voices are made the first time and kept, so this
   also makes everything load quickly for your testers.
3. Ask a Spanish speaker to read the list at the end.

## The session
**Between people, close every private window, then open a new one.** While one is still open, the next
person carries on where the last one stopped. You know it worked when the app asks "Which Spanish?".

**Answer "Which Spanish?" yourself, before you hand over the laptop,** and pick the same one for all five:
the one your Spanish speaker (below) speaks. The rest is theirs. The home page also has a placement test,
stories and "What are you learning Spanish for?". Don't explain them. If someone wanders off, write down
where they went, and after a minute say: "Please do the first lesson."

1. **Say this (1 min).** "We're testing the app, not you. If something is confusing, that's what I
   need to know. Please think out loud. I can't help while you're using it." Ask if you may take
   notes. Don't write down their name: call them A, B, C, D, E.
2. **Before (2 min).** Do the role-play below once. Most will score close to 0. That is the
   comparison: without it you can't say what the app taught.
3. **Use the app (20–25 min).** Give them the laptop and say only: "Please do the first two lessons."
   Write down the start and end time of each lesson, and every time they stop, sigh, go back, or ask
   you something. **Don't help.** If they are stuck for a full minute, help and write "stuck".
4. **Straight after (3 min).** Close the laptop. Do the role-play again.
5. **Talk (5 min).** Ask:
   - What did you learn?
   - Was there a moment you felt lost? Or silly?
   - What was it like to speak out loud to it?
   - Did the feedback on your speaking feel fair?
   - Would you do lesson 3 tomorrow if I didn't ask? Why, or why not?
6. **Agree a call for tomorrow.** Say "a couple of questions about the app". Don't mention a test, or
   they'll revise.

## The role-play
You're a new neighbour. Speak normally and smile. Give the English hint only if they are silent for
10 seconds.

| | You | They should | Hint |
|---|---|---|---|
| 1 | "¡Hola!" | greet you | "Say hi." |
| 2 | "Me llamo …" (your name). "¿Cómo te llamas?" | say their name with *me llamo* | "Tell me your name in Spanish." |
| 3 | Look at an imaginary friend beside you | ask *¿cómo te llamas?* | "Ask for his name." |
| 4 | "Me llamo Carlos." | say *mucho gusto* | "Say it's nice to meet him." |
| 5 | "¡Adiós!" | say *adiós* or *hasta luego* | "Say goodbye." |

**Score each: 2** = without the hint, a Spanish speaker would understand. **1** = with the hint.
**0** = not said, or not understandable. Accent and small slips don't matter. Maximum 10.

## The next day
Call, and do the same role-play without any practice first. Then ask: "Did you use or think of any
Spanish since yesterday?"

## Score sheet

| | A | B | C | D | E |
|---|---|---|---|---|---|
| Role-play before (0–10) | | | | | |
| Lesson 1, minutes | | | | | |
| Lesson 2, minutes | | | | | |
| Times stuck, and where | | | | | |
| Speaking steps skipped | | | | | |
| Role-play straight after (0–10) | | | | | |
| Role-play next day (0–10) | | | | | |
| Would do lesson 3? | | | | | |

## Decide with this (fixed before you start)

| What you see | What it means | Do next |
|---|---|---|
| 4 or 5 people score **2 on items 2 and 3 the next day** | It sticks | Convert units 2–5 the same way |
| High straight after, low the next day | It teaches, but doesn't last | Add spoken recall at the start of the next lesson before converting more |
| Low straight after | The lesson isn't working | Change unit 1 and test again with new people |
| 2 or more people stuck in the same place | The screen is at fault, not them | Fix that first, whatever the scores |
| 2 or more people skip the speaking | They feel watched, or don't trust it | Ask why, and fix that before anything else |

**What five people can't tell you:** whether this is better than another app, or a success rate you
could advertise. They will show you most of the big problems, which is what you need now.

## Set-up
Allow an hour, most of it waiting for downloads (about 1.3 GB, plus the tools). Kai is switched
off, so nothing here needs a graphics card or CUDA. For a phone, do steps 1 to 3, then *On a phone* below.

**1. Install the tools**
- [Python 3.12.10](https://www.python.org/downloads/release/python-31210/), from the *Files* list at
  the bottom of that page. If you already have 3.11 to 3.14, that works too: use its number in the
  `-m venv` line below. On Windows, take *Windows installer (64-bit)*, even on an ARM laptop.
- [Node.js](https://nodejs.org), version 20 or newer.
- Chrome.
- Windows only: Microsoft's
  [Visual C++ Redistributable (x64)](https://aka.ms/vs/17/release/vc_redist.x64.exe).

**2. Get the code.** [Download the ZIP](https://github.com/xavimurtagh/LanguageMaster/archive/refs/heads/project/wonderful-turing-k6hea3.zip)
and unzip it into `C:\mono` on Windows (long folder names can break the install) or your home folder
on a Mac.

**3. Install the app (once).** Open Command Prompt on Windows (not PowerShell, which may block
`npm`) or Terminal on a Mac, and go to the unzipped folder, the one that contains `backend` and
`frontend`. Run these one at a time.

Windows:

```bat
cd frontend
npm install
npm run build
cd ..\backend
py -3.12 -m venv .venv
.venv\Scripts\pip install -e ".[speech]"
```

Mac or Linux:

```bash
cd frontend
npm install
npm run build
cd ../backend
python3.12 -m venv .venv
.venv/bin/pip install -e ".[speech]"
```

**Add the Colombian voices (once).** They come as one file, `voices-colombia.zip`, from the project chat. Put it in the folder `backend\models` as it is: don't
unzip it. (No such folder yet? It is made the first time you start the app.) Without the file the app works, with its older voices.

**4. Start it (each time)**, from the `backend` folder. The first start downloads the voices and the
speech recogniser, so it takes a while.

Windows:

```bat
.venv\Scripts\python scripts\learner_test.py
```

Mac or Linux:

```bash
.venv/bin/python scripts/learner_test.py
```

When it says "startup complete", open <http://localhost:8000/es/> in a private window and allow the
microphone. Keep the other window open; Ctrl+C stops the app. If something is missing, it says what.
If a download is interrupted, start it again and it carries on where it stopped.

**5. Check it before anyone arrives.** Do lessons 1 and 2 out loud, on battery and charger as you'll
use it. You should hear every line, and the coach should answer within a few seconds.

**6. Afterwards**, delete `backend/learner-test.db`: it holds the testers' progress. If
you brought an Anki deck of your own, delete the `backend/card-media` folder too. Recordings of
their voice are never stored.

**To update to a newer version**, download the ZIP again and unzip it into the same place, choosing
*Replace the files*. That keeps the downloaded voices (a new one is fetched on the next start). Then run `npm run build` in `frontend`, the
`pip install` line in `backend`, and start it as usual.

### On a phone
A phone allows an app its microphone only at an `https` address. A free Cloudflare program makes one that leads to your laptop; you need no
account. **Install it once**, then close the window and open a new one:

```bat
winget install --id Cloudflare.cloudflared
```

On a Mac: `brew install cloudflared`. From then on, start the app from the `backend` folder like this:

```bat
.venv\Scripts\python scripts\learner_test.py --phone
```

After a while it prints an address that ends in `trycloudflare.com/es/`. Send it to yourself and open it on your phone in Safari or Chrome.
- **For other people**, open <http://localhost:8000/test/> on the laptop: it has a link for each tester that starts them in the right unit and
  times them. To let someone just look around, send them the first address.
- **It works only while the laptop is on and that window is open.** Switch off sleep mode. The address is a new one each time you start it.
- **Anyone with the address can open the app**, so send it only to people you know. The test page itself answers only on the laptop.
  Each phone gets its own progress. What people say travels through Cloudflare to your laptop, is checked there and isn't stored.
- **No microphone?** Open the link in Safari or Chrome itself, not inside WhatsApp or Instagram, and allow the microphone when asked.

This route was rehearsed on Linux with a stand-in for Cloudflare. Nobody has tried it on a real phone or on Windows yet.

### With Plus (for the owner)
The plain address opens the app as a free learner: units 6 and up are locked, and lessons can't be saved for offline. Testers' links bring Plus with
them. To have it yourself, start the app with `--plus`, and with `--phone` too if you want it there:

```bat
.venv\Scripts\python scripts\learner_test.py --plus --phone
```

### The Sounds page (for the owner, not for testers)
The practice page for the rolling *rr* is hidden until it is switched on. Start the app with `--sounds`, and with `--phone` too if you want it there:

```bat
.venv\Scripts\python scripts\learner_test.py --sounds --phone
```

Open **Speak**, then **The rolling rr**. Use the same browser each day and not a private window, so that it remembers your step. Over the phone link the
address is new each time you start the app, and the step is forgotten: tap *Next step* to get back to it.

### The café scene as people really say it (for the owner, not for testers yet)
At the end of unit 5's third lesson, *Ask for the bill*. It needs the newest `voices-colombia.zip` and Spanish from Latin America. Start the app with `--natural`, and with `--phone` too if you want it there:

```bat
.venv\Scripts\python scripts\learner_test.py --natural
```

### Kai, and what was tried
**Kai on this laptop (optional, off by default).** Talk needs an AI model: a download of about 5 GB, and a
graphics card with 6–8 GB of memory if you want quick answers. To see it, run `set LM_KAI=true` in the same
window before you start the app (Mac or Linux: `export LM_KAI=true`). Install [Ollama](https://ollama.com/download),
then run `ollama pull qwen3:8b` once. Leave Ollama running and restart the app. Without such a card it works,
but slowly: a story can take minutes.

These steps have been run on Linux from start to finish, and on one Windows laptop with Python 3.14.
Nobody has tried a Mac yet.

## For the Spanish speaker
Read each line as if you heard it in the situation. Mark anything that sounds wrong, stiff or like a
textbook, and write what you would say. Please say which country you're from.

**Say your name** (Ana has just moved in. Carlos, from next door, opens his door.)

| Spanish | Who says it, and meaning | OK? |
|---|---|---|
| ¡Hola! | Ana: Hi! | |
| Me llamo Ana. ¿Cómo te llamas? | Ana: My name is Ana. What's your name? | |
| Me llamo Carlos. | Carlos: My name is Carlos. | |
| ¡Hola! Me llamo Ana. ¿Cómo te llamas? | Ana: Hi! My name is Ana. What's your name? | |
| Hola, me llamo … | Learner: Hi, my name is (your name). | |
| ¡Hola! ¿Cómo te llamas? | Learner: Hi! What's your name? | |
| Me llamo Lucía. | Lucía: My name is Lucía. | |

**Meet someone and say goodbye** (On the stairs, Carlos meets Lucía from upstairs.)

| Spanish | Who says it, and meaning | OK? |
|---|---|---|
| ¡Hola! Me llamo Carlos. ¿Cómo te llamas? | Carlos: Hi! My name is Carlos. What's your name? | |
| Hola, Carlos. Me llamo Lucía. | Lucía: Hi, Carlos. My name is Lucía. | |
| Mucho gusto, Lucía. | Carlos: Nice to meet you, Lucía. | |
| Mucho gusto. | Lucía: Nice to meet you. | |
| ¡Adiós, Lucía! | Carlos: Goodbye, Lucía! | |
| ¡Hasta luego! | Lucía: See you later! | |
| ¡Hola! Me llamo Pedro. ¿Cómo te llamas? | Pedro: Hi! My name is Pedro. What's your name? | |
| Me llamo … | Learner: My name is (your name). | |
| ¡Mucho gusto! | Pedro: Nice to meet you! | |
| Hola, me llamo Lucía. | Lucía: Hi, my name is Lucía. | |
| ¡Adiós! | Lucía: Goodbye! | |

**Order a coffee** (Ana orders at the café. Eva writes a name on every cup.)

| Spanish | Who says it, and meaning | OK? |
|---|---|---|
| Hola. Un café, por favor. | Ana: Hi. A coffee, please. | |
| ¿A nombre de quién? | Eva: What name is it for? | |
| A nombre de Ana. | Ana: It's for Ana. | |
| Un café, Ana. | Eva: A coffee, Ana. | |
| ¡Gracias! | Ana: Thank you! | |
| De nada. ¡Hasta luego! | Eva: You're welcome. See you later! | |
| Un café. | Eva: A coffee. | |
| De nada. | Eva: You're welcome. | |

**Greet people all day** (One day in the building: morning, afternoon and night.)

| Spanish | Who says it, and meaning | OK? |
|---|---|---|
| ¡Buenos días, Carlos! | Ana: Good morning, Carlos! | |
| ¡Buenos días, Ana! | Carlos: Good morning, Ana! | |
| Buenas tardes, Ana. | Lucía: Good afternoon, Ana. | |
| Hola, Lucía. ¡Buenas tardes! | Ana: Hi, Lucía. Good afternoon! | |
| Buenas noches, Ana. | Carlos: Good night, Ana. | |
| ¡Buenas noches! ¡Hasta luego! | Ana: Good night! See you later! | |
| ¡Buenos días! | Carlos: Good morning! | |
| ¡Buenas tardes! | Lucía: Good afternoon! | |
| ¡Adiós! ¡Hasta luego! | Ana: Goodbye! See you later! | |
| ¡Buenas noches, Ana! | Learner: Good night, Ana! | |

**Your first conversation** (A language meet-up in the afternoon. Ana doesn't know anyone yet.)

| Spanish | Who says it, and meaning | OK? |
|---|---|---|
| ¡Buenas tardes! Me llamo Ana. ¿Cómo te llamas? | Ana: Good afternoon! My name is Ana. What's your name? | |
| Hola, Ana. Me llamo Pedro. | Pedro: Hi, Ana. My name is Pedro. | |
| Mucho gusto, Pedro. | Ana: Nice to meet you, Pedro. | |
| Mucho gusto. ¿Un café? | Pedro: Nice to meet you. A coffee? | |
| ¡Un café, por favor! | Ana: A coffee, please! | |
| ¡Gracias, Pedro! | Ana: Thank you, Pedro! | |
| ¡Hasta luego, Pedro! | Ana: See you later, Pedro! | |
| ¡Adiós, Ana! | Pedro: Goodbye, Ana! | |
| ¡Buenas tardes! Me llamo … | Learner: Good afternoon! My name is (your name). | |
| Mucho gusto. Me llamo Sofía. | Sofía: Nice to meet you. My name is Sofía. | |
| Mucho gusto, Sofía. | Learner: Nice to meet you, Sofía. | |
| ¿Un café? | Sofía: A coffee? | |
| Un café, por favor. | Learner: A coffee, please. | |
| ¡Gracias, Sofía! | Learner: Thank you, Sofía! | |

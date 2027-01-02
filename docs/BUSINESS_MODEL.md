# Business model and pricing

Decided by the owner (Dec 2026): the app is **paid**, with a **free tier** that teaches the basics and gives
learners words and sentences they can really use. More content becomes free later, **paid for by ads**.
This replaces "free, funded by donations" in older docs.

All figures are in euros and are estimates to check before launch. Competitor prices and server prices
change; re-check them on the day you set yours. The calculation is in the appendix so it can be re-run.

## 1. Tiers

| | **Free (Basics)** | **Plus** | **Pro** (when Kai launches) |
|---|---|---|---|
| Course | Kana (all 17 sets), units 1–5 of each language, the Survival phrasebook | Every unit, A1–A2 now, B1 later | Everything in Plus |
| Review (FSRS deck) | Yes, for the words and sentences of the units you have | Yes | Yes |
| Bring your own Anki decks (decided Dec 2026) | Yes, 300 MB of pictures and sound | Yes | Yes |
| Pronunciation coach | 10 checks a day | Unlimited (fair use) | Unlimited (fair use) |
| Reading studio, graded readers | First 3 readers | All | All |
| Offline (units saved on the device, built on 2 Jan 2027; `OFFLINE.md`) | No | Yes | Yes |
| Kai, the AI conversation partner | 1 taster conversation | No | 300 min a month |
| Ads | None in phase 1; between lessons in phase 2 | Never | Never |
| Price, one language | €0 | **€4.99 a month or €39.99 a year** | **€11.99 a month or €79.99 a year** |
| Price, both languages | €0 | **€6.99 a month or €54.99 a year** | **€14.99 a month or €99.99 a year** |

Why units 1–5 are free: they are the survival layer (greetings, where you're from, how are you, family,
café in Spanish; introductions, origin, "what is this", prices, daily verbs in Japanese). That is 25 lessons,
two to four weeks at a lesson a day: long enough to form a habit and feel real progress before being asked
to pay (value before the ask), short enough that the paywall comes while motivation is high.
**Placed past unit 5?** The unit the placement test starts you at is free too (decided Dec 2026), so nobody meets the
paywall before a lesson. One per course: it moves with a retake until a lesson in it is finished, then it stays.

The **Survival phrasebook** (about 150 phrases with audio, no exercises) makes the free tier useful to a
traveller even if they never upgrade, which is good for word of mouth.

**Each language is its own course** (`/es/…` and `/ja/…`, decided Dec 2026), so Plus and Pro are
bought **per language**, with a bundle for both at about 30% off two single plans. Most people learn
one language; the bundle catches the few who learn both without a third decision for everyone else
(the paywall shows "this language" first and "both" as the second option).

Launch with **Free and Plus only**. Two choices are easier than three (Hick's law), and Plus costs almost
nothing to serve, so every Plus subscriber is profit. Add Pro when Kai is ready and a GPU is justified
(section 4).

## 2. What it costs to run

| Item | Monthly | Notes |
|---|---|---|
| CPU server (4 vCPU, 8 GB), backups | €10–15 | Serves the API, static site and cached audio; runs Whisper for speaking exercises and the coach |
| Domain, email, monitoring | €3–5 | |
| Payments | per sale | see section 3 |
| **Total without Kai** | **about €20** | |
| GPU server for Kai (one card of ~20 GB) | about €185 | Qwen3-8B via llama.cpp; only for Pro |

Per learner, the free tier costs next to nothing: course pages are static, audio is generated once and
cached, and checking answers is plain code. The only real per-learner cost is speech recognition for
speaking exercises, which is why the coach has a daily limit on Free.

**Kai's unit cost.** Assume one GPU holds 8 conversations at once and is busy 25% of the time (people learn
in the evening, not evenly through the day): 8 × 43,200 min × 0.25 ≈ 86,400 conversation minutes a month.

| Kai use per Pro learner | Learners per GPU | Cost per Pro learner |
|---|---|---|
| 100 min / month | 864 | €0.21 |
| 200 min / month | 432 | €0.43 |
| 300 min / month (the cap) | 288 | €0.64 |

The 300-minute cap is what keeps the worst case at €0.64. Measure real concurrency on the chosen card
before launch; if it holds 4 conversations rather than 8, double these costs (still well under the price).

## 3. What a subscriber actually brings in

Prices are shown including VAT (21% assumed, as in Spain). Paddle is the recommended processor at the start:
it is the "merchant of record", so it files VAT in every country for you (5% + €0.46 per sale). Stripe is
cheaper (about 1.9% + €0.25) but then you register for and file EU VAT (OSS) yourself.

| Plan | Price | Net per month after VAT and fees (Paddle) | (Stripe) | (App store, 15%) |
|---|---|---|---|---|
| Plus monthly | €4.99 | €3.41 | €3.78 | €3.51 |
| Plus yearly | €39.99 | €2.55 | €2.67 | €2.34 |
| Pro monthly | €11.99 | €8.85 | €9.43 | €8.42 |
| Pro yearly | €79.99 | €5.14 | €5.36 | €4.68 |

Bundles: Plus for both languages brings in €4.97 a month (monthly) or €3.52 (yearly); Pro for both,
€6.43 a month on the yearly plan.

Mixing 70% yearly and 30% monthly, an average one-language Plus subscriber brings in about **€2.81 a month**.

**Break-even.** Without Kai, €20 a month of costs needs **8 Plus subscribers**. With one Kai GPU, the GPU
alone needs about **40 Pro subscribers on yearly plans** (€5.14 − €0.64 worst-case use = €4.50 margin each).

## 4. Scenarios (monthly, phase 2, after ads start)

Assumptions: 3% of monthly active learners pay (typical freemium is 2–5%; the best apps reach about 8%);
ad income is explained in section 5; costs grow with traffic.

| Monthly active learners | Paying (3%) | Subscription income | Ad income (mid case) | Costs | Left over |
|---|---|---|---|---|---|
| 1,000 | 30 | €84 | €46 | €20 | **€110** |
| 10,000 | 300 | €843 | €456 | €60 | **€1,239** |
| 50,000 | 1,500 | €4,215 | €2,280 | €200 (+ €185 per Kai GPU) | **€6,000+** |

The lesson: **subscriptions pay for the business; ads only pay for the free learners.** Don't plan on ads
funding development.

## 5. Ads (phase 2)

- **Where:** only on the end-of-lesson screen, after the celebration, and never during an exercise, in Review,
  or on Kai. About 3 impressions per active learner per day.
- **Income:** education ads on the web pay roughly €0.50–3 per 1,000 impressions (RPM), lower outside the
  US and lower without personalised ads.

  | RPM | Per daily active learner, per month | Per monthly active learner |
  |---|---|---|
  | €0.50 | €0.05 | €0.02 |
  | €1.50 | €0.14 | €0.05 |
  | €3.00 | €0.27 | €0.09 |

  A free learner costs well under €0.01 a month to serve, so even the low case covers them.
- **What ads unlock:** in phase 2, the ad-supported free tier grows from units 1–5 to the whole A1 level.
  A2 and above, the coach without limits, offline and Kai stay paid. Plus then sells "no ads" as well.
- **Rules:** EU/UK law needs consent before personalised ads (a consent banner, CMP). Default to
  non-personalised, contextual ads; it earns less but keeps the "privacy first" promise. No ads to anyone
  under 16. Keep a house-ad slot (promoting Plus) for when no ad loads.

## 6. Pricing choices and why

- **€4.99 / €39.99 for Plus** sits below the big apps (Duolingo Super, Babbel and Busuu cost roughly
  €7–14 a month, less on yearly plans; check today's prices). We're smaller and newer; being clearly cheaper
  with better grammar and Japanese is the pitch.
- **Yearly is the default choice**, shown per month (€3.33) with "Save 33%". Yearly plans cut churn and
  bring cash forward.
- **7-day free trial on yearly only**, with an in-app and email reminder 2 days before it ends. Honest
  trials get fewer refunds and chargebacks than silent ones.
- **Regional prices**: about 40–60% off in Latin America, India, Southeast Asia (Paddle and Stripe both
  support local price lists). Many Spanish and Japanese learners live there.
- **No lifetime plan** while Kai's costs are unknown. A "founding member" yearly price (€29.99 for the first
  year, first 500 people) gets early cash without a forever liability.
- **Cancelling takes 2 taps in Account**, as promised on the paywall. Hard-to-cancel subscriptions are
  illegal in a growing number of places and they wreck reviews.

## 7. What has to be built

1. **Entitlements on the server**: one row per course the user has paid for (course, plan: plus or pro,
   expiry), and checks in `/api/learn/*` so locked units return 402 with a reason; the frontend never
   decides on its own. A bundle writes a row for each course.
2. **Payment webhooks** (Paddle): subscription created, renewed, cancelled, refunded update `plan`. Verify
   signatures; make handlers idempotent.
3. **Paywall screen** (see `docs/design/drafts.html`, frame 5), shown when a learner opens unit 6, and from
   Account.
4. **Survival phrasebook**: built (`PHRASES.md`). Open in Spanish since 2 Jan 2027; the Japanese one is hidden until a native speaker has read it.
5. **Limits**: daily coach checks for Free (the fair-use limiter exists already).
6. Phase 2: an ad slot component on the lesson-complete screen, consent banner, ad-free flag for paying users.

## Appendix: the calculation

```python
VAT = 0.21
def net(gross, pct, fixed):          # gross includes VAT
    return gross / (1 + VAT) - gross * pct - fixed
# Paddle 5% + €0.46, Stripe ~1.9% + €0.25, app store 15% of the price before VAT
plus = 0.7 * net(39.99, 0.05, 0.46) / 12 + 0.3 * net(4.99, 0.05, 0.46)   # ≈ €2.81 a month
gpu_minutes = 8 * 60 * 24 * 30 * 0.25                                     # 86,400 a month
kai_cost = lambda minutes: 185 / (gpu_minutes / minutes)                  # €0.64 at 300 min
ads_per_mau = lambda rpm: 0.35 * 3 * 30 * rpm / 1000                      # DAU/MAU = 0.35
```

## Status (Dec 2026)

Built: entitlements per course with 402 on locked units (`backend/app/billing.py`), Paddle Billing
webhook (signature check, replay window, repeat-safe, out-of-order-safe), the Plus page (`/es/plus/`,
`/ja/plus/`), locked units on the home page, and "save your progress first" for guests.
To turn payments on: create the Plus prices in Paddle (7-day trial on the yearly ones), then set
`LM_PADDLE_CLIENT_TOKEN`, `LM_PADDLE_WEBHOOK_SECRET`, `LM_PADDLE_ENVIRONMENT` and `LM_PADDLE_PRICES`
(JSON, keys `es/year`, `es/month`, `ja/year`, `ja/month`, `both/year`, `both/month`), and point the
Paddle notification destination at `/api/billing/paddle`.
The Spanish Survival phrasebook is open; the Plus page doesn't list it under "Always free" yet. Not built yet: any library of graded readers (so the Plus page doesn't mention
readers), the coach's daily limit on Free (until then "unlimited" isn't a Plus benefit), a trial reminder
(Paddle has the email; the app doesn't), cancelling from Account (needs Paddle's customer portal API).

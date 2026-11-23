# Phase 7 real-user test log

3 people (at least one Tamil speaker) place 3 orders each on the rep app (`/rep`, phone, open air).
Write down every failure; each one needs a fix or a known-limit note before Phase 7 is ticked.

Setup per tester: phone model, speaker or headphones, noise suppression on (default) or off (`/rep?ns=0`),
place (quiet room / street / shop).

| # | Tester | Language | Setup | What they said | What went wrong | Fix or known limit | Retest |
|---|--------|----------|-------|----------------|-----------------|--------------------|--------|
| 1 | | | | | | | |
| 2 | | | | | | | |
| 3 | | | | | | | |
| 4 | | | | | | | |
| 5 | | | | | | | |
| 6 | | | | | | | |
| 7 | | | | | | | |
| 8 | | | | | | | |
| 9 | | | | | | | |

## Automated checks so far (synthetic voice, see eval/noise_check.py)

- 22/22 spoken Hindi/Tamil numbers and units reach the DMS as the right boxes (`scripts/number_check.py`, typed).
- Tamil-English order by audio placed end to end, clean and at 10 dB (`eval/noise_check.py --tamil`).
- Found and fixed: agent replied in Hindi to a Tamil-English rep (prompt rule); background chatter at 10 dB
  barged in and stalled the agent (start-of-speech sensitivity LOW, VAD silence 600 ms).

## Noise check results (10 orders, 19 lines, Murugan Stores, synthetic crowd babble, no browser noise suppression)

| Setting | Lines right | "Bas itna hi" missed first time / never heard | Chatter taken as the rep |
|---|---|---|---|
| clean | 19/19 | 0 / 0 | 0 |
| 10 dB, start sensitivity LOW | 19/19 | 6 / 3 | 0 |
| 10 dB, start sensitivity HIGH (default) | 17/19 | 4 / 1 | 2 (one stalled a shop pick) |
| 10 dB, LOW + end sensitivity HIGH | 19/19 | 7 / 3 | 1 |
| 5 dB, LOW | 19/19 | 6 / 1 | 1 |
| 10 dB, hold-to-talk (`--ptt`) | 19/19 | 0 / 0 | 0 |
| 5 dB, hold-to-talk | 18/19 (agent asked which Marie Gold pack; script can't answer) | 0 / 0 | 0 |

Kept: start sensitivity LOW, silence 600 ms (`VAD_START`, `VAD_SILENCE_MS` env knobs).
Also fixed: `find_retailer` showed runners-up for a clear match, so the agent asked "Murugan Stores ya Murugan
Departmental Store?" for an exact name. It now returns only the winner unless the DMS says ambiguous.

## Known limits

- In the default tap-to-talk mode, under steady crowd noise, short replies ("bas", "haan") are often not heard
  the first time: the server never sees the end of speech. Fix: the rep app's "Noisy shop: hold the button
  while you speak" switch (`?ptt=1` on the WebSocket; server speech detection off, the button marks the turn,
  pressing still interrupts the agent). With it, 0 of 20 short replies were missed at 10 and 5 dB.
  Cost: the rep needs one hand on the button. Not yet tried on a real phone.

- Noise numbers use a synthetic crowd-babble bed until `eval/noise/market.wav` (a real phone recording) exists.
- Echo: speaker vs headphones not yet tested on a phone.

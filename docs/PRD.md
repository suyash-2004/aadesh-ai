# Aadesh AI — Product Requirements Document (PRD)

Source: Claude Docs, 16 Nov 2026. Diagrams are in the online doc.

## Summary and problem

Aadesh AI is a voice agent that lets an FMCG field sales rep book a shop's order by speaking Hinglish, Tamil-English or English. It checks stock, credit and offers, gets a manager's approval when a rule is broken, places the order in the distributor's system, and confirms by voice.

**Hackathon track:** PS 02, Voice-Driven Agentic Workflow Automation. Sector: retail and FMCG distribution (MSME logistics).

### The problem

* **Reps take many orders a day, fast.** A field sales rep visits dozens of shops on a fixed route (a "beat"). At each shop they must capture a multi-line order while the shopkeeper is busy serving customers.
* **Today's tools are slow and error-prone.** Reps scroll long product lists on a small screen, or write on paper and type it in later. This leads to wrong pack sizes, missed lines and double entry.
* **Rules are checked too late.** Stock, credit limits, overdue bills, offers and discount limits are often checked after the rep has left. Orders get held or rejected, deliveries fail, and bad-debt risk grows.
* **Apps are English-first, people are not.** Reps and shopkeepers speak Hindi or a regional language mixed with English brand names.

### The solution in one line

Voice → understanding → rule checks → approval if needed → order placed → voice confirmation, with every step visible in an action log.

## Goals, non-goals and success metrics

The prototype must prove one thing: a rep can place a correct, rule-checked order by voice faster than by typing, even in a noisy shop.

### Goals

1. Capture a complete multi-line order by voice, with natural turn-taking, interruptions and corrections.
2. Enforce business rules in code, with human approval for credit, overdue and discount breaches.
3. Support Hinglish and Indian English (must), Tamil-English (should), and Marathi or Telugu (could).
4. Show response time and a full action log on screen.
5. Produce measured numbers for the submission: accuracy, latency, time saved, cost per order.

### Non-goals for the hackathon

* Real ERP or distributor-system integration (a mock system stands in)
* Payment collection, GST invoices, route planning
* A retailer-facing app, telephony, or offline mode
* Production-grade login and access control

### Success metrics

All targets are our own goals for the prototype, to be checked against measured results.

| Metric | Definition | Target | How measured |
| --- | --- | --- | --- |
| Turn latency | End of rep's speech to first agent audio | p50 under 1.0 s, p90 under 1.8 s | Client timer on every turn, logged |
| Order line accuracy | Lines with correct product and quantity, out of all lines | 90% or more clean audio, 80% or more with noise | Test set with ground truth |
| Order completion rate | Test scenarios that end in the correct placed order | 85% or more | Test set |
| Exception handling | Scripted exception scenarios handled correctly | 10 out of 10 | Scenario tests |
| Automation rate | Orders placed with no human step | Report the actual figure | Order records |
| Time per order | Voice versus typing in a basic form, same 10 orders | 40% or more faster | Timed baseline study |
| Model cost per order | Gemini usage per placed order | Under ₹5 | Token usage from each session |
| Languages shown | Indian language modes in the demo | 2 or more | Demo video |

## Users and personas

The field sales rep is the primary user. The area manager is the human in the loop. The names below are fictional.

| Persona | Who | Where and how | What they need | Aadesh AI surface |
| --- | --- | --- | --- | --- |
| Ramesh, field sales rep (primary) | Works for an FMCG distributor; most comfortable in Hindi mixed with English | At a shop counter, standing, phone in one hand, street noise, 30 or more shops a day | Book an order in under a minute, no typing, no wrong pack sizes | Rep app (voice) |
| Priya, field sales rep | Same job in Chennai; speaks Tamil mixed with English | Same as above | Same, in her own language | Rep app (voice) |
| Anil, area sales manager | Manages about 10 reps, owns credit risk for his area | On the move, checks the phone between meetings | Approve or reject exceptions in seconds, with full context | Manager console; Ops agent in Gemini Enterprise |
| Distributor operations team | Back-office staff who run dispatch and collections | At a desk | See every order, every exception, and the agent's actions | Ops dashboard |
| Shopkeeper (indirect) | Small retail store owner | Busy serving customers | A correct order delivered on time | None (benefits indirectly) |

## Core user flows and user stories

One flow carries the demo: the rep speaks, code checks, the rep confirms, and a manager steps in only when a rule breaks.

core order flow · 2 decisions, 1 correction loop, 1 approval branch

Stock shortages and unclear products are resolved inside "Matches and checks", before the read-back. Approvals come after the rep confirms, so the rep can move to the next shop while the manager decides.

### User stories

* As a rep, I want to say the whole order in one go in Hinglish, so I don't have to type at the counter.
* As a rep, I want the agent to ask me only when something is unclear, so orders stay fast.
* As a rep, I want to interrupt and correct the agent mid-sentence, so mistakes are fixed at once.
* As a rep, I want to hear about stock shortages while I'm still in the shop, so the shopkeeper can pick a substitute.
* As a rep, I want a short read-back before placing, so I can trust what was booked.
* As a rep, I want to move on to the next shop while an approval is pending, and hear when it is done.
* As a manager, I want every exception on my phone with full context, so I can decide in seconds.
* As a manager, I want to ask Gemini Enterprise which orders need me, so I don't have to open another app.
* As an operations lead, I want a log of every agent action, so I can audit it and trust it.

## Functional requirements

"Must" items make up the demo; "Should" items strengthen the score; "Could" items are bonus work if time allows.

### A. Voice session

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-1 | Rep starts a voice session from the app; a shop can be picked from today's beat or spoken | Must |
| FR-2 | Mic audio streams to the agent as 16 kHz PCM; agent audio plays back as 24 kHz PCM | Must |
| FR-3 | Rep can interrupt the agent at any time; agent audio stops at once | Must |
| FR-4 | Live transcript of both sides shown on screen | Must |
| FR-5 | Response time shown for every turn | Must |
| FR-6 | If the connection drops, the session resumes without losing the draft order | Should |
| FR-7 | Session closes by itself 30 s after the order is placed, to save cost | Should |

### B. Understanding speech

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-8 | Identify the shop from its name, owner name or area ("Gupta ji ki dukaan, Sector 12") | Must |
| FR-9 | Match spoken product names to catalogue items using aliases, local spellings and pack sizes | Must |
| FR-10 | Understand Indian quantity and unit words: box, carton, peti, dabba, packet, darjan (dozen), dedh (1.5), dhai (2.5) | Must |
| FR-11 | Ask one short clarifying question when a product, pack size or quantity is unclear | Must |
| FR-12 | Apply spoken corrections ("nahi nahi, 8 carton") to the right line | Must |

### C. Order workflow

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-13 | Keep one draft order per shop visit, updated live as the rep speaks | Must |
| FR-14 | Check stock for each line; offer partial quantity or a substitute when short | Must |
| FR-15 | Price each line and apply running offers (schemes) | Must |
| FR-16 | Check credit limit and overdue bills before placing | Must |
| FR-17 | Flag likely duplicates and unusual quantities | Should |
| FR-18 | Read the order back in short form before placing | Must |
| FR-19 | Place only after the rep clearly confirms by voice | Must |
| FR-20 | Raise an approval request to the manager when a rule is broken, and tell the rep | Must |
| FR-21 | Place the order automatically once approved, and announce it by voice | Must |
| FR-22 | Allow undo within 2 minutes of placing | Should |
| FR-23 | Give the delivery date when the order is placed | Must |

### D. Human in the loop

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-24 | Manager console lists pending approvals with full context: shop, order value, balance, limit, reason | Must |
| FR-25 | Manager approves or rejects with an optional note | Must |
| FR-26 | On rejection, agent tells the rep why and offers options (smaller order, cash payment) | Must |

### E. Visibility

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-27 | Action log of every tool call, with input summary, result and time taken | Must |
| FR-28 | Ops dashboard: orders placed, exceptions caught, automation rate, latency, cost per order | Should |
| FR-29 | Each session records languages heard, turns, token usage and estimated cost | Should |

### F. Language behaviour

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-30 | Reply in the same language mix the rep uses | Must |
| FR-31 | Repeat every quantity and amount clearly in the read-back | Must |

### G. Gemini Enterprise and bonus

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-32 | A text "Ops agent" registered in Gemini Enterprise lets managers ask about and approve orders | Should |
| FR-33 | Suggest the shop's usual items from past orders ("Gupta ji usually takes Surf 1 kg, add it?") | Could |
| FR-34 | End-of-day spoken and written summary for the rep and the manager (matches the PS 02 bonus) | Could |

## Exception handling and human-in-the-loop rules

Gemini understands and talks; plain code decides. Every business rule runs in the backend rules engine. The agent can only report a rule's result, never override it. The thresholds below are demo values, kept in one config file.

| Exception | Rule (checked in code) | What the agent does | Human role |
| --- | --- | --- | --- |
| Product unclear | Top two matches within 10 points, or best match score under 75 | Asks one short question naming the options ("Maggi 70 gram ya 280 gram?") | None |
| Product not in catalogue | No match scores 60 or more | Says it can't find it; asks to repeat or skip | None |
| Out of stock or short | Requested quantity is more than available | Offers what is available plus up to 2 substitutes (same category, price within 15%) | Rep chooses |
| Unusual quantity | More than 3 times the shop's usual quantity for that item, or over 50 cartons | Repeats the number and asks to confirm | Rep confirms |
| Possible duplicate | Same shop, 70% or more of the same lines in the last 24 hours | Warns and asks whether to add anyway | Rep confirms |
| Unclear audio | Agent is unsure of a number or product because of noise | Asks to repeat; never guesses a quantity | Rep repeats |
| Credit limit exceeded | Unpaid balance plus order value is over the shop's credit limit | Explains, raises an approval request, offers to reduce the order meanwhile | Manager approves or rejects |
| Overdue bills | Any bill overdue by more than 45 days | Holds the order and raises an override request | Manager approves or rejects |
| Extra discount asked | Extra discount above 2% | Raises an approval request | Manager approves or rejects |
| Approval rejected | Manager rejects | Reads the manager's note; offers a smaller order or cash on delivery | Rep decides |
| Rep changes mind after placing | Within 2 minutes of placing | Cancels after a spoken confirmation | Rep |
| Connection drops | WebSocket closes mid-order | Resumes the session; the draft is safe on the server | None |

### Transaction safety rules

* The agent never says "order placed" until `place_order` returns success with an order number.
* `place_order` refuses unless the rep confirmed the read-back, no blocking issue remains, and every needed approval is granted.
* The read-back covers the shop name, each line (quantity, unit, product), the total amount and the delivery date. Up to 5 lines are read in full; beyond that, the agent says "and 3 more items" plus the total.
* Every write is logged with who, what and when.
* Undo works for 2 minutes after placing. After that, only a manager can cancel.

### Order states

| State | Meaning | Can move to |
| --- | --- | --- |
| DRAFT | Lines are being captured | READY, ABANDONED |
| READY | Rep confirmed the read-back; rules checked | PLACED (no approval needed), PENDING\_APPROVAL |
| PENDING\_APPROVAL | Waiting for the manager | PLACED (approved, automatic), DRAFT (rejected, rep edits), ABANDONED |
| PLACED | In the distributor system; delivery scheduled | CANCELLED (undo within 2 minutes) |
| CANCELLED | Undone | None |
| ABANDONED | Session ended without placing | None |

## Non-functional requirements

The hardest requirement is speed: a turn should feel instant even on a phone in a noisy market.

| Area | Requirement | Target |
| --- | --- | --- |
| Latency | Time from the end of the rep's speech to the first agent audio | p50 under 1.0 s, p90 under 1.8 s |
| Latency | Backend tool calls (stock, credit, order writes) | p95 under 300 ms; backend in the same region as the model |
| Audio | Upstream 16-bit PCM 16 kHz mono in 40 ms chunks; downstream 16-bit PCM 24 kHz with a small play buffer | Matches Live API formats |
| Noise | Works with market or traffic noise at roughly 10 dB signal-to-noise; re-asks when unsure | Accuracy targets in the metrics table |
| Languages | Hinglish and Indian English (must), Tamil-English (should), Marathi or Telugu (could) | All are on the Live API language list |
| Reliability | Auto-reconnect with session resumption. Each Live WebSocket lasts about 10 minutes and audio-only sessions about 15 minutes without compression ([source](https://www.cekura.ai/blogs/gemini-live-api-pricing)), so use one session per shop visit | No lost drafts in testing |
| Security | No keys in the browser; backend uses a service account with least privilege; Firestore writes only from the backend; HTTPS and WSS everywhere | Checked before deploy |
| Privacy | Synthetic data only; use paid-tier billing so prompts are not used for product improvement | No real customer data |
| Cost | Model cost per placed order; budget alerts on the $100 credits | Under ₹5 per order; alerts at $25, $50 and $75 |
| Observability | Structured logs in Cloud Logging; every agent action written to the events collection | Every demo action traceable |
| Usability | One big mic button, works one-handed, live transcript as visual backup | Tested with 3 real users |
| Devices | Chrome on Android and desktop (must); Safari on iPhone (should) | Tested on 2 phones |

## System architecture

Gemini 3.8 Live handles listening, speaking and choosing tools. A separate rules engine in the mock DMS makes every business decision, and Firestore pushes each change to the screens in real time.

system architecture · 4 user surfaces, 4 cloud services, 2 Gemini models

The rep's audio streams through the voice server to Gemini 3.8 Live. Every tool call goes to the mock DMS over REST. The manager console and dashboard update live from Firestore, and the voice server watches for approval decisions and tells the rep.

| Component | Technology | Responsibility |
| --- | --- | --- |
| Rep app | React + Vite PWA; Web Audio AudioWorklets | Mic capture at 16 kHz, playback at 24 kHz, captions, draft card, latency badge |
| Manager console, Ops dashboard | Same React app; Firebase JS SDK listeners | Approval queue; live action log and metrics |
| Voice server | Python, FastAPI, ADK bidi-streaming, on Cloud Run | WebSocket bridge, ADK runner and live session, tools, approval watcher, latency and cost logging |
| Gemini 3.8 Live | Gemini Live API on Agent Platform | Speech understanding, replies, tool-call decisions, interruptions |
| Mock DMS API | Python, FastAPI, on Cloud Run | Catalogue and shop search, rules engine, orders, approvals, events |
| Firestore | Native mode | System of record and real-time feed for the screens |
| Ops agent | ADK (text) on Agent Engine, registered in Gemini Enterprise | Lets managers query and approve orders in chat |
| Gemini 3.5 Flash | Agent Platform | Text reasoning for the Ops agent |
| Supporting services | Secret Manager, Cloud Logging, Cloud Build | Secrets, logs, builds and deploys |

## Data model

All data lives in Firestore (Native mode), so the three web screens update in real time. The synthetic seed data has 5 reps, 2 managers, 60 shops, 120 products and 90 days of order history.

| Collection | Key fields | Notes |
| --- | --- | --- |
| `reps` | rep\_id, name, phone, languages, territory, beat\_ids, manager\_id |  |
| `managers` | manager\_id, name, phone, area |  |
| `retailers` | retailer\_id, name, owner\_name, aliases, area, beat\_id, phone, credit\_limit, outstanding, oldest\_overdue\_days, status, usual\_items (sku, avg\_qty) | Aliases include Hindi and Tamil script and spoken forms ("Gupta ji ki dukaan") |
| `products` | sku, brand, name, variant, pack\_size, units\_per\_box, boxes\_per\_carton, mrp, ptr (price to retailer), category, aliases, substitute\_skus | Aliases cover local spellings ("megi", "मैगी") |
| `inventory` | sku, warehouse\_id, available, reserved, updated\_at |  |
| `schemes` | scheme\_id, name, type (free goods, percent off, slab), applies\_to, condition (min qty or value), benefit, valid\_from, valid\_to |  |
| `orders` | order\_id, retailer\_id, rep\_id, session\_id, status, lines (sku, qty, unit, unit\_price, scheme\_benefit, line\_total, substituted\_from), subtotal, discount, total, issues, readback\_confirmed, approval\_ids, delivery\_date, created\_at, placed\_at, cancel\_until | One draft per shop visit |
| `approvals` | approval\_id, order\_id, type (CREDIT\_LIMIT, OVERDUE, DISCOUNT), details, requested\_by, assigned\_to, status (PENDING, APPROVED, REJECTED), note, created\_at, decided\_at |  |
| `events` | event\_id, session\_id, order\_id, kind (tool\_call, tool\_result, turn, interrupt, approval, exception, system), name, args\_summary, result\_summary, latency\_ms, ts | Powers the action log |
| `sessions` | session\_id, rep\_id, retailer\_id, started\_at, ended\_at, languages, turns, interrupts, latency\_ms list, token usage, est\_cost\_inr | Powers metrics |
| `config` | rules: credit check on, overdue\_days 45, max\_extra\_discount 2%, anomaly\_multiplier 3, duplicate\_window 24 h, undo\_minutes 2 | Demo values |

### Spoken units and quantity words

Lines are stored in boxes. Spoken words are converted using each product's units\_per\_box and boxes\_per\_carton. If the result is not a whole number of boxes, the agent asks.

| Spoken word | Meaning |
| --- | --- |
| peti, carton, case | Carton |
| dabba, box | Box |
| packet, pouch, piece | Single unit |
| darjan | 12 units |
| aadha | 0.5 |
| sawa | 1.25 ("sawa do" = 2.25) |
| dedh | 1.5 |
| paune | Quarter less ("paune do" = 1.75) |
| dhai | 2.5 |

## Agent tools and API specification

The voice agent has 11 tools. Each is a thin Python function that calls the mock distributor system (DMS) over REST and returns a short JSON result the agent can speak from.

### Agent tools

| Tool | What it does | Inputs | Returns |
| --- | --- | --- | --- |
| `find_retailer` | Finds a shop from spoken words | query (name, owner or area) | Up to 3 matches: id, name, area, owner, status |
| `start_order` | Opens or resumes the draft for a shop | retailer\_id | order\_id, balance, credit limit, usual items, blocking flags |
| `search_products` | Finds catalogue items for a spoken name | query, optional pack\_hint | Up to 5 matches: sku, name, pack, price, stock, match score |
| `set_line` | Adds a line or changes its quantity | sku, quantity, unit | Updated line, stock result (ok, short, out), substitutes, issues |
| `remove_line` | Removes a line | sku | Updated draft |
| `get_order_summary` | Builds the read-back and runs the checks | none | Lines, totals, offers applied, issues, read-back text |
| `confirm_readback` | Records the rep's spoken "yes" and runs final checks | rep\_said (exact words) | Status READY or PENDING\_APPROVAL, issues |
| `request_approval` | Raises an approval request to the manager | type, reason | approval\_id, assigned manager |
| `place_order` | Places a READY or approved order | none | order\_id, delivery date, total; or a refusal with the reason |
| `cancel_order` | Undoes an order within 2 minutes | order\_id, rep\_said | New status |
| `suggest_usual_items` (Could) | Suggests the shop's usual items | retailer\_id | Top 3 items with usual quantity |

Approval decisions arrive as a system message pushed into the live session, for example "[event] Approval A-12 APPROVED by Anil". The agent can then speak up without polling.

### Mock DMS REST API

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/retailers/search?q=` | Fuzzy shop search |
| GET | `/retailers/{id}` | Shop details, balance, usual items |
| GET | `/products/search?q=&pack=` | Fuzzy product search with alias matching |
| GET | `/inventory/{sku}` | Stock for one product |
| POST | `/orders` | Create a draft order |
| GET | `/orders/{id}` | Read an order |
| PUT | `/orders/{id}/lines` | Add or update a line |
| DELETE | `/orders/{id}/lines/{sku}` | Remove a line |
| POST | `/orders/{id}/evaluate` | Run the rules engine; returns issues |
| POST | `/orders/{id}/confirm` | Record read-back confirmation |
| POST | `/orders/{id}/place` | Place the order |
| POST | `/orders/{id}/cancel` | Undo within the window |
| POST | `/approvals` | Create an approval request |
| GET | `/approvals?status=PENDING` | Manager queue |
| POST | `/approvals/{id}/decide` | Approve or reject with a note |
| GET | `/metrics/summary` | Numbers for the ops dashboard |
| POST | `/events` | Write an action-log event |

Service-to-service calls carry a bearer token kept in Secret Manager.

### WebSocket protocol (rep app to voice server)

Path: `wss://<voice-server>/ws/{rep_id}/{session_id}`. Audio travels as binary frames; everything else as JSON text frames.

| Direction | Frame | Content |
| --- | --- | --- |
| App to server | Binary | Mic audio, 16 kHz 16-bit PCM, 40 ms chunks |
| App to server | `{type: "start", retailer_id, lang_hint}` | Opens the session |
| App to server | `{type: "text", text}` | Typed fallback |
| App to server | `{type: "end"}` | Closes the session |
| Server to app | Binary | Agent audio, 24 kHz 16-bit PCM |
| Server to app | `{type: "transcript", role, text, final}` | Live captions |
| Server to app | `{type: "interrupted"}` | Clear the playback buffer now |
| Server to app | `{type: "turn_complete"}` | Agent finished its turn |
| Server to app | `{type: "tool", name, status, ms, summary}` | Action log entry |
| Server to app | `{type: "order", order}` | Refresh the draft order card |
| Server to app | `{type: "approval", id, status}` | Approval banner |

## UX surfaces

Three web screens live in one React app: the rep app on a phone, the manager console, and the live ops dashboard used in the demo's split screen. A fourth surface, the Ops agent, lives inside Gemini Enterprise.

### Rep app (mobile-first web app)

* **Today's beat:** the list of shops on today's route, with a flag on any shop over its limit. Tap a shop to start, or just speak its name.
* **Order screen:**

  + A big mic button that glows while listening
  + Live captions: rep on the right, agent on the left, plus a language chip ("Hinglish", "Tamil-English")
  + A draft order card that updates live with quantity, unit and price. Short or out-of-stock lines get a badge, and substitutes show with an arrow.
  + A latency badge showing the last turn ("0.8 s")
  + An approval banner: "Waiting for Anil's approval" changes to "Approved"
  + A small text box as a typed fallback
* **Placed screen:** order number, total, delivery date, and an Undo button with a 2-minute countdown.

### Agent voice and personality

* One prebuilt voice, picked after testing 3 or 4 for how natural they sound in Hindi and Tamil.
* Polite, brief and practical, like a helpful back-office colleague. Uses "ji" naturally.
* Short sentences of about 12 words or fewer. It never lectures and never reads long lists.

### Manager console

* **Approval queue:** one card per request showing shop, rep, order total, balance, credit limit, amount over limit, overdue days, last 3 payments and the reason. Approve or Reject buttons, with an optional note.
* Updates in real time with a sound alert.
* A history tab of past decisions.

### Ops dashboard ("Agent activity")

* **Live session view:** a timeline of events (tool calls with time taken, interruptions, approvals) next to the transcript.
* **Number tiles:** orders placed today, automation rate, exceptions caught, p50 and p90 latency, average cost per order, languages heard.
* A chart of turn latency for the current session.

### Ops agent in Gemini Enterprise (text)

Managers chat with it inside the Gemini Enterprise app, for example:

* "Which orders are waiting for my approval?"
* "Approve Gupta Kirana's order."
* "Summarise today's orders by rep, in Hindi."

## Evaluation plan and metrics

A test set of 60 recorded orders plus 10 scripted exception scenarios produces every number in the submission. Each one is replayed automatically through the same WebSocket the app uses.

### Test set

| Group | Count | Language | Noise levels |
| --- | --- | --- | --- |
| Normal orders | 30 | Hinglish | Clean; market noise at 10 dB and 5 dB SNR |
| Normal orders | 15 | Tamil-English | Clean; 10 dB |
| Normal orders | 15 | Indian English | Clean; 10 dB |
| Exception scenarios | 10 | Mixed | Clean; 10 dB |

* Each order has 3 to 6 lines and a ground-truth file listing the shop and every line.
* At least half the audio comes from real voices: the team plus 3 to 5 friends or colleagues, with their consent. The rest is made with Indian text-to-speech voices.
* Record your own market and traffic noise on a phone, which avoids licence issues, and mix it in at the target noise level.

### How the test harness works

1. Read a scenario file: audio for each rep turn, plus the expected outcome.
2. Open a WebSocket as a fake client and stream the audio at real-time pace in 40 ms chunks.
3. Wait for `turn_complete`, then send the next scripted reply (for example "haan, sahi hai").
4. At the end, fetch the order from the DMS and compare it with the ground truth.
5. Save latency per turn, token usage and cost.

### Metrics computed

| Metric | How it is calculated |
| --- | --- |
| Line accuracy | Lines with the correct product and quantity, divided by expected lines |
| Order exact match | Orders with every line correct, divided by all orders |
| Completion rate | Scenarios ending in the correct final state, divided by all scenarios |
| Turns per order | Average number of rep turns to a placed order |
| Turn latency p50 and p90 | From client timers, across all turns |
| Exception pass rate | Exception scenarios handled as specified, out of 10 |
| Cost per order | Session tokens multiplied by the published price, in rupees |

Every metric is also broken down by language and noise level.

### Baseline study

Time the same 10 orders two ways, with the same person: typed into a simple order form, and spoken into Aadesh AI. Report the median seconds per order and the percentage saved.

## Commercial viability and unit economics

Model cost is roughly ₹4 to ₹8 per order, so Aadesh AI must bring more than that in extra margin or savings per order. The value comes mainly from more shops covered, fewer wrong orders and credit control, not from rep time alone. Every figure below is an estimate to replace with measured numbers.

### Where the value comes from

* **More shops per day:** faster order capture lets a rep cover more outlets or spend the time upselling.
* **Fewer wrong orders:** wrong pack sizes and missed lines cause returns and failed deliveries.
* **Credit control at the counter:** checking limits before the order is placed lowers bad-debt risk.
* **Larger orders:** "usual items" suggestions remind the shop of things it normally buys.
* **Language reach:** reps who struggle with English apps become fully productive.
* **Clean data:** every order reaches the distributor in real time.

### Model cost per order (estimate)

Gemini 3.8 Live list prices: audio in $0.005 per minute, audio out $0.018 per minute, text in $0.75 and text out $4.50 per million tokens ([Cekura summary of Google's rate card](https://www.cekura.ai/blogs/gemini-live-api-pricing)). Agent Platform prices may differ, so check the official pricing page. Two cost traps from the same source: input is billed for the whole time the session listens, and earlier turns are re-billed every turn because there is no caching.

| Cost item | Quick order (90 s, 5 turns) | Long order (2 min, 8 turns) |
| --- | --- | --- |
| Audio input, including re-billed history | about $0.024 | about $0.053 |
| Audio output (25 s and 40 s of agent speech) | about $0.008 | about $0.012 |
| Text input (prompt, tools and results each turn) | about $0.008 | about $0.015 |
| Text output (reasoning and tool calls) | about $0.005 | about $0.009 |
| **Total per order** | **about $0.045 (₹4)** | **about $0.09 (₹8)** |

Assumes about 1,670 audio tokens per minute and roughly ₹88 to the dollar.

### How to bring the cost down

* One short session per shop, closed 30 s after the order is placed (FR-7)
* A short system prompt and compact tool results
* Pause the mic stream when the rep is not speaking, and test whether this reduces billed input
* At scale, send simple repeat orders through a cheaper path (live transcription plus a text model) and keep native audio for complex or noisy orders

### Pricing proposal (to validate)

* Charge the distributor per placed order, or per active rep per month with an order allowance.
* A per-order fee of ₹10 to ₹15 covers model cost with margin. Validate this against the measured cost and pilot feedback.

### Break-even logic

Aadesh AI pays for itself when, per order, (minutes saved × rep cost per minute) + (wrong orders avoided × cost of a failed delivery) + (extra order value × margin) is more than the fee. Fill these inputs from the baseline study and a pilot; do not invent them.

## Hackathon requirement mapping

Every PS 02 capability and demo item maps to a specific Aadesh AI feature and a moment in the video.

| PS 02 requirement | Aadesh AI feature | Where the demo shows it |
| --- | --- | --- |
| Native real-time voice, sub-second replies, interruptions and spoken corrections | Gemini 3.8 Live through ADK bidi-streaming; barge-in; `set_line` applies corrections | 0:35 read-back interruption |
| Vernacular and code-switched fluency, regional names, local terms | Hinglish and Tamil-English; brand aliases; Indian unit words | 0:10 and 1:15 |
| Tool and API calling | 11 agent tools calling the DMS REST API | Action log, throughout |
| Multi-step orchestration | Shop, then lines, checks, read-back, approval, placing | The full flow |
| Intelligent decision-making | Substitutes, clarifying questions, choosing the next step | 0:10 to 0:35 |
| Exception handling | Rules engine with 12 exception cases | Stock and credit moments |
| Human in the loop | Manager console, plus the Ops agent in Gemini Enterprise | 0:55 |
| Transaction safety | Read-back, spoken confirmation, 2-minute undo | 0:35 and the placed screen |
| Workflow visibility | Action log and ops dashboard | Right half of the screen |
| Acoustic and field resilience | Browser noise suppression, re-ask when unsure, noisy test set | Market noise in the video |
| Visible latency | Per-turn latency badge and chart | Throughout |
| Measurable value and viability | Test harness metrics, cost per order, baseline study | 1:30 metrics card |
| Optional bonus: content for different audiences | End-of-day summaries for the rep and the manager (FR-34) | If built |
| Idea field: Target User & Setting | Personas | Idea deck |
| Idea field: Operational Friction | Problem section | Idea deck |
| Idea field: Action Execution Path | Core flow and architecture | Idea deck |
| Idea field: Commercial Viability | Unit economics section | Idea deck |
| Judging: Gemini Enterprise capability | Live API on Agent Platform, ADK agent design, Agent Engine, Gemini Enterprise registration | Architecture slide, end card |

## Risks, mitigations and open questions

The biggest technical risk is spoken corrections, which a third-party benchmark found Gemini 3.8 Live handles poorly. The design and the test plan both target it.

| Risk | Impact | Mitigation |
| --- | --- | --- |
| Gemini 3.8 Live handles self-corrections poorly (corrections passed 38% against a field median of 81% in [Cekura's benchmark](https://www.cekura.ai/blogs/gemini-live-api-pricing)) | Wrong lines in orders | Explicit `set_line` updates, a mandatory read-back, heavy testing of corrections; try the Extended Thinking variant if needed |
| ADK lags behind new Gemini 3.8 Live features such as async tool behaviour | Build blocked | Pin the latest ADK; fall back to the Gen AI SDK's Live connection directly |
| Network latency from India to the model's region | Misses the sub-second target | Host the backend in the same region as the model; keep tools under 300 ms; measure in Phase 3 |
| Brand names misheard | Wrong product | Aliases in several scripts, fuzzy plus sound-alike matching, clarifying questions |
| $100 credits run out | Can't finish or demo | Budget alerts, short sessions, early development on synthetic data |
| No Gemini Enterprise app access for registering agents | Weaker score on the 25% criterion | Ask at the sessions; deploying on Agent Engine still shows platform depth |
| Agent hears its own voice through the speaker | False interruptions | Headphones in the demo; echo cancellation on |
| Live demo fails in noise | Weak video | The video is recorded, so do many takes and keep the best |
| Scope creep | Unfinished prototype | Follow the cut list in the build plan |

### Open questions

* What exactly counts as "Gemini Enterprise capability" in scoring? Ask on 20 Nov.
* Does the hackathon provide a Gemini Enterprise app or trial for registering agents?
* Which region serves `gemini-3.8-live` with the lowest latency from India?
* Solo or a team of 2 to 3? Who owns what?
* Agent Platform pricing for Gemini 3.8 Live compared with the Developer API rate card.
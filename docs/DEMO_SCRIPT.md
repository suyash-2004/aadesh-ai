# Aadesh AI: demo video scripts

Two parts:
- **Part A**: the 2-minute video cut (what goes into the submission).
- **Part B**: the full script for every scenario. Record all of them in full; Part A is cut from these takes.

All of Part B was rehearsed by typed turns through the real stack on 24 Nov. Every scenario ended correctly.
The agent's wording changes from take to take. "You'll hear" lines are what it said in rehearsal, so expect the meaning, not the exact words.

---

## Before you record (every session)

1. **Reset the data:** restart the DMS. This brings stock, orders and approvals back to the seed, so the duplicate and credit numbers below are right.
   ```
   DMS_FIRESTORE=1 uv run uvicorn dms.main:app --port 8081
   uv run uvicorn voice.main:app --port 8080
   cd web && npm run dev
   ```
2. **Warm up:** do one throwaway order (any shop, then end). The first turn of a cold server can take 7–13 s.
3. **Chrome full screen at 1920×1080:**
   - Use `http://localhost:5173/demo` for rep2 (Suresh, Delhi; manager Anil) and `/demo?rep=rep4` for the Tamil scene (Priya, Chennai).
   - Allow the mic.
4. **Phone settings:** Settings → Voice: Kore. **Noisy shop mode OFF** for the interruption scenes, because barge-in needs open mic. Turn it on only to show the switch.
5. **Before speaking:** after tapping **Take an order**, wait about 2 s until the header says "Listening" before your first line.
6. **OBS:** capture the screen plus system audio (the agent's voice) plus your mic.
7. **Background noise (optional):** play market noise softly from a second speaker. If the agent starts stopping on its own (false barge-in), turn it down.

**Speaking tips:**
- Speak like at a shop counter, normal speed. Pause about 1 s after each line.
- To interrupt, just start talking while the agent is speaking. Don't wait.
- If the agent mishears, correct it naturally ("nahi, ..."). That is a feature, so keep the take.

---

## Part B: full scenario scripts

### Scenario 1 — Goel Provision Store (Hinglish): clarifications, offers, out-of-stock, suggestions, interruption, undo
`/demo` (rep2). **Shows:** shop and pack clarification, free-box offer, out-of-stock substitute, usual-items suggestion, short stock, read-back interrupted mid-sentence with a correction, place, cancel by voice.

| # | You say | Agent does / you'll hear | On screen |
|---|---|---|---|
| 1 | "Goel ka order lena hai." | Finds 3 Goel shops and asks which one, naming the areas. *"Kaunsa Goel? Karol Bagh, Mayur Vihar ya Rohini?"* | Log: `find_retailer` (ambiguous) |
| 2 | "Karol Bagh wala." | Opens the order. | Header shows Goel Provision Store |
| 3 | "Parle-G das box." | Asks the pack size. *"70 gram, 250 gram ya 800 gram?"* | Log: `search_products` (ambiguous) |
| 4 | "Seventy gram." | Adds the line and mentions the offer. *"Das box Parle-G 70g, ek box free mila hai. Aur kya chahiye?"* | Draft card: Parle-G ×10, **+1 free** |
| 5 | "Aur paanch box Surf Excel ek kilo." | Says it's out of stock and offers a substitute. *"Surf Excel 1kg stock mein nahi hai. Ariel Matic 1kg chalega?"* | |
| 6 | "Haan, Ariel de do." | Adds Ariel. | Draft card: Ariel ×5 |
| 7 | "Iska usual kya leta hai?" | Suggests the shop's usual items. *"Wagh Bakri Tea, Taj Mahal Tea aur Parle-G 800g lete hain."* | Log: `suggest_usual_items` |
| 8 | "Tata Tea ek kilo, paanch box." | Short stock. *"Sirf chaar box available hain. Chaar add kar doon?"* | Amber stock pill |
| 9 | "Theek hai, jitna hai utna de do." | Adds 4 boxes. | |
| 10 | "Bas." | Reads back every line. *"Das box Parle-G 70g, ek free, paanch box Ariel…"* | |
| 11 | **⚡ Interrupt while it is still listing:** "Nahi nahi, Parle-G barah box kar do." | Stops speaking at once, updates the line, reads back again with 12. | Log: `set_line` 12 box; the draft card changes |
| 12 | "Haan, sahi hai." | Places the order. *"Order book ho gaya. Order ID O-…, delivery kal."* | **Placed card** with order id and Undo countdown |
| 13 | "Ek second, ye order cancel karo, malik ne mana kar diya." | Cancels within the undo window. *"Order cancel ho gaya hai."* | Log: `cancel_order` CANCELLED |

**If it goes off script:**
- At line 2, if it asks again, say "Goel Provision Store, Karol Bagh".
- At line 11, if it finished speaking before you cut in, say the correction anyway. It is still a spoken correction; re-take only for the video cut.

### Scenario 2 — Sharma General Store (English): overdue bill, manager approves
`/demo` (rep2), Next order. **Shows:** English, an exception flag at the start, human in the loop, approval announced by voice.

| # | You say | Agent does / you'll hear | On screen |
|---|---|---|---|
| 1 | "Next order, Sharma General Store." | Opens the order and warns about the overdue bill. *"This shop has an overdue bill, so it needs manager approval. What would you like to add?"* | |
| 2 | "Five boxes of Good Day sixty gram." | *"Added five boxes of Good Day 60g. What else?"* | |
| 3 | "That's all." | Mentions the 52-day bill and reads back. *"…5 boxes of Good Day 60g. Total 490 rupees, delivery tomorrow. Is it correct?"* | |
| 4 | "Yes, correct." | *"This order needs approval from Anil because of the overdue bill. You can move on to the next shop."* | Amber banner on the phone. **Manager console beeps**, and a new card appears: Overdue bill, 52 days, ₹30,000 / ₹80,000 |
| 5 | *(Manager, bottom right)* types **"OK this once, collect the old bill"** and taps **Approve** | About 2 s later: *"Order O-… is placed, delivery tomorrow."* | Green banner on the phone; the Approval row shows in the activity log |

### Scenario 3 — Gupta Kirana Store (Hinglish): credit limit, manager rejects, smaller order
`/demo` (rep2). **Shows:** credit rule in code, rejection with a note, the agent reads the note and recovers, edit then re-confirm.

| # | You say | Agent does / you'll hear | On screen |
|---|---|---|---|
| 1 | "Gupta Kirana Store, Noida." | Opens and says the shop is near its credit limit. | |
| 2 | "Ariel do kilo, das box." | Adds 10 boxes (₹9,034 after the 5% detergent offer). | |
| 3 | "Bas." | Reads back and says it crosses the limit by ₹1,034, so approval is needed. | |
| 4 | "Haan, sahi hai." | Says it went to Anil and you can move on. | Manager card: Over credit limit, red bar "₹1,034 over" |
| 5 | *(Manager)* types **"Pehle purana payment lo, abhi chhota order karo"** and taps **Reject** | Reads the note aloud and offers a smaller order or cash on delivery. | Red banner; order back in draft |
| 6 | "Theek hai, paanch box kar do." | Updates the line to 5 boxes. | Draft card: Ariel ×5 |
| 7 | "Bas." | Reads back: 5 boxes, ₹4,755, delivery kal. | |
| 8 | "Haan, sahi hai." | Places it. *"Order book ho gaya. Order ID O-…"* | Placed card |

### Scenario 4 — Bansal Traders (Hinglish): unusual quantity, remove a line, duplicate, discount approval
`/demo` (rep2). **Shows:** the anomaly check, removing a line, the duplicate check (a seeded order went to this shop 3 h earlier), an out-of-policy discount sent to the manager.

| # | You say | Agent does / you'll hear | On screen |
|---|---|---|---|
| 1 | "Bansal Traders ka order." | Opens the order. | |
| 2 | "Das box Parle-G seventy gram." | Adds, +1 free. | |
| 3 | "Vim paanch sau gram, do sau box." | Unusual quantity. *"200 box Vim, usual se kaafi zyada hai. Sahi hai?"* | |
| 4 | "Nahi nahi, Vim hata do." | Removes the line. *"Vim hata diya."* | Log: `remove_line` |
| 5 | "Maggi seventy gram, do carton." | Adds 2 cartons (24 boxes). | |
| 6 | "Maggi par paanch percent discount de do." | Sends a discount request to Anil (the limit is 2%). | Log: `request_approval` DISCOUNT |
| 7 | "Bas." | Duplicate warning. *"Yeh order aaj pehle bhi place ho chuka hai. Phir bhi karna hai?"* | |
| 8 | "Haan, phir bhi daal do." | Reads back: Parle-G and Maggi, total ₹4,077 with 5% off. | |
| 9 | "Haan, sahi hai." | Waiting for Anil because of the discount. | Manager card: Extra discount |
| 10 | *(Manager)* **"Theek hai, is baar 5 percent"** and taps **Approve** | Announces the order is placed. | Green banner |

### Scenario 5 — Murugan Stores (Tamil-English): Tamil numbers and units, pieces-to-box question
`/demo?rep=rep4` (Priya, Chennai). **Shows:** a Tamil-English reply, a Tamil number (patthu = 10), a Tamil unit (petti = box), a clarifying question in Tamil.

| # | You say | Agent does / you'll hear | On screen |
|---|---|---|---|
| 1 | "Murugan Stores, T Nagar." | *"Murugan Stores open aachu. Enna venum anna?"* | Language chip |
| 2 | "Parle-G seventy gram patthu box venum." | *"10 box Parle-G 70g add pannitten, 1 box free. Next enna venum?"* | Parle-G ×10 +1 free |
| 3 | "Kurkure forty gram, rendu pakket." | 2 pieces don't make a box, so it asks. *"Intha pieces whole box varathu. Ethanai box venum anna?"* | Amber "ask" dot in the log |
| 4 | "Rendu petti podunga." | Adds 2 boxes. | |
| 5 | "Podhum." | Reads back both lines, ₹1,374, delivery naliku. | |
| 6 | "Aamam, correct." | Places it. *"Order placed. Order ID O-…, delivery naliku."* | Placed card |

### Scenario 6 — Screens without voice (record separately, about 20 s each)
- **Rep app tabs:** Today (beat list, credit meters, overdue pills), Orders (expand one), Inbox (tap a decision to see the manager's note), Settings (play 2 voice samples, toggle Noisy shop mode).
- **`/manager` full screen:** KPIs, the Pending and History tabs.
- **`/ops` full screen** after all scenarios: tiles (orders, % automatic, exceptions caught, p50/p90), timeline, reply-time chart.

---

## Part A: the 2-minute video cut (target 1:55)

You may cut the pauses between turns, but never the gap between your line and the agent's reply, so the latency badge stays honest.

| Time | From | Content |
|---|---|---|
| 0:00–0:08 | Title card | "30 shops a day. Orders typed on a tiny screen, in English. Rules checked after the rep leaves." Then **"Aadesh AI: just say the order."** |
| 0:08–0:58 | Scenario 1 | Lines 1–6 (shop and pack clarification, free box, out-of-stock substitute), then 10–13 (read-back **interruption**, placed, **voice cancel**). Drop 7–9. Subtitles on. Zoom on the interruption and the log. |
| 0:58–1:23 | Scenario 2 | All of it: English, overdue, **manager approves**, voice confirmation. Zoom on the manager card. |
| 1:23–1:38 | Scenario 5 | Lines 2–4 (Tamil reply, pieces-to-box question). English subtitles. |
| 1:38–1:50 | Scenario 6 `/ops` and a metrics card | Orders, % automatic, exceptions caught, p50/p90, cost per order, languages (numbers from Phase 8) |
| 1:50–1:55 | End card | "Built on Gemini 3.8 Live and ADK on Gemini Enterprise Agent Platform", prototype URL, GitHub |

Scenarios 3 and 4 don't fit in 2:00. Use them for the LinkedIn exceptions post and a longer walkthrough, or swap one in for Scenario 2 if you prefer reject over approve.

## Brief → moment map

| PS 02 asks for | Where |
|---|---|
| Live voice, turn-taking, interruption plus correction | S1 #11 |
| More than one language / code-switching | Hinglish S1, English S2, Tamil-English S5 |
| Background noise | S1 with the speaker noise, Noisy shop mode in S6 |
| Tool calling, multi-step | Activity log in every scene |
| Decisions, suggestions | S1 substitute, usual items, short stock |
| Ambiguous / incomplete input | S1 #1 and #3, S5 #3 |
| Duplicate / unusual / out-of-policy | S4 #3, #7, #6 |
| Human in the loop | S2 approve, S3 reject, S4 discount |
| Read-back, undo, correct | S1 #10–13, S3 #6–8 |
| Real backend action | Order ids, placed card, `/ops` timeline |
| Visible latency plus actions | Latency badge, activity log |
| Measurable value | Metrics card |

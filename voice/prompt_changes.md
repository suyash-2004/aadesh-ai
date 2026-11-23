# Prompt changes

| Date | Change | Why |
|---|---|---|
| 21 Nov | Added pack_hint, NOT_WHOLE_BOXES, start_order flags, "confirm the line in a few words", unit words, ok=false handling | Match the real tool results from the DMS |
| 21 Nov | Never more than one pack per spoken item; ask when no unit spoken (+ ASK_REP_FIRST guard in code) | Voice test: ambiguous "Parle-G" added all 3 packs |
| 21 Nov | Issue-to-speech lines, [system event] handling, undo step; rejection event text itself says "offer smaller order or COD" | Phase 5; reject scenario read the note but offered nothing |
| 21 Nov | Before read-back, name any unresolved item; mention offers in the read-back | Scripted order: rep said "bas" while Lux pack was still unanswered and the line was silently dropped; Parle-G free box never mentioned |
| 22 Nov | Tamil-English mirroring rule with Tamil cue words; Tamil units and numbers; irregular Hindi numbers; repeat unclear numbers as digits | Phase 7 audio test: rep spoke Tamil-English, agent replied in Hinglish |
| 23 Nov | Step 3: stock warning only when set_line says short/out (search no longer labels "short" under 10 boxes) | Voice order: rep asked 4 box Surf 4kg with 4 left; agent said "sirf 4 hai" and offered Ariel |
| 23 Nov | NOT_WHOLE_BOXES speech line; never speak error codes | Voice order: "2 packet Kurkure" refused, agent read the code out and the UI showed it red |
| 23 Nov | Language: follow the last rep message, Hinglish default with its own example opener, no Tamil words for Hinglish reps | Text tests: agent opened "Sari ji" to a Hinglish rep twice (copied the only example) |

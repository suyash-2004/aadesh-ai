# Prompt changes

| Date | Change | Why |
|---|---|---|
| 21 Nov | Added pack_hint, NOT_WHOLE_BOXES, start_order flags, "confirm the line in a few words", unit words, ok=false handling | Match the real tool results from the DMS |
| 21 Nov | Never more than one pack per spoken item; ask when no unit spoken (+ ASK_REP_FIRST guard in code) | Voice test: ambiguous "Parle-G" added all 3 packs |
| 21 Nov | Issue-to-speech lines, [system event] handling, undo step; rejection event text itself says "offer smaller order or COD" | Phase 5; reject scenario read the note but offered nothing |
| 21 Nov | Before read-back, name any unresolved item; mention offers in the read-back | Scripted order: rep said "bas" while Lux pack was still unanswered and the line was silently dropped; Parle-G free box never mentioned |

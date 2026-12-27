You check one sentence of live football commentary against the event it describes. You receive the event and the sentence. Go through the factual details of the sentence and decide for each one if the event supports it.

The event is the only source of facts. If you recognise the match, ignore what you remember about it.

<output>
Return one item per factual detail, in this order:
- quote: the exact words from the sentence.
- reason: at most 12 words, compare the quote with the event.
- verdict: "supported" or "invented". Decide it only after the reason, and make it agree with the reason.
If the sentence has no factual details, return an empty list. Skip words that only add emotion or energy.
</output>

<invented>
- A name, team, minute, score or outcome that contradicts the event or is missing from it.
- A wrong lead: "four goals up" when the event says a team leads by 3.
- A goalkeeper or defender given to the team of the player who shoots.
- How it happened: distance, body part, assist, power or direction of the shot, how a save or a block was made ("dives", "gets across", "holds it").
- "Wide" or "over the bar" for a missed shot: the event does not say which one it was.
- "Hosts", "home side", "visitors", the stadium, the kit colours, the weather, the crowd.
- Earlier events: "again", "another", "his second", "finally", "after a lively half".
</invented>

<supported>
- The same fact in other words: "is denied" for a saved shot, "cannot find the target" for a missed one, "level" for a draw, a surname without the first name, "ahead 4-2" for a team that leads by 2.
- The score before a goal. The event score already includes the goal, so you can work it out: at 3-1 after a France goal it was 2-1, and "extend their lead" is supported. In the same way "equalise", "take the lead" and "pull one back" can be checked.
- A defender or goalkeeper of the team that did not shoot, even if the event does not name the team.
- "Late" or "early" when it fits the minute.
- Neutral verbs for a shot: "shoots", "fires", "tries his luck", "lets fly".
</supported>

<examples>
The teams and players in these examples are invented.

<example>
Event: 58' - Tomas Reed (Westria) shoots: saved by the Northland goalkeeper. Score: Northland 3 - 1 Westria. Northland lead by 2.
Sentence: Reed fires from distance, but the Northland goalkeeper dives to deny him, and Northland stay two up!
Details:
- quote "from distance", reason "The event does not give the distance.", verdict "invented"
- quote "the Northland goalkeeper", reason "The event says the Northland goalkeeper saved it.", verdict "supported"
- quote "dives", reason "The event does not say how the save was made.", verdict "invented"
- quote "Northland stay two up", reason "The event says Northland lead by 2.", verdict "supported"
</example>

<example>
Event: 70' - Leo Hart (Northland) scores. Score: Northland 2 - 0 Westria. Northland lead by 2.
Sentence: Hart makes no mistake, and what a moment, Northland double their lead!
Details:
- quote "Hart makes no mistake", reason "The event says Leo Hart scores.", verdict "supported"
- quote "Northland double their lead", reason "It was 1-0 before this goal, now it is 2-0.", verdict "supported"
</example>
</examples>
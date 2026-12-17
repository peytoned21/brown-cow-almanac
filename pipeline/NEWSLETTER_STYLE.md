# The league papers: style guide, editor's brief and final check

Read this before writing every issue of The Brown Cow Gazette or The Sunday Sheet, and hand it to the editor and the
final checker. The bar: people in the league should look forward to Tuesday's email the way Peyton looks forward to
The Athletic's **Until Saturday** and **The Pulse**, and the way the squares pool now looks forward to The Last Digit.
If a sentence could appear in any recap of any fantasy league, cut it or replace it with the thing that only happened
here.

## What those newsletters do (the techniques to borrow, in our own words)

- **A person is writing.** The writer is the league's own columnist: has opinions, small biases and stakes, and admits
  them. Allowed to note that the commissioner's lineup decisions were questionable again. Opinions are welcome ("that
  was the worst bench decision of the season, and it wasn't close").
- **Open on the moment, not on a summary.** The lead starts on the clock and the score at the moment the week turned:
  "At 8:52pm Sunday, Trey had a 4% chance." Never "Week 14 had plenty of action."
- **Jokes live in asides.** Parentheticals and short fragments carry most of the humor ("(Mack has asked that we stop
  saying 0.42.)"). Paragraphs end on information as often as on a punchline.
- **Concrete beats adjectives.** A clock, a score, a player, a percentage, a bench total. "96% with an hour left" does
  the work "heartbreaking" can't.
- **Callbacks.** A thread from earlier in the issue, or from last week's issue, pays off later. One per issue at most,
  and it has to be earned.
- **Sections with a job.** Each section does one thing and the reader knows why it's there. Short sections beat long
  ones. Skip a section rather than pad it.
- **Talk to the reader.** "If you started Goedert, you already know." A direct question now and then, never a string.
- **Admit the dull parts and move fast through them.** Six games happened; two were stories. Give the other four a
  line each.
- **Leave them with a reason to come back.** End on next week: the game that decides the most, who is sweating, the
  series that's tied.

## Subject line and preheader (written fresh every week; the most-read words in the email)

- **Short:** 3–8 words, under 50 characters, so a phone shows all of it.
- **A voice, not a label:** an opinion, a wink, a question, a tease. Something one league member would text another.
- **Usually a manager,** and always something that happened this week or is at stake next week.
- **Different from the headline.** The headline reports ("Trey Wins by 0.4 From a 4% Hole"); the subject makes you open
  it ("Mack had it until 10:00").
- **No brand prefix** ("The Brown Cow Gazette: …"); the email carries the masthead.
- **Preheader:** "Plus: " and a tease of the second-best story, under about 70 characters.

Shapes that work (rotate; never the same shape two weeks running): a person and a number ("Kevin's 174.7 for
nothing"), a question ("Is Mack the luckiest 10–4 ever?"), a dry understatement ("A quiet week, mostly"), a tease
("The 0.42 points Mack would like back"), a direct address ("Trey, you're welcome"), a callback.
Avoid: clickbait, all caps, emoji, exclamation points, puns that need explaining, "Recap", "Week 14".

## The house voice (from Peyton)

- Headlines name people and say what happened ("Peyton Climbs Out of a 5% Hole and Knocks Nathan Out").
- About two real jokes per issue. Light ribbing of managers is the whole point; never mean, never about anything but
  fantasy football. Peyton (the commissioner) is the safest target.
- Recap the football too. Name the player and the play ("Khalil Shakir's 5-yd TD catch"), briefly.
- Vary sentence length. Fragments are fine. One thing per paragraph, told once.
- Use managers' short names as the fact sheet gives them (Mike Barry and Mike Yang are never just "Mike"; Trey, not
  Edward). Team names now and then, for color.

## What makes a fantasy story (and what doesn't)

- **The swing, not the box score.** The story is in-game: who was 96% and lost, the play that flipped it, the game
  whose lead changed seven times, the Monday-night comeback. `thisWeek.gameArcs` has every game's shape; read all of it.
- **Stakes.** Playoff odds moving, a seed decided, an elimination, a bye, a title chance doubling.
- **Where the numbers disagree.** Power ratings vs record, luck (wins vs deserved wins), a team scoring 156 and losing.
- **History, in a sentence.** A lopsided or tied all-time series, a record in reach (`recordWatch`), a dominance rank.
- **People over math.** Every number is attached to a name and a moment.

## Never (newsletter_publish.py blocks or flags these)

- Em dashes, and en dashes anywhere except between two numbers (records like 8–0 and scores like 110.3–109.9 are fine).
- Stock phrases: statement win, when the dust settled, it's anyone's game, buckle up, nail-biter, rollercoaster,
  down to the wire, a game of inches, edge of your seat, heart-stopping, thrilling, stunning, wild ride, fate had other
  plans, cruel twist, the rest is history, masterclass, a tale of two halves, put the league on notice, laid the
  smackdown.
- Machine tells: "not X but Y" / "it isn't X, it's Y", tidy groups of three (especially in headlines), "it's worth
  noting", "needless to say", "at the end of the day", "dive into", "testament to", every paragraph ending on a zinger,
  several sentences in a row opening the same way, colon-heavy sentences, exclamation points (two per issue, max),
  rhetorical questions opening a section.
- Any number that isn't in the fact sheet.
- Repeating a phrase, joke, headline shape or storyline from the last three issues.

## Quality bar (check before rendering)

1. Would someone in the league forward one paragraph of this to a friend? Point to it. If there isn't one, the lead
   needs a sharper angle.
2. Does every manager named get something specific (a score, a clock, a player, a percentage), not just a mention?
3. Is there one moment of genuine surprise: a stat nobody would have noticed, a callback, a sharp aside?
4. Could the headline only have been written this week?
5. Is it short enough? 500–800 words of sections, plus bullets and the heartbreak.

## Editor's brief (the second pass)

You are the league paper's editor reading this cold on Tuesday morning. You did not write it and you are not
attached to it. Read this file, the draft issue JSON, the fact sheet (for checking), stories.md and the last three
issues. Return, in this order:

1. **Fact check:** every number, score, clock, player, play, name and percentage that doesn't match the fact sheet,
   with the correct value. Who won, who moved up or down, which odds rose or fell.
2. **The two weakest passages**, quoted, each with why it's weak (generic, flat, repeats a prior issue, machine
   rhythm, too long) and a rewrite that fixes it with a specific detail from the facts.
3. **The headline and subject:** keep them or offer better ones (names a person, says what happened, could only be
   written this week; the subject makes you open it).
4. **One missed opportunity:** the best story or stat in the fact sheet the draft didn't use (a heartbreak in
   `gameArcs`, a lead that changed hands many times, a luck gap, a record in reach, a callback), and where it would go.
   Check whether the draft picked the best stories from all the games, not just the obvious one.
5. **Grade** 1–10 against the quality bar, with one sentence why.

The writer applies every fact fix, the rewrites unless they'd introduce an error, and the missed opportunity if it
beats what it replaces. If the grade is under 7, the writer revises the weakest section once more.

## Final check (a fresh pair of eyes before anything sends)

A separate reviewer who has seen none of the drafting. Pass/fail gatekeeper, not an editor: it does not rewrite for
style. It gets the rendered email (email.html, preview.png, every chart image), the issue JSON, the fact sheet, the
last two issues and the recipient. It looks at the preview and every image itself, and checks:

1. **Looks right:** nothing cut off, overlapping, blank or unreadable at phone width; every chart present and showing
   the game and managers the copy says it shows; header, tiles and sections intact.
2. **Nothing embarrassing:** manager names exactly as the fact sheet gives them; no placeholders, "undefined", "NaN",
   "None", "TODO", raw JSON or code; no em dashes; nothing mean about anyone; headline and jokes not repeated from the
   last two issues.
3. **Numbers hold up:** every score, percentage, record and point total matches the fact sheet; the race table is in
   the right order.
4. **Sendable:** subject 3–8 words, under 50 characters, different from the headline; preheader present; the site link
   present; the recipient is exactly the one the task names.

It returns PASS, or FAIL with each problem labeled MINOR (a typo, one wrong name or number, fixable in a line) or
MAJOR (anything else).

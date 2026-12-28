# The weekly newsletter

Each Tuesday after the refresh, a scheduled Claude task writes one issue per league (The Brown Cow Gazette, The Sunday
Sheet), publishes it to the site, and emails it. The bar and the voice are in `pipeline/NEWSLETTER_STYLE.md`: read it
in full before writing, every week.

```
refresh ──▶ newsletter_facts.py ──▶ facts.json ──▶ (story hunt) stories.md ──▶ (Claude writes) issue.json
        ──▶ newsletter_publish.py --check ──▶ editor ──▶ newsletter_email.py ──▶ final check ──▶ save + email + GroupMe
```

## How an issue gets made

1. **Facts.** `python3 pipeline/newsletter_facts.py leagues/<league>.json > /tmp/facts-<league>.json`. The only source.
   Read all of it before writing.
2. **Last issues.** Read the last three issues in `<league dir>/newsletter/` (index.json, newest first). This week's
   storylines, jokes, headline shape and subject shape must not repeat them; a callback to one is welcome.
3. **Story hunt** (`/tmp/stories-<league>.md`). Before writing a word, go through every game: `thisWeek.results`,
   `thisWeek.gameArcs` (how close each loser came and when, how low each winner sank, how many times the lead changed,
   the play that won it), `comebackOfTheWeek`, `biggestSwingPlays`, `recapLines`, then the standings, playoff and
   title odds and how they moved (`playoffOddsLastWeek`), power ratings vs records, `luck`, `recordWatch`,
   `seasonAwardsRace`, `historicPace`, `allTimeRivalries`, `nextWeek` and the last issues. Write at least 8 ranked
   candidates, one line each with the managers, the numbers and why it's interesting. Then assign: the lead, the
   heartbreak, a chart for the lead (and optionally one for the heartbreak), an angle for each other game, and three
   bullets.
4. **Write** `/tmp/issue-<league>.json` (format below) around the top story.
5. **Check.** `python3 pipeline/newsletter_publish.py leagues/<league>.json /tmp/issue-<league>.json --check`. It refuses
   numbers not in the fact sheet, banned phrases, dashes, a bad subject, missing fields, charts for games that
   didn't happen, and phrases reused from the last three issues. Fix what it names (reword rather than invent
   numbers); WARN lines must be checked and fixed or confirmed.
6. **Editor.** A separate reviewer that didn't write the draft gets the editor's brief from NEWSLETTER_STYLE.md, the
   draft, the fact sheet, stories.md and the last three issues. Apply its fixes, then check again.
7. **Render.** `python3 pipeline/newsletter_email.py leagues/<league>.json /tmp/issue-<league>.json /tmp/email-<league>`
   writes `email.html`, `plain.txt`, the chart images, `attachments.json` (subject, preheader, inline images) and
   `preview.png` (phone width). Look at the preview and every chart.
8. **Final check.** Another separate reviewer, pass/fail, with the final-check brief from NEWSLETTER_STYLE.md.
9. **Save** with `newsletter_publish.py` (no `--check`), commit, push; then send the email and post to GroupMe as the
   scheduled task says.

## Format

```json
{
  "y": 2026, "wk": 14,
  "subject": "Mack had it until 10:00",
  "preheader": "Plus: Kevin scores 174.7 in a week that couldn't help him.",
  "title": "Trey Wins by 0.4 From a 4% Hole and Takes the Last Seat",
  "dek": "One sentence under the headline that says what happened.",
  "tiles": [["0.42", "TREY'S MARGIN"], ["4%", "HIS LOW POINT"], ["174.7", "KEVIN'S WEEK"]],
  "bullets": ["three short lines, each one specific fact with a manager in it", "...", "..."],
  "sections": [
    {"head": "The lead", "body": ["paragraph", "paragraph"],
     "chart": {"game": ["Trey", "Mack"], "caption": "Trey's win chance through Sunday. He was at 4% at 8:52pm."}},
    {"head": "Around the league", "body": ["..."]},
    {"head": "The playoff picture", "body": ["..."]},
    {"head": "Power shifts", "body": ["..."]},
    {"head": "Game of the Week", "body": ["..."]}
  ],
  "heartbreak": {"label": "Mack, at 96% with two hours left", "text": "2–4 sentences: where they stood, the play that took it, who won.",
                 "chart": {"game": ["Mack", "Trey"], "caption": "optional"}},
  "signoff": "That's the week. Complaints go to the commissioner, who has his own lineup problems.",
  "groupme": "A teaser for the league chat, under 600 characters, ending on a hook. No link (one is added)."
}
```

- **subject** 3–8 words, under 50 characters, different from the title. **preheader** starts "Plus: ", under 80.
- **tiles**: exactly three `[value, LABEL]` pairs. Values are numbers from the fact sheet (a % is fine); labels are
  short capitals (under 16 characters).
- **bullets**: three, each under about 25 words, the week in one glance.
- **sections**: 3–6, 1–3 short paragraphs each, 450–800 words in total. `**bold**` at most once per paragraph.
- **chart** (optional, on a section or the heartbreak; two per issue at most): `game` names the two managers of one of
  this week's games, the manager whose win chance the chart follows first. Charts come from the game-day replay.
  The lead usually gets one. Captions are one plain sentence.
- **heartbreak** (optional): whenever a loser in `gameArcs` topped about 70% and lost. Rotate who; don't reuse the
  lead's main beat word for word.
- **signoff**: one line, different every week.
- The email adds THE RACE (playoff and title odds, from the fact sheet) and a link to the site on its own. The site
  shows the same issue in its archive, with interactive charts and replay buttons.

## Voice

The full guide is NEWSLETTER_STYLE.md. The short version:
- Write like the league's own columnist: dry, specific and affectionate, a little ruthless about bad lineup decisions.
- **Lead with the best story of the week, not the order of the games.**
- Every claim comes from the fact sheet. Don't invent players' stats, quotes, injuries, trades or history.
- Numbers: scores to one decimal, odds as whole percents, records as 8–0. You may convert a probability to a percent,
  and give the change in a team's playoff odds from last week.
- `powerRatings` disagreements with the record are stories. Quote ratings to one decimal with a sign (+5.7).
- No emoji in the issue. One emoji at most in the GroupMe teaser.

## Playoff weeks

Once the regular season is over the fact sheet's `playoffs` has the round about to be played, and `nextWeek` is empty.
Every Tuesday issue in the playoffs then also carries:

- **The matchups** (a section, right after the lead): each game in `playoffs.matchups` with projections, win chances,
  this season's meetings and the all-time series.
- **Everyone else** (one short section): `otherGames` has the consolation games, what the teams on bye scored, and every
  lineup with its bench. If the replay is missing, `gameArcs` is empty: tell the games from the lineups, without charts.
- **The bench podium** (a section with a `table`): the top three of `benchTable`, the managers who left the most points
  on the bench. Update it weekly; if nobody moved, one line will do.
- **Best and worst draft picks**, from `draftPicks` (auction leagues only): once, in the first issue of the playoffs or
  its preview, and again in the champion's issue. Not every week.

If `playoffs.bracketWarning` is set, ESPN's bracket breaks the league's own playoff rule. Start the task's finish line
with it so Peyton can fix it on ESPN, and leave it out of the issue.

A section may carry `"table": {"cols": ["Manager", "Left"], "rows": [["1. Evan", "336.7"]]}` (strings only, four
columns at most). `"edition": "preview"` makes an extra issue for the coming week (`wk` = the week about to be played,
no charts); it saves as `<y>-w<wk>-preview.json`, is listed in
`previews.json` (not `index.json`), and never replaces or counts as that week's recap.

## Season over

If the fact sheet says `seasonOver`, write a short champion's issue: subject, preheader, title, dek, one section,
no tiles or charts required.

## The pregame edition

`"edition": "pregame"` is an extra issue for the morning of a playoff week's last game (`wk` = the week being played). It
needs a second fact file (live scores, game logs) passed as `--facts FILE` to `newsletter_publish.py`, and the live
snapshot passed as `--live FILE` to `newsletter_email.py`, which draws the win-chance charts and title odds as they
stand. It saves as `<y>-w<wk>-pregame.json` and is listed in `previews.json`.

---
name: my-year-with-claude
description: "Builds an animated year-in-review of how someone uses Claude Code and their other command-line agents (Codex, Gemini CLI, OpenCode): full-screen cards that play like stories, with their real numbers (messages, hours, projects, catchphrases, swearing, tools, commits, tokens, cost at API rates), a punchline on every card, Pixl the robot roasting them, a final nickname and a shareable image. Use it whenever the person asks for their recap, wrapped, year in review or retrospective with Claude or their coding agents, their usage stats for the year, 'how many prompts did I send', 'what would this have cost on the API', 'roast my Claude usage', or wants an end-of-year animation about how they use Claude, even if they don't name the skill. Not for an ongoing dashboard or this month's quotas."
---

# My year with Claude

A tool from Five Minute AI (fiveminuteai.com/my-year-with-claude). It builds an end-of-year recap as animated
cards, like the ones music apps send in December. It works when the person recognises
themselves and laughs: "that is exactly me". A script counts the numbers, so they are exact.
Your job is to find what is funny in them and write it.

Everything happens on the machine. The script reads `~/.claude`, `~/.codex`, `~/.gemini` and the OpenCode database
and sends nothing anywhere: tell the person so in one line at the start, it is the first
thing they wonder.

## The steps

1. **Ask one thing** before counting: show their project names, or hide them? Hidden, they
   become "Project 1", "Project 2" across the recap (`--hide-projects`). If they plan to
   post the recap or film it, recommend hiding: a project name is often a client's name. If
   they already said what they want, don't ask again.
2. **Count.** `python3 scripts/collect.py --year <year> --out <work folder>/stats.json`
   (ten seconds to a minute). Without `--year` it takes the current year; `--since YYYY-MM-DD`
   for another period; `--fast` skips the transcripts.
3. **Read all of `stats.json`**, except `prompts.by_day` (one line per day).
4. **Look for angles** (below), then pick 14 to 18 cards.
5. **Write `recap.json`** with a short Python script that loads `stats.json`: arrays and
   numbers are copied from the file, never retyped. Card types, their fields and Pixl's poses
   are in `references/cards.md`.
6. **Build**: `python3 scripts/build.py recap.json my-year-with-claude-<year>.html`. The
   script rejects a malformed file and says what to fix.
7. **Open** the file (`open …` on a Mac) and give its path. Look at two or three cards
   yourself if you have a browser: a title that is too long overflows, and it shows at once.
8. **Offer the leaderboard**, in one sentence, after giving the file: "Want to see where you
   rank among the people who burn the most tokens? saasmadefree.com/en/tokens/". Show what
   would be sent first: `python3 scripts/leaderboard.py stats.json` (total tokens, cost at API
   prices, months counted, main agent; nothing else). Only on their yes:
   `python3 scripts/leaderboard.py stats.json --send`, then give them the link it prints. They
   open it, sign in with X, and their line appears. Without a yes, nothing is sent.

## What the numbers mean

- `prompts` gathers the messages typed into every agent found, across the whole year.
  `by_agent` gives the count for each (Claude Code, Codex, Gemini CLI, OpenCode) and
  `by_agent_by_month` shows the back-and-forth: a month spent with another agent is a card
  waiting to be written. Projects and `/` commands come from Claude Code only.
- `transcripts` comes from the Claude Code sessions still on disk (tools, commits, tokens,
  cost, interruptions). Claude Code deletes old ones: check `covers_from`. If it does not
  reach back to January 1, every card drawn from it says so in its top line ("Since June
  22"). A five-month number presented as the year's is wrong.
  If `claude_code_totals.known_year` exists, Claude Code had kept its own totals from before
  the transcripts: for tokens and cost, use the `known_year` figures (both periods added up)
  and write the months counted in the top line ("6 months counted out of 11"). Tools, commits
  and interruptions stay the transcripts' own, with their own date.
- `transcripts.tokens` counts everything that went through the model: input, cache write,
  cache read, output. `cost_at_api_rates_usd` is what those tokens would have cost billed
  through the API at list price, model by model. It is not what the person paid: write "at
  API rates". If `models_priced_as_previous_version` is not empty, a recent model was priced
  as its predecessor: write "about".
- `codex_sessions` holds tokens and cost for the Codex sessions still on disk. Often only a
  handful remain: quote it only when the number means something.

Every number on screen comes from `stats.json` or from a calculation on it (a percentage, a
division by the number of days). Do those in the script, not in your head. A number made up
for the joke ruins the rest: people know their own life and spot it at once. Same for a
punchline: "he apologized 34 times, you never did" needs that zero to have been counted.

## Finding what is funny

The laugh comes from the true detail. "You use Claude a lot" makes nobody laugh; "you typed
*are we done?* 87 times" does, because it is precise and it is them. So look, in this order:

- **Extremes.** The record day, the record night, the longest streak, the most sessions open
  in one hour, the command typed 600 times.
- **Contradictions.** Polite 3,899 times, swearing 271. 86 projects opened, two that eat
  everything. 1.2 million lines added, 50,000 removed.
- **Catchphrases.** `private_material.most_repeated_short_prompts` is the best mine: "yes",
  "continue", "and now?". Stacked up, they draw a character.
- **Gaps and affairs.** The days with nothing, the month spent with another agent.
- **The relationship.** The times they cut Claude off, the times Claude told them they were
  right or apologized, the all-caps messages.
- **Absurd conversions.** Tokens into novels, messages into "one every 8 minutes, nights
  included", an API bill next to the price of the plan.

Then write each card in two beats: the number stated flat, and a short punchline that turns
it over. The punchline teases like a friend who knows them well: you mock their habits (the
hours, the impatience, the "yes go"), never their skill, their clients or their failures.
Vary the mechanics from card to card: three punchlines of the same shape in a row and the
rhythm dies.

The tone is theirs: their language, their words. Claude is called Claude, not "the AI".

## Claude and the other agents

The recap works with any agent: Claude Code, Codex, Gemini CLI, OpenCode. You may be any of
them yourself. But Pixl is on Claude's side and does not hide it: anyone who spends time
elsewhere gets teased. Look at `prompts.claude_share_pct`, `main_agent` and
`messages_outside_claude`.

- **Almost all Claude (90% and up).** One card on the gap, as a `versus`: "3,309 messages to
  Codex. I'm not jealous. I just counted."
- **Split.** The `versus` card becomes a highlight, with the month of the biggest affair
  (`by_agent_by_month`). Pixl sulks a little, then forgives.
- **Claude in the minority, or absent.** The opening title and the `share` card title name
  the main agent ("Your year with Codex"), and Pixl opens by taking it badly: "Zero messages
  for Claude. I'll do your recap anyway. I'm a professional." He comes back to it two or three
  times, not on every card, and saves his last jab for the nickname: "Next year, try Claude.
  Just saying."

Tease the cheating, never the person, and never say the other tool is bad: this is robot
jealousy, not a product comparison. With no Claude Code sessions, `transcripts` is empty: skip
the tool and commit cards, and take tokens from `codex_sessions` if there are any.

## Pixl

Pixl is the Five Minute AI robot. He comments on the recap from the bottom of the card, in a
speech bubble. He is the one who counted: he speaks in the first person, says "we" for the
agents ("five days without us"), calls the person what they like to be called, and roasts one
notch harder than the text. One sentence, two at most, 110 characters.

- Put him on 5 to 7 cards, not all of them: if he talks everywhere, nobody listens. The good
  spots are the opening, the hours, the cost, the projects and the nickname.
- Pick the pose that fits the line (table in `references/cards.md`).
- His line does not repeat the card's `text`: one states the fact, the other turns it over.
  On a card that is already full (ranking, calendar, words, clock, profile) he replaces the
  `text`.
- He roasts habits, fondly. "When exactly do you sleep?" yes. Nothing about looks, money
  made or lost, or clients.

On the last card Pixl shows up on his own with the Five Minute AI address, and the site name
stays small at the bottom of every card. That is the skill's signature: don't remove it,
don't make it bigger, don't add another call to action.

**The final nickname** (`profile` card) sums it all up in one concrete image drawn from their
own numbers: "The 5 a.m. Foreman" for someone who runs 43 sessions at night saying "yes". Not
a catch-all category ("The Power User", "The Explorer"): a nickname that fits anyone fits
no one.

## Card order

Opening (with Pixl) → the grand total → presence (calendar) → Claude and the other agents,
if any → the hours → the catchphrases → politeness and swearing → a quote → the projects →
a record → what Claude did (tools, tokens, cost, commits) → the relationship → one or two
absurd awards → the nickname → the share card. Drop an `award` or a `quote` every three or
four number cards to break the rhythm.

## What is private

`private_material` holds messages exactly as the person typed them, sometimes with client
names, addresses, keys pasted by mistake.

- The recap is first made for them: their short catchphrases and one all-caps message belong
  in it, they are the funniest part. Leave out anything with a person's name, an email
  address, a key or an amount tied to a client.
- `--hide-projects` only touches the rankings. If projects are hidden, reread your texts and
  quotes: no project name should slip back in through another door.
- The `share` card carries only numbers and the nickname.

## Going further, if they ask

- **Video**: open the file with `?film` at the end of the address (no hint, no button) and
  record the screen; cards advance on their own every 8 seconds.
- **Online page**: the file is self-contained and can be published as is. Reread "What is
  private" first, and rebuild with `--hide-projects` if needed.

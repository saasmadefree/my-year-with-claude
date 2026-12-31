---
name: my-year-with-claude
description: "Builds an animated year-in-review of how someone uses Claude Code and their other command-line agents (Codex, Gemini CLI, OpenCode): full-screen cards that play like stories, with their real numbers (messages, hours, projects, catchphrases, swearing, tools, commits, tokens, cost at API rates), a quiz, a race between agents, a bingo, a four-letter type, a punchline on every card, Pixl the robot roasting them, a final nickname and a shareable image. Use it whenever the person asks for their recap, wrapped, year in review or retrospective with Claude or their coding agents, their usage stats for the year, 'how many prompts did I send', 'what would this have cost on the API', 'roast my Claude usage', or wants an end-of-year animation about how they use Claude, even if they don't name the skill. Not for an ongoing dashboard or this month's quotas."
---

# My year with Claude

A tool from Five Minute AI (fiveminuteai.com/my-year-with-claude). It builds an end-of-year recap as animated
cards, like the ones music apps send in December. It works when the person recognises
themselves and laughs: "that is exactly me". A script counts the numbers, so they are exact.
Your job is to find what is funny in them and write it.

The script counts locally across Claude Code, Codex, Gemini CLI and OpenCode histories.
Explain that a remote agent can send the statistics it reads to its provider. Project names are always hidden.

## The steps

1. Ask for permission to count and use the aggregates with the configured model.
2. **Count.** `python3 scripts/collect.py --year <year> --out <work folder>/stats.json`
   (ten seconds to a minute). Without `--year` it takes the current year; `--since YYYY-MM-DD`
   for another period; `--fast` skips the transcripts.
3. **Read all of `stats.json`**, except `prompts.by_day` (one line per day).
4. **Look for angles** (below), then pick 12 to 14 cards. 15 at most: the script rejects more.
5. **Write `recap.json`**: the card types, the titles and the jokes. The computed cards
   (calendar, clock, alibis, seismograph, words, race, tower, bill, arcade, bingo, profile,
   share) fill themselves from `stats.json`. Types, fields, a template to copy and Pixl's poses
   are in `references/cards.md`.
6. **Build**: `python3 scripts/build.py recap.json stats.json my-year-with-claude-<year>.html`.
   The script rejects a malformed file and says what to fix. "Nothing in stats.json"
   means this person has no such data: drop the card.
7. **Open** the file (`open …` on a Mac) and give its path. Look at two or three cards
   yourself if you have a browser: a title that is too long overflows, and it shows at once.
8. **Offer the leaderboards**, in one sentence, after giving the file: "Want to see your rank? The
   "My rank" button on the last card opens seven boards: tokens, messages, days in a row,
   all-nighters, "still broken", bingo and GitHub." The page shows their numbers and publishes
   nothing before they click and sign in with X. If they would rather see what the link holds
   first: `python3 scripts/leaderboard.py stats.json`. Do not open it for them. For GitHub, they
   type their username on the page after signing in: their GitHub profile has to show their X
   account (Settings → Public profile → Social accounts).

## What the numbers mean

- `prompts` gathers the messages typed into every agent found, across the whole year.
  `by_agent` gives the count for each (Claude Code, Codex, Gemini CLI, OpenCode) and
  `by_agent_by_month` shows the back-and-forth: a month spent with another agent is a card
  waiting to be written. Projects are numbered.
- `tokens_all_agents` is **the** token total: Claude Code, Codex, Gemini CLI and OpenCode
  together, with the cost and the height of the pile if you printed it all.
  `claude_code_months_counted` says how many months Claude Code kept on disk; if some are
  missing, the real total is higher.
- `transcripts` comes from the Claude Code sessions still on disk (tools, commits, hours
  worked, interruptions). Claude Code deletes old ones: check `covers_from`. If it does not
  reach back to January 1, every card drawn from it says so in its top line ("Since June 22").
  That is the case of the `arcade` card.
- Costs are what those tokens would have cost billed through the API at list price. The person
  paid for their plan, not that: write "at API prices". If `guessed_prices` is true, one model has
  no known price yet: write "about".
- `codex_sessions.to_do`, when filled, says that compressed sessions could not be read, and how
  to fix it. Offer the fix before going on: the gap can be huge.
- `prompts.short_replies` counts families of very short messages, not sentences: `green_light`
  (yes, ok, go), `keep_going` (continue), `are_we_there_yet` (done?, so?), `commit`, `stop`, `huh`
  (what?), `thanks` (thanks, and nothing else).
- `prompts.alibis` gives the messages sent on Christmas, Easter, Valentine's night…
  `annoyance_pct_by_hour` is the share of angry messages (swearing, all caps, "still broken",
  "!!") hour by hour. `all_nighters`, `record_burst`, `longest_day` and `top_builtin_commands`
  are good places to look for jokes.
- `prompts.type` (four letters: Night or Day, Brief or Wordy, Faithful or Cheater, Polite or
  Rough) and `bingo` follow the same rules for everyone, so people can compare. Leave them as is.

Every number on screen comes from `stats.json` or from a calculation on it (a percentage, a
division by the number of days). Do those with Python, not in your head. A number made up
for the joke ruins the rest: people know their own life and spot it at once. Same for a
punchline: "he apologized 34 times, you never did" needs that zero to have been counted.

## Finding what is funny

The laugh comes from the true detail. "You use Claude a lot" makes nobody laugh; "you typed
*are we done?* 87 times" does, because it is precise and it is them. So look, in this order:

- **Extremes.** The record day, the record night, the longest streak, the most sessions open
  in one hour, the number of very short messages.
- **Contradictions.** Polite 3,899 times, swearing 271. 86 projects opened, two that eat
  everything. 1.2 million lines added, 50,000 removed.
- **Gaps and affairs.** The days with nothing, the month spent with another agent.
- **The relationship.** The times they cut Claude off, the times Claude told them they were
  right or apologized, the all-caps messages.
- **Absurd conversions.** Tokens into a pile of paper, messages into "one every 8 minutes,
  nights included", 31 hours of work a day for Claude.
- **The zeros and the ones.** "Thanks" on its own, once in a year: often the funniest of all.

Pick **one detail and make it a running gag**: a habit ("done yet?", Christmas, 4 a.m.) planted
early, called back in the middle, and back again in the nickname or in Pixl's last line. That is
what makes it a show instead of a list of numbers.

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

- **Several agents.** The `race` card runs them month by month. If another one passes Claude, it
  stops and stamps "Cheating detected" by itself. Aim the punchline at that month: "In September,
  Codex took the lead. We don't ask questions."
- **One agent only.** No `race` card: one line about their loyalty elsewhere is enough.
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
  spots are the opening, the quiz, the hours, the bill and the nickname.
- Pick the pose that fits the line (table in `references/cards.md`).
- His line does not repeat the card's `text`: one states the fact, the other turns it over.
  On a card that is already full (ranking, calendar, words, clock, seismograph, bill, profile) he
  replaces the `text`. On `alibis`, `race`, `tower`, `arcade` and `bingo` there is no room for
  him: the punchline goes in `text`.
- He roasts habits, fondly. "When exactly do you sleep?" yes. Nothing about looks, money
  made or lost, or clients.

The page places the Five Minute AI address itself: tiny on the bingo and the nickname (the two
cards people screenshot), in plain sight on the last card and on the image. Don't add it anywhere
else, don't remove it.

**The final nickname** (`profile` card) sums it all up in one concrete image drawn from their
own numbers: "The 5 a.m. Foreman" for someone who runs 43 sessions at night saying "yes". Not
a catch-all category ("The Power User", "The Explorer"): a nickname that fits anyone fits
no one.

## Card order

`title` (Pixl searches the disk) → `quiz` → `calendar` → `alibis` → `clock` → `seismograph` →
`words` → `race` → `tower` → `bill` → `arcade` → `bingo` → `profile` → `share`.

This order works, but it is not an obligation: drop a card whose numbers say nothing, and swap in
a `versus`, an `award` or a `ranking` of the projects when the angle is better. The quiz number
must not show up anywhere before the quiz, least of all in the opening log. For the quiz, take the
number they underestimate most, with two believable wrong answers.

## What is private

Use only the aggregates from this run. Never read histories directly or reuse an old stats file. Do not invent quotes.
If the person requests quotes, get explicit consent before adding `--quotes quotes.json` in a private directory. Only allowlisted generic phrases are saved. Have them review it themselves and paste only approved phrases into the chat. Never read this file or embed it in the HTML. Publishing and leaderboard submission require separate consent.

## Going further, if they ask

- **Video**: open the file with `?film` at the end of the address (no hint, no button) and
  record the screen; cards advance on their own.
- **Online page**: the file is self-contained and can be published as is. Reread "What is
  private" first, and rebuild with `--hide-projects` if needed.

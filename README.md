# My year with Claude

A Claude Code skill that turns a year of coding-agent use into an animated recap, story by story:
your messages, your hours, your projects, the replies you type a thousand times, the tokens Claude
burned and what they would have cost at API prices. Pixl, a small robot, roasts you along the way.

It reads Claude Code, Codex, Gemini CLI and OpenCode. Everything runs on your machine: the script
reads `~/.claude` (and the other agents' folders) and writes one JSON file. Nothing leaves it
unless you join the leaderboard.

French version: [`mon-annee-avec-claude/`](mon-annee-avec-claude) · English version: [`my-year-with-claude/`](my-year-with-claude)

## Get your recap

Paste this into Claude Code:

```
Install the skill from https://github.com/saasmadefree/my-year-with-claude
(folder my-year-with-claude) in ~/.claude/skills, then make my year with Claude.
```

Or by hand:

```sh
git clone https://github.com/saasmadefree/my-year-with-claude
cp -R my-year-with-claude/my-year-with-claude ~/.claude/skills/
```

Then ask Claude Code: *"make my year with Claude"*. In French: copy `mon-annee-avec-claude`
instead, and ask *« fais mon année avec Claude »*.

## The leaderboard

At the end of the recap, Claude offers to send your total to
[saasmadefree.com/en/tokens](https://saasmadefree.com/en/tokens/?utm_source=github&utm_medium=readme&utm_campaign=my-year-with-claude&utm_content=leaderboard),
the board of people who burn the most tokens. It shows you first what would leave your
machine: total tokens, cost at API prices, months counted, main agent. Nothing else. Say yes,
open the link it prints, sign in with X, and your line appears. Say no, and nothing is sent.

## How the numbers are counted

`scripts/collecter.py` (French source, copied to `collect.py`) does all the counting. Claude then
writes the jokes, and is told never to invent a number.

| Number | Source |
|---|---|
| Messages, hours, days, projects, repeated replies | `~/.claude/history.jsonl`, `~/.codex/history.jsonl`, Gemini CLI and OpenCode logs, the whole year |
| Tools, commits, interruptions, tokens | Claude Code transcripts in `~/.claude/projects/**/*.jsonl` |
| Tokens before the oldest transcript | `~/.claude/stats-cache.json`, the totals Claude Code keeps itself |
| Cost at API prices | tokens × the public price list in `TARIFS_CLAUDE` and `TARIFS_OPENAI` |

Details that matter, all covered by tests:

- Claude Code writes one line per content block of a reply, each carrying the same `usage`. A reply
  is counted once, by its message id.
- Cache writes are split into 5-minute (input × 1.25) and 1-hour (input × 2) writes.
- A model missing from the price list takes the price of the version just before it, and the recap
  says "about".
- Claude Code deletes old transcripts (`cleanupPeriodDays`, 30 days by default). The recap says which
  months it counted instead of passing them off as the whole year.

## Found a counting problem?

A model priced wrong, a log format we never saw, an agent we do not read yet: open an issue or a
pull request. See [CONTRIBUTING.md](CONTRIBUTING.md). Tests run with nothing but Python:

```sh
python3 -m unittest discover tests
```

## Made by

[La Minute IA](https://la-minute-ia.fr) and [Five Minute AI](https://fiveminuteai.com), with the
[SaaS Made Free](https://saasmadefree.com) project. Code under the MIT licence; see [NOTICE](NOTICE)
for the Pixl artwork and the brand names.

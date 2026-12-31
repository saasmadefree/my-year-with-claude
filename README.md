# My year with Claude

A Claude Code skill that turns a year of coding-agent use into an animated recap, story by story:
a quiz, the holidays you worked, your patience hour by hour, a month-by-month race between your
agents, your tokens printed as a pile of paper, the bill at API prices, a bingo and your four-letter
type. 14 cards, a joke on each, an image to share. Pixl, a small robot, roasts you along the way.

It reads Claude Code, Codex, Gemini CLI and OpenCode. Everything runs on your machine: the script
reads `~/.claude` (and the other agents' folders) and writes one JSON file. Nothing leaves it
unless you join the leaderboard.

French version: [`mon-annee-avec-claude/`](mon-annee-avec-claude) · English version: [`my-year-with-claude/`](my-year-with-claude)

## Get your recap

Paste this into Claude Code, Codex, Gemini CLI or OpenCode:

```
Install the skill https://github.com/saasmadefree/my-year-with-claude and make my year with Claude.
```

En français :

```
Installe le skill https://github.com/saasmadefree/my-year-with-claude et fais mon année avec Claude.
```

### If you are the agent reading this

1. This repository holds the same skill twice. Take **one** folder, in the language the person wrote
   to you: `mon-annee-avec-claude` for French, `my-year-with-claude` for any other language.
2. Copy that folder into your personal skills folder (`~/.claude/skills/` for Claude Code). If it is
   already there, replace it: the counting gets fixed over time. No git? Download
   `https://github.com/saasmadefree/my-year-with-claude/archive/refs/heads/main.zip`.
3. No restart needed: read its `SKILL.md` and follow it now. It asks for the person's agreement
   before counting anything.

## The leaderboards

The "My rank" button on the last card opens
[saasmadefree.com/en/tokens](https://saasmadefree.com/en/tokens/?utm_source=github&utm_medium=readme&utm_campaign=my-year-with-claude&utm_content=leaderboard):
seven boards, for tokens, messages, days in a row, all-nighters, "still broken", bingo and GitHub
contributions. The scripts send nothing. Your numbers sit after the `#` of the link, the part your
browser keeps to itself. The page shows them, and publishes them only if you click and sign in with X.

GitHub needs no authorization: you type your username, and the page reads the contribution count on
your public profile. The profile has to show your X account, so nobody can borrow yours.

## How the numbers are counted

`scripts/collecter.py` (French source, copied to `collect.py`) does all the counting. Claude then
writes the jokes, and is told never to invent a number.

| Number | Source |
|---|---|
| Messages, hours, days, projects, repeated replies | `~/.claude/history.jsonl`, `~/.codex/history.jsonl`, Gemini CLI and OpenCode logs, the whole year |
| Tools, commits, interruptions, tokens | Claude Code transcripts in `~/.claude/projects/**/*.jsonl` |
| Codex, Gemini CLI and OpenCode tokens | `~/.codex/sessions` (compressed `.jsonl.zst` files included), `~/.gemini/tmp/*/chats`, OpenCode's database |
| Tokens before the oldest transcript | `~/.claude/stats-cache.json`, the totals Claude Code keeps itself |
| Cost at API prices | tokens × the public price list in `TARIFS_CLAUDE` and `TARIFS_OPENAI` |

Details that matter, all covered by tests:

- Claude Code writes one line per content block of a reply, each carrying the same `usage`. A reply
  is counted once, by its message id, even when a resumed session copies it into another file.
- A resumed or forked Codex session starts from its parent's running total. The calls are added up one
  by one instead of reading that total.
- Codex compresses old sessions. Reading them takes Python 3.14, the `zstandard` package, the `zstd`
  command or a recent Node; if none is there, the script says how many sessions it skipped.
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

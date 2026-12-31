# Contributing

The most useful pull requests fix the counting: a number in the recap that does not match what
really happened. People share their recap, so a wrong number travels.

## Where things live

| You want to change | Edit |
|---|---|
| Token, cost, tool or commit counting | `mon-annee-avec-claude/scripts/collecter.py` |
| A price | `TARIFS_CLAUDE` / `TARIFS_OPENAI` in the same file, with a link to the provider's price page in the PR |
| Reading another agent (Cursor, Aider, Copilot CLI…) | a new `lire_prompts_<agent>` function in the same file, called from `tous_les_prompts` |
| The animated page | `mon-annee-avec-claude/assets/gabarit.html` |
| The card catalogue | `mon-annee-avec-claude/references/cartes.md` and `my-year-with-claude/references/cards.md` |
| What goes to the leaderboard | `mon-annee-avec-claude/scripts/classement.py` |
| What Claude is told to do | the two `SKILL.md` files (French and English are written separately) |

The French folder is the source. **Never edit `my-year-with-claude/scripts/` or
`my-year-with-claude/assets/` by hand**: run `python3 construire.py`, which copies the French
scripts and template into the English skill. CI fails if the two drift apart.

Code comments are in French, like the rest of the source. Write yours in French or English, both
are fine.

## A counting fix, step by step

1. Write the failing case in `tests/test_jetons.py` (Claude Code) or `tests/test_agents.py` (the other agents, the cards): a few transcript lines, the number you
   expect. Strip anything private from them (paths, prompts, client names).
2. Fix `collecter.py` until the test passes: `python3 -m unittest discover tests`.
3. Run `python3 construire.py` and commit the English copy with your change.
4. In the PR, say which agent and which version wrote the log, and how big the error was on your
   own data (for example "cost was 18% too high on 4 months of Opus").

## Privacy

`collecter.py` reads private messages. Any change must keep these two rules:

- No network call, in any script. `classement.py` (`leaderboard.py`) only prints a link. The numbers
  are after the `#`, and the page publishes them after a click and an X sign-in.
  `tests/test_lien.py` checks both.
- That link holds counts and the main agent, nothing else. A change that adds a field needs a very
  good reason in the PR.
- Only counts go into `stats.json`: no typed text, no project name, no command argument. Short replies
  are counted by family ("green light", "keep going"). `tests/test_confidentialite.py` checks it.

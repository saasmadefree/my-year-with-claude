# The cards in recap.json

`recap.json`: `{"language": "en", "title": "My year with Claude · 2026", "slides": [ … ]}`.

Fields shared by every card:

- `type`: one of the types in the table.
- `kicker`: the small line on top, in capitals ("Your hours", "Since June 22").
- `text`: the punchline, in italics. 190 characters at most. `*word*` colors a passage: one
  per card, on the part that gets the laugh.
- `pixl`: `{"pose": "shocked", "says": "When exactly do you sleep?"}`. Pixl, the Five Minute
  AI robot, appears at the bottom of the card with his bubble. 110 characters at most,
  `*word*` works.
- `palette` (1 to 6) and `duration` (seconds, 8 by default): optional.
- `rain` (`number` card): one or more emojis falling behind the number (`"🍕"`). Without it,
  the page guesses from the unit (💸 for a cost, 🪙 for tokens, 📚 for novels, ✅ for commits,
  💬 for messages). `""` turns the rain off.

The animations set themselves from the numbers: nothing to write for them. The `clock` sky
follows the peak hour (starry night, dawn, broad daylight, sunset), the calendar lights up the
longest streak and counts the days off, the `versus` card crowns the bigger number (a handshake
under a 10% gap), an all-caps `quote` shakes the screen, a `number` longer than 8 characters
overflows before it fits. So pick cards for what they say: the effect follows.

A number is given as a number (`60372`), never as text: the page counts it up and formats it.
A text (`"5 a.m."`) is shown as is.

| type | own fields | used for |
|---|---|---|
| `title` | `title` | the opening, a transition |
| `number` | `value`, `unit`, `prefix`, `suffix` | one big number alone |
| `ranking` | `title`, `rows`: `[["name", number], …]` (6 at most) | projects, tools, commands |
| `clock` | `title`, `hours`: 24 numbers, `night`: `[0, 6]` (colored hours) | the hours |
| `calendar` | `title`, `days`: `{"2026-01-01": 12, …}` | presence across the year |
| `words` | `words`: `[["yes", 1292], …]` (7 at most, short) | the catchphrases |
| `quote` | `quote` | one typed message, word for word |
| `versus` | `title`, `left` and `right`: `{"value": 3899, "label": "please and thanks"}` | two numbers facing each other |
| `award` | `kicker` (the award's name, in the badge), `title` | an absurd prize |
| `profile` | `title` (the nickname), `traits`: 4 short tags | the final portrait |
| `share` | `title`, `numbers`: 4 × `[value, "caption"]`, `profile` | the last card, with the image button |

## Pixl's poses

| pose | what he does | goes with |
|---|---|---|
| `wave` | waves hello | the opening |
| `shocked` | hands on his head, mouth open | an hour, a record, an excess |
| `magnifier` | inspects with a magnifying glass | the calendar, a detail found |
| `pointing` | points a finger | the nickname, a habit |
| `phone` | looks at his phone, in love | politeness, the relationship |
| `broom` | sweeps | abandoned projects, cleanup |
| `money` | sits on a pile of cash | the cost, the tokens |
| `gift` | holds out a gift | reserved for the last card (placed automatically) |

The `ranking`, `calendar`, `words`, `clock` and `profile` cards are already full: with Pixl,
no `text`. He carries the punchline. `build.py` rejects both together.

`hours` is copied from `prompts.by_hour` and `days` from `prompts.by_day` in `stats.json`, by
the script that writes `recap.json`: never retype them.

The last card is always `share`. It carries no project name and no quoted message: it is the
one that leaves the machine. Pixl places himself there with the site address. Keep the four
values short ("5 a.m.", "$68k"): past 8 characters they wrap.

Address: `?card=5` opens on the fifth card, `?film` removes the hint and the button (screen
recording). Arrow keys to move, `p` to pause.

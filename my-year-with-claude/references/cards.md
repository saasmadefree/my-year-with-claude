# The cards in recap.json

`recap.json`: `{"language": "en", "title": "My year with Claude · 2026", "slides": [ … ]}`.

Fields shared by every card:

- `type`: one of the types in the table.
- `kicker`: the small line on top, in capitals ("Your hours", "Since June 22").
- `text`: the punchline, in italics. 190 characters at most. `*word*` colors a passage: one
  per card, on the part that gets the laugh.
- `pixl`: `{"pose": "shocked", "says": "When exactly do you sleep?"}`. Pixl, the robot,
  appears at the bottom of the card with his bubble. 110 characters at most, `*word*` works.
- `palette` (1 to 6) and `duration` (seconds): optional, the page chooses well on its own.
- `rain` (`number` card): one or more emojis falling behind the number (`"🍕"`). Without it,
  the page guesses from the unit (💸 for a cost, 🪙 for tokens, 📚 for novels, ✅ for commits,
  💬 for messages). `""` turns the rain off.

The animations set themselves from the numbers: nothing to write for them. The `clock` sky
follows the peak hour (starry night, dawn, broad daylight, sunset), a flame runs along the
calendar's longest streak, the `versus` card crowns the bigger number (a handshake
under a 10% gap), an all-caps `quote` shakes the screen, a `number` longer than 8 characters
overflows before it fits. So pick cards for what they say: the effect follows.

A number is given as a number (`60372`), never as text: the page counts it up and formats it.
A text (`"5 a.m."`) is shown as is.

## The cards that fill themselves

With `build.py recap.json stats.json output.html`, the fields marked "auto" come from
`stats.json`. You only write the rest. A field you write by hand is kept.

| type | you write | auto | what people see |
|---|---|---|---|
| `title` | `title`, `log`: `[["projects opened", 90], ["social life", "not found"]]` (5 lines at most) | | Pixl searches the disk, one line at a time. Text instead of a number is highlighted: save it for the last line, that is the joke |
| `quiz` | `question`, `choices` (2 or 3), `answer` (one of the choices), `unit`, and if you like `right_line`, `wrong_line`, `silent_line` (what Pixl replies) | | tap an answer, the wrong ones fall off, the real number lands |
| `calendar` | `title` | days, all-nighters | one row per month, a flame runs along the longest streak |
| `alibis` | `title` | the holidays | a detective board: the six holidays they worked most, the worst one circled |
| `clock` | `title` | `hours` | the day as a circle, the sky follows the peak hour |
| `seismograph` | `title` | patience by hour | patience hour by hour, drawn like an earthquake |
| `words` | | `words` | the short replies, as bubbles |
| `race` | `title` and `stamp` if you like | agents, tokens | the agents run month by month, stop and stamp when Claude gets overtaken |
| `tower` | | tokens, height | the tokens printed as a pile of paper, from a cat up to the Moon |
| `bill` | `extras`: `[["Claude's apologies × 46", "on the house"]]` (4 at most), `title` and `stamp` if you like | rows, total | a receipt printing line by line |
| `arcade` | `kicker` with the date the transcripts start | rows | an arcade screen, each score shoots an invader |
| `bingo` | | squares, score | sixteen squares, the same for everyone |
| `profile` | `title` (the nickname) | the type | the four letters and the nickname |
| `share` | `title`, `profile` (the nickname) | `numbers`, type, bingo, `tweet` | the poster, the "Post on X" and "My rank" (leaderboards) buttons, and the image to keep |

## The free cards

| type | own fields | used for |
|---|---|---|
| `number` | `value`, `unit`, `prefix`, `suffix` | one big number alone |
| `ranking` | `title`, `rows`: `[["name", number], …]` (6 at most) | projects, tools, commands |
| `quote` | `quote` | one typed message, word for word, approved by the person |
| `versus` | `title`, `left` and `right`: `{"value": 3899, "label": "please and thanks"}` | two numbers facing each other |
| `award` | `kicker` (the award's name, in the badge), `title` | an absurd prize |

## A template to copy

The punchlines below belong to someone else: keep the structure, rewrite every sentence with the
person's own numbers.

```json
{"language": "en", "title": "My year with Claude · 2026", "slides": [
 {"type": "title", "kicker": "2026 wrapped", "title": "Your year with Claude", "log": [["sessions opened", 7340], ["all-nighters", 55], ["social life", "not found"]], "text": "Sit down. *We need to talk.*", "pixl": {"pose": "magnifier", "says": "I searched your whole disk. *All of it.*"}},
 {"type": "quiz", "kicker": "Before we start", "question": "How many messages in a year?", "choices": [12000, 31000, 67091], "answer": 67091, "unit": "messages", "text": "*One every 8 minutes*, nights included.", "pixl": {"pose": "magnifier", "says": "Take a guess. I already know."}},
 {"type": "calendar", "kicker": "Attendance", "title": "360 days out of 365", "pixl": {"pose": "broom", "says": "Five days without us. *We wrote down the dates.*"}},
 {"type": "alibis", "kicker": "The investigation", "title": "Where were you on these days?", "text": "July 4th: 467 messages. *The fireworks were on your screen.*"},
 {"type": "clock", "kicker": "Your hours", "title": "Rush hour: 4 a.m.", "pixl": {"pose": "shocked", "says": "*When exactly do you sleep?*"}},
 {"type": "seismograph", "kicker": "Your patience, hour by hour", "title": "7 p.m.: red alert", "pixl": {"pose": "wave", "says": "*Eat before you code.*"}},
 {"type": "words", "kicker": "How you talk to your team", "text": "“Thanks” on its own: *once*. We framed it."},
 {"type": "race", "kicker": "Claude and the others", "text": "In September, Codex took the lead. *We don't ask questions.*"},
 {"type": "tower", "kicker": "Everything they read and wrote", "text": "And you replied *“ok”*."},
 {"type": "bill", "kicker": "The check", "extras": [["Claude's apologies × 46", "on the house"]], "pixl": {"pose": "money", "says": "Your plan is *the deal of the century*."}},
 {"type": "arcade", "kicker": "Since October 6", "text": "Claude worked *31 hours a day*. He cloned himself."},
 {"type": "bingo", "kicker": "The bingo of the year", "text": "You are missing the vacation. *What a surprise.*"},
 {"type": "profile", "kicker": "Your 2026 type", "title": "The 4 a.m. Foreman", "pixl": {"pose": "pointing", "says": "“Done yet?” *341 times*. Not yet, boss. Still running."}},
 {"type": "share", "kicker": "To keep", "title": "My year with Claude", "profile": "The 4 a.m. Foreman"}
]}
```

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

The `ranking`, `calendar`, `words`, `clock`, `seismograph`, `bill` and `profile` cards are already
full: with Pixl, no `text`. The `alibis`, `race`, `tower`, `arcade`, `bingo` and `share` cards take
no `pixl`. `build.py` rejects the mix.

The last card is always `share`. It carries no project name and no quoted message: it is the one
that leaves the machine. The post offered for X is written automatically; a `tweet` field replaces
it if the person wants their own.

Address: `?card=5` opens on the fifth card, `?film` removes the hint and the buttons (screen
recording) and plays the quiz by itself. Arrow keys to move, `p` to pause, 1, 2, 3 to answer the
quiz.

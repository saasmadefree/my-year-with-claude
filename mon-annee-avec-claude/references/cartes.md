# Les cartes de bilan.json

`bilan.json` : `{"langue": "fr", "titre": "Mon année avec Claude · 2026", "slides": [ … ]}`.

Champs communs à toutes les cartes :

- `type` : un des types du tableau.
- `sur` : la petite ligne au-dessus, en capitales (« Tes horaires », « Depuis le 22 juin »).
- `texte` : la chute, en italique. 190 caractères au plus. `*mot*` met un passage en couleur :
  un seul par carte, sur ce qui fait rire.
- `pixl` : `{"pose": "choque", "dit": "Tu dors quand, exactement ?"}`. Pixl, le robot, apparaît en
  bas de la carte avec sa bulle. 110 caractères au plus, `*mot*` accepté.
- `palette` (1 à 6) et `duree` (secondes) : facultatifs, la page choisit bien toute seule.
- `pluie` (carte `chiffre`) : un ou plusieurs émojis qui tombent derrière le chiffre (`"🍕"`).
  Sans ce champ, la page le devine d'après l'unité (💸 pour un coût, 🪙 pour des jetons, 📚 pour
  des romans, ✅ pour des commits, 💬 pour des messages). `""` coupe la pluie.

Les animations se règlent seules d'après les chiffres : rien à écrire pour elles. Le ciel de la
carte `horloge` suit l'heure de pointe (nuit étoilée, aube, plein jour, coucher de soleil), le
calendrier fait courir une flamme sur la plus longue série de jours, le `duel` couronne
le plus gros chiffre (poignée de main sous 10 % d'écart), une `citation` en capitales fait
trembler l'écran, un `chiffre` de plus de 8 caractères déborde avant de rentrer. Choisis donc
les cartes pour ce qu'elles racontent : l'effet suit.

Un nombre se donne comme un nombre (`60372`), jamais comme un texte : la page le fait défiler
et le met en forme. Un texte (`"5 h"`) s'affiche tel quel.

## Les cartes qui se remplissent seules

Avec `monter.py bilan.json stats.json sortie.html`, les champs marqués « auto » viennent de
`stats.json`. Tu n'écris que le reste. Un champ écrit à la main est gardé.

| type | tu écris | auto | ce qu'on voit |
|---|---|---|---|
| `titre` | `titre`, `journal` : `[["projets ouverts", 90], ["vie sociale", "introuvable"]]` (5 lignes au plus) | | Pixl fouille le disque, une ligne à la fois. Un texte à la place d'un nombre s'affiche surligné : garde-le pour la dernière ligne, c'est la blague |
| `quiz` | `question`, `choix` (2 ou 3), `reponse` (un des choix), `unite`, et si tu veux `gagne`, `perdu`, `muet` (ce que Pixl répond) | | on touche une réponse, les fausses tombent, le vrai chiffre arrive |
| `calendrier` | `titre` | `jours`, `nuits_blanches` | une ligne par mois, une flamme court sur la plus longue série |
| `alibis` | `titre` | `alibis` | un tableau d'enquête : les six jours de fête les plus travaillés, le pire entouré |
| `horloge` | `titre` | `heures` | la journée en rond, le ciel suit l'heure de pointe |
| `sismo` | `titre` | `pct` | la patience heure par heure, tracée comme un séisme |
| `mots` | | `mots` | les répliques, en bulles |
| `course` | `titre` et `tampon` si tu veux | `agents`, `jetons` | les agents courent mois par mois, arrêt et tampon quand Claude se fait doubler |
| `tour` | | `valeur`, `hauteur_m` | les jetons imprimés en pile de papier, du chat jusqu'à la Lune |
| `facture` | `extras` : `[["Excuses de Claude × 46", "offert"]]` (4 au plus), `titre` et `tampon` si tu veux | `lignes`, `total` | un ticket qui s'imprime ligne à ligne |
| `arcade` | `sur` avec la date de départ des transcripts | `lignes` | une borne de jeu, chaque score abat un envahisseur |
| `bingo` | | `cases`, `score` | seize cases, les mêmes pour tout le monde |
| `profil` | `titre` (le surnom) | `code`, `axes` | les quatre lettres et le surnom |
| `partage` | `titre`, `profil` (le surnom) | `chiffres`, `code`, `cases`, `tweet` | l'affiche, les boutons « Poster sur X » et « Ma place » (les classements), et l'image à garder |

## Les cartes libres

| type | champs propres | sert à |
|---|---|---|
| `chiffre` | `valeur`, `unite`, `prefixe`, `suffixe` | un grand nombre seul |
| `classement` | `titre`, `lignes` : `[["nom", nombre], …]` (6 au plus) | projets, outils, commandes |
| `citation` | `citation` | un message tapé, mot pour mot, approuvé par la personne |
| `duel` | `titre`, `gauche` et `droite` : `{"valeur": 3899, "label": "stp et merci"}` | deux chiffres qui se répondent |
| `prix` | `sur` (le nom du prix, dans le macaron), `titre` | une récompense absurde |

## Un modèle à recopier

Les chutes ci-dessous sont celles de quelqu'un d'autre : garde la structure, réécris chaque phrase
avec les chiffres de la personne.

```json
{"langue": "fr", "titre": "Mon année avec Claude · 2026", "slides": [
 {"type": "titre", "sur": "Bilan 2026", "titre": "Ton année avec Claude", "journal": [["sessions ouvertes", 7340], ["nuits blanches", 55], ["vie sociale", "introuvable"]], "texte": "Assieds-toi. *On va en reparler.*", "pixl": {"pose": "loupe", "dit": "J'ai fouillé tout ton disque. *Tout.*"}},
 {"type": "quiz", "sur": "Avant de commencer", "question": "Combien de messages en un an ?", "choix": [12000, 31000, 67091], "reponse": 67091, "unite": "messages", "texte": "*Un toutes les 8 minutes*, nuits comprises.", "pixl": {"pose": "loupe", "dit": "Devine. Moi, je sais déjà."}},
 {"type": "calendrier", "sur": "Présence", "titre": "360 jours sur 365", "pixl": {"pose": "balai", "dit": "Cinq jours sans nous. *On a noté les dates.*"}},
 {"type": "alibis", "sur": "L'enquête", "titre": "Où étais-tu ces jours-là ?", "texte": "Noël : 244 messages. *La dinde a eu moins d'attention.*"},
 {"type": "horloge", "sur": "Tes horaires", "titre": "Pointe à 4 h du matin", "pixl": {"pose": "choque", "dit": "*Tu dors quand, exactement ?*"}},
 {"type": "sismo", "sur": "Ta patience, heure par heure", "titre": "19 h : alerte rouge", "pixl": {"pose": "coucou", "dit": "*Mange avant de coder.*"}},
 {"type": "mots", "sur": "Ton vocabulaire de chef", "texte": "« Merci » tout seul : *une fois*. On l'a encadré."},
 {"type": "course", "sur": "Claude et les autres", "texte": "En septembre, Codex est passé devant. *On ne pose pas de questions.*"},
 {"type": "tour", "sur": "Tout ce qu'ils ont lu et écrit", "texte": "Et tu as répondu *« ok »*."},
 {"type": "facture", "sur": "L'addition", "extras": [["Excuses de Claude × 46", "offert"]], "pixl": {"pose": "argent", "dit": "Ton forfait est *l'affaire du siècle*."}},
 {"type": "arcade", "sur": "Depuis le 6 octobre", "texte": "Claude a bossé *31 heures par jour*. Il s'est dédoublé, lui."},
 {"type": "bingo", "sur": "Le bingo de l'année", "texte": "Il te manque les vacances. *Comme par hasard.*"},
 {"type": "profil", "sur": "Ton type 2026", "titre": "Le contremaître de 4 h du matin", "pixl": {"pose": "pointe", "dit": "« Alors ? » *341 fois*. Alors rien, chef. Ça tourne."}},
 {"type": "partage", "sur": "À garder", "titre": "Mon année avec Claude", "profil": "Le contremaître de 4 h du matin"}
]}
```

## Les poses de Pixl

| pose | il fait quoi | va bien avec |
|---|---|---|
| `coucou` | il salue | l'ouverture |
| `choque` | mains sur la tête, bouche ouverte | un horaire, un record, un excès |
| `loupe` | il inspecte à la loupe | le calendrier, un détail trouvé |
| `pointe` | il montre du doigt | le surnom, une manie |
| `telephone` | il regarde son téléphone, amoureux | la politesse, la relation |
| `balai` | il balaie | les projets abandonnés, le ménage |
| `argent` | assis sur un tas de billets | le coût, les jetons |
| `cadeau` | il tend un cadeau | réservé à la dernière carte (posé tout seul) |

Les cartes `classement`, `calendrier`, `mots`, `horloge`, `sismo`, `facture` et `profil` sont déjà
pleines : avec Pixl, pas de `texte`. Les cartes `alibis`, `course`, `tour`, `arcade`, `bingo` et
`partage` se passent de `pixl`. `monter.py` refuse les mélanges.

La dernière carte est toujours `partage`. Elle ne porte ni nom de projet ni message cité :
c'est celle qui sort de la machine. Le post proposé sur X est écrit tout seul ; un champ `tweet`
le remplace si la personne veut le sien.

Adresse : `?carte=5` ouvre sur la cinquième carte, `?film` retire l'aide et les boutons (capture
vidéo) et joue le quiz tout seul. Flèches du clavier pour avancer et reculer, `p` pour la pause,
1, 2, 3 pour répondre au quiz.

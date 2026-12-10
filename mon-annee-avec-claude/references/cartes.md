# Les cartes de bilan.json

`bilan.json` : `{"langue": "fr", "titre": "Mon année avec Claude · 2026", "slides": [ … ]}`.

Champs communs à toutes les cartes :

- `type` : un des types du tableau.
- `sur` : la petite ligne au-dessus, en capitales (« Tes horaires », « Depuis le 22 juin »).
- `texte` : la chute, en italique. 190 caractères au plus. `*mot*` met un passage en couleur :
  un seul par carte, sur ce qui fait rire.
- `pixl` : `{"pose": "choque", "dit": "Tu dors quand, exactement ?"}`. Pixl, le robot de La Minute
  IA, apparaît en bas de la carte avec sa bulle. 110 caractères au plus, `*mot*` accepté.
- `palette` (1 à 6) et `duree` (secondes, 8 par défaut) : facultatifs.
- `pluie` (carte `chiffre`) : un ou plusieurs émojis qui tombent derrière le chiffre (`"🍕"`).
  Sans ce champ, la page le devine d'après l'unité (💸 pour un coût, 🪙 pour des jetons, 📚 pour
  des romans, ✅ pour des commits, 💬 pour des messages). `""` coupe la pluie.

Les animations se règlent seules d'après les chiffres : rien à écrire pour elles. Le ciel de la
carte `horloge` suit l'heure de pointe (nuit étoilée, aube, plein jour, coucher de soleil), le
calendrier allume la plus longue série de jours et compte les jours de repos, le `duel` couronne
le plus gros chiffre (poignée de main sous 10 % d'écart), une `citation` en capitales fait
trembler l'écran, un `chiffre` de plus de 8 caractères déborde avant de rentrer. Choisis donc
les cartes pour ce qu'elles racontent : l'effet suit.

Un nombre se donne comme un nombre (`60372`), jamais comme un texte : la page le fait défiler
et le met en forme. Un texte (`"5 h"`) s'affiche tel quel.

| type | champs propres | sert à |
|---|---|---|
| `titre` | `titre` | l'ouverture, une transition |
| `chiffre` | `valeur`, `unite`, `prefixe`, `suffixe` | un grand nombre seul |
| `classement` | `titre`, `lignes` : `[["nom", nombre], …]` (6 au plus) | projets, outils, commandes |
| `horloge` | `titre`, `heures` : 24 nombres, `nuit` : `[0, 6]` (heures colorées) | les horaires |
| `calendrier` | `titre`, `jours` : `{"2026-01-01": 12, …}` | la présence sur l'année |
| `mots` | `mots` : `[["oui", 1292], …]` (7 au plus, courts) | les répliques répétées |
| `citation` | `citation` | un message tapé, mot pour mot |
| `duel` | `titre`, `gauche` et `droite` : `{"valeur": 3899, "label": "stp et merci"}` | deux chiffres qui se répondent |
| `prix` | `sur` (le nom du prix, dans le macaron), `titre` | une récompense absurde |
| `profil` | `titre` (le surnom), `traits` : 4 étiquettes courtes | le portrait final |
| `partage` | `titre`, `chiffres` : 4 × `[valeur, "légende"]`, `profil` | la dernière carte, avec le bouton d'image |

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

Les cartes `classement`, `calendrier`, `mots`, `horloge` et `profil` sont déjà pleines : avec
Pixl, pas de `texte`. C'est lui qui porte la chute. `monter.py` refuse les deux ensemble.

`heures` se copie depuis `prompts.par_heure` et `jours` depuis `prompts.par_jour` de `stats.json`,
par le script qui écrit `bilan.json` : ne pas les retaper à la main.

La dernière carte est toujours `partage`. Elle ne porte ni nom de projet ni message cité :
c'est celle qui sort de la machine. Pixl s'y pose tout seul avec l'adresse du site.
Garde les valeurs des quatre chiffres courtes (« 5 h », « 68 k$ ») : au-delà de 8 caractères
elles passent à la ligne.

Adresse : `?carte=5` ouvre sur la cinquième carte, `?film` retire l'aide et le bouton
(capture vidéo). Flèches du clavier pour avancer et reculer, `p` pour la pause.

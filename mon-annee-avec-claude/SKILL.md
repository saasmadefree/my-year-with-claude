---
name: mon-annee-avec-claude
description: "Fabrique le bilan annuel animé de la manière dont quelqu'un utilise Claude Code et ses autres agents en ligne de commande (Codex, Gemini CLI, OpenCode) : des cartes plein écran qui défilent comme des stories, avec ses vrais chiffres (messages, horaires, projets, répliques répétées, gros mots, outils, commits, jetons, coût au tarif de l'API), un quiz, une course entre agents, un bingo, un type à quatre lettres, une chute drôle sur chaque carte, Pixl le robot qui le taquine, un surnom final et une image à partager. À charger dès que la personne demande son bilan, son récap, sa rétrospective ou son année avec Claude ou avec ses agents de code, un « wrapped » de son usage, ses stats de l'année, « combien de prompts j'ai envoyés », « combien ça m'aurait coûté en API », « fais-moi rire avec mes stats », ou veut une animation de fin d'année sur son usage de Claude, même sans nommer le skill. Ne sert pas pour un tableau de bord de suivi, ni pour les quotas du mois en cours."
---

# Mon année avec Claude

Un outil de La Minute IA (la-minute-ia.fr/mon-annee-avec-claude). Il fabrique un bilan de fin d'année en cartes
animées, à la façon des récaps que les applis de musique envoient en décembre. Il marche
quand la personne se reconnaît et rit : « c'est exactement moi ». Les chiffres sont comptés
par un script, donc exacts. Ton travail à toi, c'est de trouver ce qu'ils racontent de drôle
et de l'écrire.

Le script compte localement dans les historiques Claude Code, Codex, Gemini CLI et OpenCode.
Explique avant de commencer que les statistiques lues par un agent distant peuvent être traitées par son fournisseur. Les noms des projets sont masqués.

## Le déroulé

1. Demande l’accord pour compter puis lire les agrégats avec le modèle configuré.
2. **Compter.** `python3 scripts/collecter.py --annee <année> --sortie <dossier de travail>/stats.json`
   (dix secondes à une minute). Sans `--annee`, c'est l'année en cours ; `--depuis AAAA-MM-JJ`
   pour une autre période ; `--rapide` saute les transcripts.
3. **Lire `stats.json` en entier**, sauf `prompts.par_jour` (une ligne par jour).
4. **Chercher les angles** (plus bas), puis choisir 12 à 14 cartes. 15 au plus : le script refuse au-delà.
5. **Écrire `bilan.json`** : le type des cartes, les titres et les blagues. Les cartes calculées
   (calendrier, horloge, alibis, sismo, mots, course, tour, facture, arcade, bingo, profil,
   partage) se remplissent seules depuis `stats.json`. Les types, leurs champs, un modèle à
   recopier et les poses de Pixl sont dans `references/cartes.md`.
6. **Monter** : `python3 scripts/monter.py bilan.json stats.json mon-annee-avec-claude-<année>.html`.
   Le script refuse un `bilan.json` mal formé et dit quoi corriger. « rien dans stats.json »
   veut dire que cette personne n'a pas ces données : retire la carte.
7. **Ouvrir** le fichier (`open …` sur Mac) et donner son chemin. Regarde toi-même deux ou
   trois cartes si tu as un navigateur : un titre trop long déborde, ça se voit tout de suite.
8. **Proposer les classements**, en une phrase, après avoir donné le fichier : « Tu veux voir ta
   place ? Le bouton « Ma place » de la dernière carte ouvre sept classements : jetons, messages,
   jours d'affilée, nuits blanches, « ça marche pas », bingo et GitHub. » La page montre ses
   chiffres et ne publie rien avant son clic et sa connexion avec X. Si elle préfère voir d'abord
   ce que contient le lien : `python3 scripts/classement.py stats.json`. Ne l'ouvre pas à sa place.
   Pour GitHub, elle tape son pseudo sur la page après la connexion : son profil GitHub doit
   afficher son compte X (Settings → Public profile → Social accounts).

## Ce que disent les chiffres

- `prompts` réunit les messages tapés dans tous les agents trouvés, sur toute l'année.
  `par_agent` dit combien pour chacun (Claude Code, Codex, Gemini CLI, OpenCode) et
  `par_agent_par_mois` montre les allers-retours : un mois passé chez un autre agent, c'est
  une carte toute trouvée. Les projets sont numérotés.
- `jetons_tous_agents` est **le** total de jetons : Claude Code, Codex, Gemini CLI et OpenCode
  réunis, avec le coût et la hauteur de la pile si on imprimait tout. `mois_comptes_claude_code`
  dit combien de mois Claude Code a gardés sur le disque ; s'il en manque, le vrai total est plus haut.
- `transcripts` vient des sessions Claude Code encore sur le disque (outils, commits, heures de
  travail, interruptions). Claude Code en efface avec le temps : regarde `couvre_du`. Si ça ne
  remonte pas au 1er janvier, chaque carte tirée de là le dit dans sa ligne du haut
  (« Depuis le 22 juin »). C'est le cas de la carte `arcade`.
- Les coûts sont ce que ces jetons auraient coûté facturés à l'API, au prix public. La personne
  a payé son forfait, pas ça : écris « au tarif de l'API ». Si `prix_devines` est vrai, un modèle
  n'a pas encore de prix connu : écris « environ ».
- `codex_sessions.a_faire`, s'il est rempli, dit que des sessions compressées n'ont pas pu être
  lues, et comment y remédier. Propose-le à la personne avant de continuer : l'écart peut être énorme.
- `prompts.repliques` compte des familles de messages très courts, pas des phrases : `feu_vert`
  (oui, ok, go), `relance` (continue), `alors` (alors ?, c'est fini ?), `commit`, `stop`, `hein`
  (quoi ?), `merci` (merci tout seul).
- `prompts.alibis` donne les messages envoyés à Noël, à Pâques, le soir de la Saint-Valentin…
  `agacement_pct_par_heure` donne la part de messages énervés (jurons, majuscules, « ça marche
  pas », « !! ») heure par heure. `nuits_blanches`, `rafale_record`, `journee_la_plus_longue` et
  `commandes_integrees_top` sont de bons réservoirs à blagues.
- `prompts.type` (quatre lettres : Nocturne ou Jour, Bref ou Long, Fidèle ou Volage, Poli ou
  Cash) et `bingo` ont les mêmes règles pour tout le monde : les gens peuvent se comparer.
  Ne les retouche pas.

Chaque nombre affiché sort de `stats.json` ou d'un calcul fait dessus (un pourcentage, une
division par le nombre de jours). Fais ces calculs avec Python, pas de tête. Un chiffre
inventé pour la blague ruine le reste : la personne connaît sa vie, elle voit tout de suite
ce qui cloche. Même règle pour une chute : « lui s'est excusé 34 fois, toi zéro » demande que
le zéro ait été compté. Dans les textes, dis « en moyenne », pas « en médiane ».

## Trouver ce qui est drôle

Le rire vient du détail vrai. « Tu utilises beaucoup Claude » ne fait rire personne ;
« tu as tapé *on a fini ?* 87 fois » fait rire parce que c'est précis et que c'est elle.
Cherche donc, dans cet ordre :

- **Les extrêmes.** Le jour record, la nuit record, la série de jours sans pause, le nombre
  de sessions ouvertes dans la même heure, le nombre de messages très courts.
- **Les contradictions.** Poli 3 899 fois, grossier 271. 86 projets ouverts, deux qui
  prennent tout. 1,2 million de lignes ajoutées, 50 000 supprimées.
- **Les trous et les infidélités.** Les jours sans rien, le mois passé chez un autre agent.
- **La relation.** Les fois où elle a coupé Claude, les fois où Claude lui a donné raison ou
  s'est excusé, les messages en majuscules.
- **Les conversions absurdes.** Des jetons en pile de papier, des messages en « un toutes les
  8 minutes, nuit comprise », 31 heures de travail par jour pour Claude.
- **Les zéros et les uns.** « Merci » tout seul, une fois en un an : c'est souvent le plus drôle.

Choisis **un détail et fais-en un fil rouge** : une manie (« alors ? », Noël, 4 h du matin)
posée tôt, rappelée au milieu, et qui revient dans le surnom ou dans la dernière phrase de Pixl.
C'est ce qui fait un spectacle au lieu d'une liste de chiffres.

Puis écris chaque carte en deux temps : le chiffre posé à plat, et une chute courte qui le
retourne. La chute taquine comme un ami qui connaît bien la personne : on se moque de ses
manies (les horaires, l'impatience, les « oui go »), jamais de sa compétence, de ses clients
ou de ses échecs. Varie la mécanique d'une carte à l'autre : si trois chutes de suite ont la
même forme, le rythme tombe.

Le ton est celui de la personne : tutoiement si elle tutoie, sa langue, ses mots. Claude
s'appelle Claude, pas « l'IA ».

## Claude et les autres agents

Le bilan marche quel que soit l'agent : Claude Code, Codex, Gemini CLI, OpenCode. Tu peux
toi-même être n'importe lequel d'entre eux. Mais Pixl est du camp de Claude et ne s'en cache
pas : qui passe du temps ailleurs se fait charrier. Regarde `prompts.part_de_claude_pct`,
`agent_principal` et `messages_hors_claude`.

- **Plusieurs agents.** La carte `course` les fait courir mois par mois. Si un autre passe devant
  Claude, elle s'arrête et tamponne « Infidélité détectée » toute seule. Écris la chute sur ce
  mois-là : « En septembre, Codex est passé devant. On ne pose pas de questions. »
- **Un seul agent.** Pas de carte `course` : une phrase sur sa fidélité ailleurs suffit.
- **Claude minoritaire, ou absent.** Le titre de l'ouverture et celui de la carte `partage`
  nomment l'agent principal (« Ton année avec Codex »), et Pixl ouvre en le prenant mal :
  « Zéro message pour Claude. Je fais ton bilan quand même. Je suis pro. » Il y revient deux ou
  trois fois dans le bilan, pas à chaque carte, et garde sa dernière pique pour le surnom :
  « L'an prochain, essaie Claude. Je dis ça, je dis rien. »

On charrie l'infidélité, jamais la personne, et on ne dit pas que l'autre outil est mauvais :
c'est de la jalousie de robot, pas un comparatif. Sans sessions Claude Code, `transcripts` est
vide : saute les cartes d'outils et de commits, et prends les jetons dans `codex_sessions`
s'il y en a.

## Pixl

Pixl est le robot de La Minute IA. Il commente le bilan depuis le bas de la carte, dans une
bulle. C'est lui qui a compté : il parle à la première personne, il dit « on » pour les
agents (« cinq jours sans nous »), il appelle la personne comme elle se fait appeler, et il
la charrie un cran plus fort que le texte. Une phrase, deux au plus, 110 caractères.

- Mets-le sur 5 à 7 cartes, pas sur toutes : s'il parle partout, on ne l'écoute plus. Les
  bonnes places sont l'ouverture, le quiz, les horaires, la facture et le surnom.
- Choisis la pose qui va avec la phrase (tableau dans `references/cartes.md`).
- Sa phrase ne répète pas le `texte` de la carte : l'un pose le fait, l'autre le retourne.
  Sur une carte déjà pleine (classement, calendrier, mots, horloge, sismo, facture, profil), il
  remplace le `texte`. Sur `alibis`, `course`, `tour`, `arcade` et `bingo`, il n'a pas de place :
  la chute va dans `texte`.
- Il roaste les manies, avec tendresse. « Tu dors quand, exactement ? » oui. Rien sur le
  physique, l'argent gagné ou perdu, les clients.

L'adresse de La Minute IA est posée par la page : en tout petit sur le bingo et le surnom (les
deux cartes qu'on partage en capture), en clair sur la dernière carte et sur l'image. Ne l'ajoute
nulle part ailleurs, ne la retire pas.

**Le surnom final** (carte `profil`) résume tout en une image concrète tirée de ses chiffres
à elle : « Le contremaître de 5 h du matin » pour quelqu'un qui dirige 43 sessions la nuit en
disant « oui ». Pas une catégorie passe-partout (« Le Power User », « L'Explorateur ») : si
le surnom irait à n'importe qui, il ne va à personne.

## L'ordre des cartes

`titre` (Pixl fouille le disque) → `quiz` → `calendrier` → `alibis` → `horloge` → `sismo` → `mots`
→ `course` → `tour` → `facture` → `arcade` → `bingo` → `profil` → `partage`.

C'est l'ordre qui marche, pas une obligation : retire une carte dont les chiffres ne racontent
rien, remplace-la par un `duel`, un `prix` ou un `classement` des projets si l'angle est meilleur.
Le chiffre du quiz ne doit apparaître nulle part avant lui, surtout pas dans le journal d'ouverture.
Prends pour le quiz le chiffre que la personne sous-estime le plus, avec deux faux choix crédibles.

## Ce qui est privé

Utilise uniquement les agrégats de cette exécution. Ne lis jamais les historiques directement, ni un ancien fichier de statistiques. N’invente aucune réplique.
Si la personne souhaite des citations, obtiens son accord explicite avant d’ajouter `--citations citations.json` dans un dossier privé. Le fichier ne contient que des phrases génériques autorisées. Laisse la personne le relire elle-même et copier uniquement les phrases qu’elle approuve dans le chat. Ne lis pas ce fichier. Ne l’intègre jamais au HTML. Toute publication ou participation au classement demande un accord distinct.

## Pour aller plus loin, si elle le demande

- **Vidéo** : ouvrir le fichier avec `?film` à la fin de l'adresse (plus d'aide ni de bouton)
  et enregistrer l'écran ; les cartes avancent seules.
- **Page en ligne** : le fichier est autonome, il se publie tel quel. Relire d'abord la
  section « Ce qui est privé », et refaire le bilan avec `--masquer-projets` si besoin.

---
name: mon-annee-avec-claude
description: "Fabrique le bilan annuel animé de la manière dont quelqu'un utilise Claude Code et ses autres agents en ligne de commande (Codex, Gemini CLI, OpenCode) : des cartes plein écran qui défilent comme des stories, avec ses vrais chiffres (messages, horaires, projets, répliques répétées, gros mots, outils, commits, jetons, coût au tarif de l'API), une chute drôle sur chaque carte, Pixl le robot qui le taquine, un surnom final et une image à partager. À charger dès que la personne demande son bilan, son récap, sa rétrospective ou son année avec Claude ou avec ses agents de code, un « wrapped » de son usage, ses stats de l'année, « combien de prompts j'ai envoyés », « combien ça m'aurait coûté en API », « fais-moi rire avec mes stats », ou veut une animation de fin d'année sur son usage de Claude, même sans nommer le skill. Ne sert pas pour un tableau de bord de suivi, ni pour les quotas du mois en cours."
---

# Mon année avec Claude

Un outil de La Minute IA (la-minute-ia.fr/mon-annee-avec-claude). Il fabrique un bilan de fin d'année en cartes
animées, à la façon des récaps que les applis de musique envoient en décembre. Il marche
quand la personne se reconnaît et rit : « c'est exactement moi ». Les chiffres sont comptés
par un script, donc exacts. Ton travail à toi, c'est de trouver ce qu'ils racontent de drôle
et de l'écrire.

Tout se passe sur la machine. Le script lit `~/.claude`, `~/.codex`, `~/.gemini` et la base d'OpenCode, et
n'envoie rien nulle part : dis-le à la personne en une ligne au début, c'est la première
question qu'elle se pose.

## Le déroulé

1. **Demander une seule chose** avant de compter : ses noms de projets, on les montre ou on
   les masque ? Masqués, ils deviennent « Projet 1 », « Projet 2 » dans tout le bilan
   (`--masquer-projets`). Si elle veut publier le bilan ou en faire une vidéo, recommande de
   masquer : un nom de projet est souvent un nom de client. Si elle a déjà dit ce qu'elle
   veut, ne redemande pas.
2. **Compter.** `python3 scripts/collecter.py --annee <année> --sortie <dossier de travail>/stats.json`
   (dix secondes à une minute). Sans `--annee`, c'est l'année en cours ; `--depuis AAAA-MM-JJ`
   pour une autre période ; `--rapide` saute les transcripts.
3. **Lire `stats.json` en entier**, sauf `prompts.par_jour` (une ligne par jour).
4. **Chercher les angles** (plus bas), puis choisir 14 à 18 cartes.
5. **Écrire `bilan.json`** par un petit script Python qui charge `stats.json` : les tableaux
   et les nombres se copient depuis le fichier, ils ne se retapent pas. Les types de cartes,
   leurs champs et les poses de Pixl sont dans `references/cartes.md`.
6. **Monter** : `python3 scripts/monter.py bilan.json mon-annee-avec-claude-<année>.html`.
   Le script refuse un `bilan.json` mal formé et dit quoi corriger.
7. **Ouvrir** le fichier (`open …` sur Mac) et donner son chemin. Regarde toi-même deux ou
   trois cartes si tu as un navigateur : un titre trop long déborde, ça se voit tout de suite.
8. **Proposer le classement**, en une phrase, après avoir donné le fichier : « Tu veux voir où
   tu te places parmi ceux qui brûlent le plus de jetons ? saasmadefree.com/fr/tokens/ ».
   Montre d'abord ce qui partirait : `python3 scripts/classement.py stats.json` (total de
   jetons, coût au tarif de l'API, mois comptés, agent principal ; rien d'autre). Sur son oui
   seulement : `python3 scripts/classement.py stats.json --envoyer`, puis donne-lui le lien
   affiché. Elle l'ouvre, se connecte avec X, et sa ligne apparaît. Sans oui, rien ne part.

## Ce que disent les chiffres

- `prompts` réunit les messages tapés dans tous les agents trouvés, sur toute l'année.
  `par_agent` dit combien pour chacun (Claude Code, Codex, Gemini CLI, OpenCode) et
  `par_agent_par_mois` montre les allers-retours : un mois passé chez un autre agent, c'est
  une carte toute trouvée. Les projets et les commandes `/` ne viennent que de Claude Code.
- `transcripts` vient des sessions Claude Code encore sur le disque (outils, commits, jetons,
  coût, interruptions). Claude Code en efface avec le temps : regarde `couvre_du`. Si ça ne
  remonte pas au 1er janvier, chaque carte tirée de là le dit dans sa ligne du haut
  (« Depuis le 22 juin »). Un chiffre de cinq mois présenté comme celui de l'année est faux.
  Si `totaux_claude_code.annee_connue` existe, Claude Code avait gardé ses propres totaux d'avant
  les transcripts : pour les jetons et le coût, prends les chiffres de `annee_connue` (les deux
  périodes additionnées) et écris les mois comptés en ligne du haut (« 6 mois comptés sur 11 »).
  Outils, commits et interruptions restent ceux des transcripts, avec leur propre date.
- `transcripts.jetons` compte tout ce qui est passé par le modèle : entrée, écriture et
  lecture du cache, sortie. `cout_au_tarif_api_usd` est ce que ces jetons auraient coûté
  facturés à l'API au prix public, modèle par modèle. Ce n'est pas ce que la personne a
  payé : écris « au tarif de l'API ». Si `modeles_au_prix_de_la_version_d_avant` n'est pas
  vide, un modèle récent a été compté au prix du précédent : écris « environ ».
- `codex_sessions` donne les jetons et le coût des sessions Codex encore sur le disque.
  Souvent il n'en reste qu'une poignée : à citer seulement si le chiffre a du sens.

Chaque nombre affiché sort de `stats.json` ou d'un calcul fait dessus (un pourcentage, une
division par le nombre de jours). Fais ces calculs dans le script, pas de tête. Un chiffre
inventé pour la blague ruine le reste : la personne connaît sa vie, elle voit tout de suite
ce qui cloche. Même règle pour une chute : « lui s'est excusé 34 fois, toi zéro » demande que
le zéro ait été compté. Dans les textes, dis « en moyenne », pas « en médiane ».

## Trouver ce qui est drôle

Le rire vient du détail vrai. « Tu utilises beaucoup Claude » ne fait rire personne ;
« tu as tapé *on a fini ?* 87 fois » fait rire parce que c'est précis et que c'est elle.
Cherche donc, dans cet ordre :

- **Les extrêmes.** Le jour record, la nuit record, la série de jours sans pause, le nombre
  de sessions ouvertes dans la même heure, la commande tapée 600 fois.
- **Les contradictions.** Poli 3 899 fois, grossier 271. 86 projets ouverts, deux qui
  prennent tout. 1,2 million de lignes ajoutées, 50 000 supprimées.
- **Les répliques.** `matiere_privee.prompts_courts_les_plus_repetes` est la meilleure mine :
  « oui », « continue », « alors ? ». Mises en pile, elles dessinent un caractère.
- **Les trous et les infidélités.** Les jours sans rien, le mois passé chez un autre agent.
- **La relation.** Les fois où elle a coupé Claude, les fois où Claude lui a donné raison ou
  s'est excusé, les messages en majuscules.
- **Les conversions absurdes.** Des jetons en romans, des messages en « un toutes les
  8 minutes, nuit comprise », un coût API face au prix du forfait.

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

- **Presque tout chez Claude (90 % et plus).** Une seule carte sur l'écart, façon `duel` :
  « 3 309 messages chez Codex. Je ne suis pas jaloux. J'ai juste compté. »
- **Partagé.** La carte `duel` devient un moment fort, avec le mois de la plus grosse
  infidélité (`par_agent_par_mois`). Pixl boude un peu, puis pardonne.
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
  bonnes places sont l'ouverture, les horaires, le coût, les projets et le surnom.
- Choisis la pose qui va avec la phrase (tableau dans `references/cartes.md`).
- Sa phrase ne répète pas le `texte` de la carte : l'un pose le fait, l'autre le retourne.
  Sur une carte déjà pleine (classement, calendrier, mots, horloge, profil), il remplace le
  `texte`.
- Il roaste les manies, avec tendresse. « Tu dors quand, exactement ? » oui. Rien sur le
  physique, l'argent gagné ou perdu, les clients.

Sur la dernière carte, Pixl se pose tout seul avec l'adresse de La Minute IA, et le nom du
site reste en petit au bas de chaque carte. C'est la signature du skill : ne la retire pas,
ne la grossis pas, n'ajoute pas d'autre appel.

**Le surnom final** (carte `profil`) résume tout en une image concrète tirée de ses chiffres
à elle : « Le contremaître de 5 h du matin » pour quelqu'un qui dirige 43 sessions la nuit en
disant « oui ». Pas une catégorie passe-partout (« Le Power User », « L'Explorateur ») : si
le surnom irait à n'importe qui, il ne va à personne.

## L'ordre des cartes

Ouverture (avec Pixl) → le grand total → la présence (calendrier) → Claude et les autres
agents, s'il y en a → les horaires → les répliques → la politesse et les jurons → une
citation → les projets → un record → ce que Claude a fait (outils, jetons, coût, commits) →
la relation → un ou deux prix absurdes → le surnom → la carte à partager. Mets un `prix` ou
une `citation` toutes les trois ou quatre cartes de chiffres pour casser le rythme.

## Ce qui est privé

`matiere_privee` contient des messages tels que la personne les a tapés, avec parfois des
noms de clients, des adresses, des clés collées par erreur.

- Le bilan est d'abord fait pour elle : ses répliques courtes et un message en majuscules y
  ont leur place, c'est le plus drôle. Écarte tout ce qui contient un nom de personne, une
  adresse mail, une clé ou une somme liée à un client.
- `--masquer-projets` ne touche que les classements. Si les projets sont masqués, relis tes
  textes et tes citations : aucun nom de projet ne doit y revenir par une autre porte.
- La carte `partage` ne porte que des chiffres et le surnom.

## Pour aller plus loin, si elle le demande

- **Vidéo** : ouvrir le fichier avec `?film` à la fin de l'adresse (plus d'aide ni de bouton)
  et enregistrer l'écran ; les cartes avancent seules toutes les 8 secondes.
- **Page en ligne** : le fichier est autonome, il se publie tel quel. Relire d'abord la
  section « Ce qui est privé », et refaire le bilan avec `--masquer-projets` si besoin.

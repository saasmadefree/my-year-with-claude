#!/usr/bin/env python3
"""Compte une année d'agents de code en ligne de commande : Claude Code, Codex, Gemini CLI, OpenCode.
Counts a year of command-line coding agents: Claude Code, Codex, Gemini CLI, OpenCode.

Tout reste sur la machine : le script lit ~/.claude et écrit un fichier JSON.
Everything stays on the machine: it reads ~/.claude and writes one JSON file.
English flags: --year, --since, --fast, --out, --hide-projects.

    python3 collecter.py --sortie stats.json            # année en cours
    python3 collecter.py --annee 2026 --sortie stats.json
    python3 collecter.py --rapide --sortie stats.json   # sans les transcripts
"""
import argparse
import collections
import datetime as dt
import json
import os
import re
import sys
from multiprocessing import Pool

# "fr" dans le skill français, "en" dans le skill anglais (my-year-with-claude) :
# noms des champs de stats.json et messages. Les chiffres sont les mêmes.
LANGUE = "fr"

HOME = os.path.expanduser("~")
CLAUDE = os.environ.get("CLAUDE_CONFIG_DIR", os.path.join(HOME, ".claude"))

MOTS = re.compile(r"[a-zàâäçéèêëîïôöùûüÿœ]{3,}")
VIDES = set("""
les des une que qui est pas pour dans sur avec par plus tout fait faire ça cela
mais aussi comme être avoir sont ont elle ils nous vous mon ton son mes tes ses
cette ces aux lui même bien très peut dois doit faut donc alors car quand tous
toutes leur leurs sans sous entre vers chez encore déjà ici là oui non moi toi
est-ce veux peux vais vas été était suis j'ai c'est qu'il qu'on n'est the and
for that this with you are not have has was but can from what all will your
they one there their which when how out use does did its into just like also
then than them some any should would could about want need make sure please
ton tes une ceci celui celle dont où quoi cet ses nos vos ont aie soit fois
puis après avant si ne se ce de la le un en et à du au il on je tu y a
""".split())

# marques que Claude Code met à la place d'un collage ou d'une image
MARQUES = re.compile(r"\[(?:Pasted text|Image)[^\]]*\]", re.I)
LIENS = re.compile(r"https?://\S+|localhost\S*")
MOTS_SHELL = {"for", "if", "while", "do", "then", "export", "set", "time", "true", "cd", "-", "nice"}

LEXIQUE = {
    "politesse": r"\b(merci|stp|svp|s'il te pla[iî]t|s'il vous pla[iî]t|please|thanks|thank you)\b",
    "gros_mots": r"\b(putain|merde|bordel|fait chier|chiant|wtf|fuck\w*|shit|damn|con(ne)?rie\w*|nul à chier)\b",
    "ca_marche_pas": r"(marche (toujours )?pas|fonctionne (toujours )?pas|toujours pas|encore (cass|plant|bugu)|doesn'?t work|not working|still (broken|fail))",
    "felicitations": r"\b(parfait|génial|super|excellent|bravo|top|nickel|perfect|great|awesome|amazing|love it)\b",
    "urgence": r"\b(vite|urgent|asap|tout de suite|dépêche|grouille|quickly|right now|hurry)\b",
    "reflechis": r"\b(ultrathink|think hard|réfléchis bien|think harder)\b",
    "pourquoi": r"\b(pourquoi|why)\b",
    "en_fait_non": r"\b(en fait non|finalement non|annule ça|annule tout|oublie ça|laisse tomber|never ?mind|revert|reviens en arrière)\b",
}
LEXIQUE = {k: re.compile(v, re.I) for k, v in LEXIQUE.items()}

FLATTERIE = re.compile(
    r"(you'?re (absolutely |completely )?right|tu as (tout à fait |entièrement |absolument |parfaitement )?raison"
    r"|vous avez (tout à fait |entièrement |absolument )?raison|bien vu|good catch|bonne remarque)", re.I)
EXCUSE = re.compile(r"(désolé|toutes mes excuses|my mistake|i apologize|erreur de ma part|au temps pour moi|mea culpa)", re.I)


def dire(fr, en):
    return en if LANGUE == "en" else fr


# Champs de stats.json en anglais, pour le skill anglais.
CHAMPS_EN = {
    "periode": "period", "du": "from", "au": "to", "transcripts": "transcripts",
    "totaux_claude_code": "claude_code_totals", "matiere_privee": "private_material",
    "premier": "first", "dernier": "last", "jours_actifs": "active_days",
    "moyenne_par_jour_actif": "average_per_active_day", "par_mois": "by_month",
    "par_heure": "by_hour", "par_jour_semaine_lun_dim": "by_weekday_mon_sun", "par_jour": "by_day",
    "jour_record": "record_day", "plus_longue_serie_jours": "longest_streak_days", "jours": "days",
    "fin": "end", "plus_longue_pause_jours": "longest_break_days", "apres": "after",
    "part_nuit_0h_5h_pct": "night_share_0h_5h_pct", "part_weekend_pct": "weekend_share_pct",
    "nuit_record": "record_night", "prompts_entre_0h_5h": "prompts_between_0h_5h",
    "session_marathon": "marathon_session", "projet": "project", "debut": "start",
    "sessions_en_meme_temps_record": "most_sessions_in_one_hour", "heure": "hour",
    "projets_distincts": "distinct_projects", "projets_top": "top_projects",
    "commandes_slash_top": "top_slash_commands",
    "longueur_mediane_caracteres": "median_length_chars", "longueur_moyenne_caracteres": "average_length_chars",
    "prompts_de_moins_de_15_caracteres_pct": "prompts_under_15_chars_pct",
    "prompt_le_plus_long": "longest_prompt", "caracteres": "chars", "avec_collage": "with_paste",
    "en_majuscules": "all_caps", "avec_double_point_exclamation": "with_double_exclamation",
    "lexique": "lexicon", "politesse": "politeness", "gros_mots": "swearing",
    "ca_marche_pas": "it_doesnt_work", "felicitations": "praise", "urgence": "hurry",
    "reflechis": "think_hard", "pourquoi": "why", "en_fait_non": "never_mind", "mots_top": "top_words",
    "prompts_courts_les_plus_repetes": "most_repeated_short_prompts", "premier_prompt": "first_prompt",
    "exemples": "examples", "majuscules": "all_caps", "nuit": "night",
    "couvre_du": "covers_from", "couvre_au": "covers_to", "fichiers_lus": "files_read",
    "sous_agents_lances": "subagents_launched", "reponses_de_claude": "claude_replies",
    "appels_d_outils": "tool_calls", "outils_top": "top_tools", "commandes_bash_top": "top_bash_commands",
    "fichiers_les_plus_modifies": "most_edited_files", "modeles": "models",
    "jetons_ecrits_par_claude": "tokens_written_by_claude", "avant_les_transcripts": "before_the_transcripts",
    "annee_connue": "known_year", "periodes": "periods", "jetons_total": "tokens_total", "jetons_relus_en_cache": "tokens_reread_from_cache",
    "equivalent_romans_ecrits": "novels_worth_written", "heures_de_reflexion": "hours_of_thinking",
    "lignes_ajoutees": "lines_added", "lignes_supprimees": "lines_removed",
    "interruptions_par_la_personne": "times_the_person_interrupted",
    "fois_ou_claude_a_donne_raison": "times_claude_said_you_are_right",
    "fois_ou_claude_s_est_excuse": "times_claude_apologized",
    "calcule_le": "computed_on", "premiere_session": "first_session",
    "par_agent": "by_agent", "agent_principal": "main_agent", "part_de_claude_pct": "claude_share_pct",
    "messages_hors_claude": "messages_outside_claude", "par_agent_par_mois": "by_agent_by_month", "projets_masques": "projects_hidden",
    "jetons": "tokens", "entree": "input", "ecriture_du_cache": "cache_write", "lecture_du_cache": "cache_read",
    "sortie": "output", "cout_au_tarif_api_usd": "cost_at_api_rates_usd", "cout_note": "cost_note",
    "cout_par_modele_usd": "cost_by_model_usd",
    "modeles_au_prix_de_la_version_d_avant": "models_priced_as_previous_version",
    "jetons_sans_tarif_connu": "tokens_without_known_price", "cout_selon_claude_code_usd": "cost_per_claude_code_usd",
    "codex_sessions": "codex_sessions", "sessions_lues": "sessions_read",
}


def en_anglais(x):
    if isinstance(x, dict):
        return {CHAMPS_EN.get(k, k): en_anglais(v) for k, v in x.items()}
    return x


# Prix publics des API, en dollars par million de jetons : (entrée, sortie, lecture du cache).
# Même grille et même formule que cmux (AgentModelCatalog.swift du 24/06/2026,
# apiEquivalentPricing.ts du 08/08/2026). Écriture du cache : entrée × 1,25 (5 min) ou × 2 (1 h).
# À mettre à jour quand un prix change : https://platform.claude.com/docs/en/about-claude/pricing
TARIFS_CLAUDE = {
    "fable-5-1": (10, 50, 0.25), "mythos-5-1": (10, 50, 0.25), "fable-5": (10, 50, 1), "mythos-5": (10, 50, 1),
    "opus-5-5": (4, 20, 0.2), "opus-5": (5, 25, 0.5), "opus-4-8": (5, 25, 0.5), "opus-4-7": (5, 25, 0.5),
    "opus-4-6": (5, 25, 0.5), "opus-4-5": (5, 25, 0.5), "opus-4-1": (15, 75, 1.5), "opus-4": (15, 75, 1.5),
    "sonnet-5": (2, 10, 0.2), "sonnet-4-6": (3, 15, 0.3), "sonnet-4-5": (3, 15, 0.3), "sonnet-4": (3, 15, 0.3),
    "haiku-4-5": (1, 5, 0.1),
}
# OpenAI : (motif, entrée, entrée en cache, sortie)
TARIFS_OPENAI = [
    (r"^gpt-6(\.\d+)?-astra", 10, 1, 50), (r"^gpt-6(\.\d+)?-sol", 2, 0.2, 10), (r"^gpt-6(\.\d+)?-luna", 0.1, 0.01, 0.5),
    (r"^gpt-5\.6-sol|^gpt-5\.6$", 5, 0.5, 30), (r"^gpt-5\.6-terra", 2.5, 0.25, 15), (r"^gpt-5\.6-luna", 1, 0.1, 6),
    (r"^gpt-5\.(3-codex|2(-codex)?)", 1.75, 0.175, 14), (r"^gpt-5(\.1)?-codex", 1.25, 0.125, 10),
]


def tarif_claude(modele):
    """Rend (tarif, exact). Un modèle absent de la grille prend le prix de la version
    juste avant (fable-5-2 → fable-5-1), et c'est signalé dans stats.json."""
    bas = modele.lower()
    if "claude-" not in bas:
        return None, False
    reste = re.split(r"[\[@:]", bas.split("claude-", 1)[1])[0]
    parts = []
    for part in reste.split("-"):
        if (len(part) == 8 and part.isdigit()) or re.match(r"v\d", part):
            break
        parts.append(part)
    famille = "-".join(parts)
    if famille in TARIFS_CLAUDE:
        return TARIFS_CLAUDE[famille], True
    if len(parts) >= 3 and parts[-1].isdigit():
        for mineure in range(int(parts[-1]) - 1, -1, -1):
            voisin = "-".join(parts[:-1] + [str(mineure)])
            if voisin in TARIFS_CLAUDE:
                return TARIFS_CLAUDE[voisin], False
        court_ = "-".join(parts[:-1])
        if court_ in TARIFS_CLAUDE:
            return TARIFS_CLAUDE[court_], False
    return None, False


def cout_claude(jetons_par_modele):
    """jetons_par_modele : {(modèle, sorte): nombre}, sortes = entree, cache5m, cache1h, cache_lu, sortie."""
    par_modele = collections.defaultdict(dict)
    for (modele, sorte), n in jetons_par_modele.items():
        par_modele[modele][sorte] = n
    total, sans_tarif, voisins, detail = 0.0, 0, [], []
    for modele, j in par_modele.items():
        tarif, exact = tarif_claude(modele)
        nombre = sum(j.values())
        if not tarif:
            if modele != "<synthetic>":
                sans_tarif += nombre
            continue
        entree, sortie, lu = tarif
        usd = (j.get("entree", 0) * entree + j.get("cache5m", 0) * entree * 1.25 + j.get("cache1h", 0) * entree * 2
               + j.get("cache_lu", 0) * lu + j.get("sortie", 0) * sortie) / 1e6
        total += usd
        if not exact:
            voisins.append(modele)
        detail.append((modele, round(usd), nombre))
    detail.sort(key=lambda x: -x[1])
    return total, sans_tarif, voisins, detail


def periode(args):
    if args.depuis:
        debut = dt.datetime.fromisoformat(args.depuis)
        fin = dt.datetime.now()
    else:
        annee = args.annee or dt.date.today().year
        debut = dt.datetime(annee, 1, 1)
        fin = min(dt.datetime(annee + 1, 1, 1), dt.datetime.now())
    return debut, fin


def court(texte, n=160):
    texte = re.sub(r"\s+", " ", texte).strip()
    return texte if len(texte) <= n else texte[: n - 1] + "…"


def nom_projet(chemin):
    return os.path.basename((chemin or "").rstrip("/")) or "?"


# ---------------------------------------------------------------- prompts

def lire_prompts(debut, fin):
    """Chaque ligne de history.jsonl est un message tapé par la personne."""
    chemin = os.path.join(CLAUDE, "history.jsonl")
    lignes = []
    if not os.path.exists(chemin):
        return lignes
    with open(chemin, encoding="utf-8", errors="replace") as f:
        for l in f:
            try:
                d = json.loads(l)
            except ValueError:
                continue
            ts = d.get("timestamp")
            if not ts:
                continue
            quand = dt.datetime.fromtimestamp(ts / 1000)
            if debut <= quand < fin:
                lignes.append((quand, d.get("display") or "", d.get("project") or "",
                               d.get("sessionId") or "", bool(d.get("pastedContents")), "claude_code"))
    return lignes


def lire_prompts_codex(debut, fin):
    """Codex (OpenAI) : ~/.codex/history.jsonl, une ligne par message tapé."""
    chemin = os.path.join(HOME, ".codex", "history.jsonl")
    lignes = []
    if not os.path.exists(chemin):
        return lignes
    with open(chemin, encoding="utf-8", errors="replace") as f:
        for l in f:
            try:
                d = json.loads(l)
                quand = dt.datetime.fromtimestamp(d["ts"])
            except (ValueError, KeyError, TypeError, OSError):
                continue
            if debut <= quand < fin:
                lignes.append((quand, d.get("text") or "", "", "codex-" + str(d.get("session_id") or ""), False, "codex"))
    return lignes


def lire_prompts_gemini(debut, fin):
    """Gemini CLI : ~/.gemini/tmp/<projet>/logs.json, une liste de messages."""
    lignes = []
    racine = os.path.join(HOME, ".gemini", "tmp")
    if not os.path.isdir(racine):
        return lignes
    for dossier in os.listdir(racine):
        try:
            journal = json.load(open(os.path.join(racine, dossier, "logs.json"), encoding="utf-8", errors="replace"))
        except (OSError, ValueError):
            continue
        for d in journal if isinstance(journal, list) else []:
            try:
                if d.get("type") != "user":
                    continue
                quand = dt.datetime.fromisoformat(d["timestamp"].replace("Z", "+00:00")).astimezone().replace(tzinfo=None)
            except (ValueError, KeyError, TypeError, AttributeError):
                continue
            if debut <= quand < fin:
                lignes.append((quand, d.get("message") or "", "", "gemini-" + str(d.get("sessionId") or ""), False, "gemini_cli"))
    return lignes


def lire_prompts_opencode(debut, fin):
    """OpenCode : ~/.local/share/opencode/opencode.db (SQLite), tables message et part."""
    import sqlite3
    chemin = os.path.join(HOME, ".local", "share", "opencode", "opencode.db")
    lignes = []
    if not os.path.exists(chemin):
        return lignes
    try:
        base = sqlite3.connect("file:%s?mode=ro" % chemin, uri=True)
        rangs = base.execute(
            "select m.time_created, m.session_id, p.data from message m join part p on p.message_id = m.id "
            "where json_extract(m.data, '$.role') = 'user' and json_extract(p.data, '$.type') = 'text'").fetchall()
        base.close()
    except sqlite3.Error:
        return lignes
    for ts, session, brut in rangs:
        try:
            d = json.loads(brut)
            quand = dt.datetime.fromtimestamp(ts / 1000)
        except (ValueError, TypeError, OSError):
            continue
        if d.get("synthetic") or not debut <= quand < fin:  # « synthetic » : texte ajouté par OpenCode, pas tapé
            continue
        lignes.append((quand, d.get("text") or "", "", "opencode-" + str(session), False, "opencode"))
    return lignes


def tous_les_prompts(debut, fin):
    lignes = (lire_prompts(debut, fin) + lire_prompts_codex(debut, fin) + lire_prompts_gemini(debut, fin)
              + lire_prompts_opencode(debut, fin))
    lignes.sort(key=lambda x: x[0])
    return lignes


def analyser_prompts(lignes, masquer=False):
    if not lignes:
        return None, None
    par_agent = collections.Counter()
    par_agent_mois = collections.defaultdict(collections.Counter)
    par_mois = collections.Counter()
    par_heure = [0] * 24
    par_jour_semaine = [0] * 7
    par_jour = collections.Counter()
    projets = collections.Counter()
    commandes = collections.Counter()
    mots = collections.Counter()
    repetes = collections.Counter()
    lexique = collections.Counter()
    sessions = {}
    sessions_par_heure = collections.defaultdict(set)
    nuit_par_jour = collections.Counter()
    longueurs = []
    majuscules = points_excl = collages = questions = 0
    plus_long = (0, None)
    exemples = collections.defaultdict(list)

    for quand, texte, projet, session, colle, agent in lignes:
        jour = quand.date().isoformat()
        par_agent[agent] += 1
        par_agent_mois[agent][quand.strftime("%Y-%m")] += 1
        par_mois[quand.strftime("%Y-%m")] += 1
        par_heure[quand.hour] += 1
        par_jour_semaine[quand.weekday()] += 1
        par_jour[jour] += 1
        if projet:
            projets[nom_projet(projet)] += 1
        if quand.hour < 5:
            nuit_par_jour[jour] += 1
        if session:
            s = sessions.setdefault(session, [quand, quand, 0, nom_projet(projet) if projet else agent])
            s[1] = quand
            s[2] += 1
            sessions_par_heure[quand.strftime("%Y-%m-%d %Hh")].add(session)
        collages += colle
        propre = MARQUES.sub(" ", texte).strip()
        if not propre:
            continue
        if propre.startswith("/"):
            commandes[propre.split()[0][:40]] += 1
            continue
        longueurs.append(len(propre))
        if len(propre) > plus_long[0]:
            plus_long = (len(propre), jour)
        bas = propre.lower()
        if len(bas) <= 40:
            repetes[bas] += 1
        lettres = [c for c in propre if c.isalpha()]
        if len(lettres) >= 8 and sum(c.isupper() for c in lettres) / len(lettres) > 0.8:
            majuscules += 1
            exemples["majuscules"].append(court(propre))
        if "!!" in propre:
            points_excl += 1
        if propre.endswith("?"):
            questions += 1
        # le lexique se lit sur ce qui est tapé, pas sur un journal collé
        tape = bas[:600]
        for cle, motif in LEXIQUE.items():
            if motif.search(tape):
                lexique[cle] += 1
                if cle in ("gros_mots", "ca_marche_pas", "en_fait_non", "urgence") and len(propre) < 400:
                    exemples[cle].append(court(propre))
        if len(propre) < 2000:
            for m in MOTS.findall(LIENS.sub(" ", bas)):
                if m not in VIDES:
                    mots[m] += 1
        if quand.hour < 5 and len(propre) < 300:
            exemples["nuit"].append("%s — %s" % (quand.strftime("%d/%m %Hh%M"), court(propre, 120)))

    jours = sorted(par_jour)
    dates = [dt.date.fromisoformat(j) for j in jours]
    serie = meilleure = 1
    debut_serie = fin_meilleure = dates[0]
    pause = (0, None)
    for a, b in zip(dates, dates[1:]):
        ecart = (b - a).days
        if ecart == 1:
            serie += 1
        else:
            serie = 1
            if ecart - 1 > pause[0]:
                pause = (ecart - 1, a.isoformat())
        if serie > meilleure:
            meilleure, fin_meilleure = serie, b
    jour_record = par_jour.most_common(1)[0]
    marathon = max(sessions.values(), key=lambda s: s[2]) if sessions else None
    paralleles = max(sessions_par_heure.items(), key=lambda kv: len(kv[1])) if sessions_par_heure else None
    nuit_record = nuit_par_jour.most_common(1)[0] if nuit_par_jour else None
    longueurs.sort()
    total = len(lignes)
    we = par_jour_semaine[5] + par_jour_semaine[6]

    # --masquer-projets : les noms deviennent « Projet 1 », « Projet 2 »… dans l'ordre du classement
    if masquer:
        faux = {nom: dire("Projet %d", "Project %d") % (i + 1) for i, (nom, _) in enumerate(projets.most_common())}
        projets = collections.Counter({faux[k]: v for k, v in projets.items()})
        if marathon:
            marathon[3] = faux.get(marathon[3], marathon[3])

    def echantillon(liste, n=12):
        pas = max(1, len(liste) // n)
        return liste[::pas][:n]

    stats = {
        "total": total,
        "par_agent": dict(par_agent.most_common()),
        "agent_principal": par_agent.most_common(1)[0][0],
        "part_de_claude_pct": round(100 * par_agent.get("claude_code", 0) / total, 1),
        "messages_hors_claude": total - par_agent.get("claude_code", 0),
        "par_agent_par_mois": {a: dict(sorted(m.items())) for a, m in par_agent_mois.items()},
        "projets_masques": bool(masquer),
        "premier": lignes[0][0].isoformat(timespec="minutes"),
        "dernier": lignes[-1][0].isoformat(timespec="minutes"),
        "jours_actifs": len(jours),
        "moyenne_par_jour_actif": round(total / len(jours), 1),
        "par_mois": dict(sorted(par_mois.items())),
        "par_heure": par_heure,
        "par_jour_semaine_lun_dim": par_jour_semaine,
        "par_jour": dict(sorted(par_jour.items())),
        "jour_record": {"date": jour_record[0], "prompts": jour_record[1]},
        "plus_longue_serie_jours": {"jours": meilleure, "fin": fin_meilleure.isoformat()},
        "plus_longue_pause_jours": {"jours": pause[0], "apres": pause[1]},
        "part_nuit_0h_5h_pct": round(100 * sum(par_heure[:5]) / total, 1),
        "part_weekend_pct": round(100 * we / total, 1),
        "nuit_record": {"date": nuit_record[0], "prompts_entre_0h_5h": nuit_record[1]} if nuit_record else None,
        "sessions": len(sessions),
        "session_marathon": {"prompts": marathon[2], "projet": marathon[3],
                             "debut": marathon[0].isoformat(timespec="minutes"),
                             "fin": marathon[1].isoformat(timespec="minutes")} if marathon else None,
        "sessions_en_meme_temps_record": {"heure": paralleles[0], "sessions": len(paralleles[1])} if paralleles else None,
        "projets_distincts": len(projets),
        "projets_top": projets.most_common(15),
        "commandes_slash_top": commandes.most_common(15),
        "longueur_mediane_caracteres": longueurs[len(longueurs) // 2] if longueurs else 0,
        "longueur_moyenne_caracteres": round(sum(longueurs) / len(longueurs)) if longueurs else 0,
        "prompts_de_moins_de_15_caracteres_pct": round(100 * sum(1 for x in longueurs if x < 15) / max(1, len(longueurs)), 1),
        "prompt_le_plus_long": {"caracteres": plus_long[0], "date": plus_long[1]},
        "avec_collage": collages,
        "en_majuscules": majuscules,
        "avec_double_point_exclamation": points_excl,
        "questions": questions,
        "lexique": dict(lexique),
        "mots_top": mots.most_common(60),
    }
    prive = {
        "attention": dire("Textes tapés par la personne. À lire pour trouver les blagues, "
                          "à ne citer dans le bilan qu'avec son accord (voir SKILL.md).",
                          "Text typed by the person. Read it to find the jokes; quote it in "
                          "the recap only as SKILL.md allows."),
        "prompts_courts_les_plus_repetes": repetes.most_common(40),
        "premier_prompt": court(lignes[0][1], 200),
        "exemples": {k: echantillon(v) for k, v in exemples.items()},
    }
    return stats, prive


# ------------------------------------------------------------ transcripts

def analyser_fichier(arg):
    """Lit un transcript de session. Ne décode que les lignes utiles : le reste
    (résultats d'outils, copies des requêtes) pèse des dizaines de Go."""
    chemin, debut_iso, fin_iso = arg
    r = {"outils": collections.Counter(), "modeles": collections.Counter(),
         "bash": collections.Counter(), "fichiers": collections.Counter(),
         "jetons": collections.Counter(), "interruptions": 0,
         "flatteries": 0, "excuses": 0, "commits": 0, "cout": 0.0,
         "lignes_plus": 0, "lignes_moins": 0, "reflexion_ms": 0,
         "tmin": None, "tmax": None, "reponses": 0, "jours": collections.Counter()}
    usages = {}
    cout = None
    try:
        f = open(chemin, "rb")
    except OSError:
        return r
    with f:
        for ligne in f:
            if ligne.startswith(b'{"parentUuid"'):
                if b'"type":"assistant"' in ligne:
                    try:
                        d = json.loads(ligne)
                    except ValueError:
                        continue
                    if d.get("type") != "assistant":
                        continue
                    ts = d.get("timestamp") or ""
                    if not (debut_iso <= ts[:19] < fin_iso):
                        continue
                    r["jours"][ts[:10]] += 1
                    if r["tmin"] is None or ts < r["tmin"]:
                        r["tmin"] = ts
                    if r["tmax"] is None or ts > r["tmax"]:
                        r["tmax"] = ts
                    m = d.get("message") or {}
                    r["reflexion_ms"] += d.get("thinkingDurationMs") or 0
                    if m.get("id"):
                        usages[m["id"]] = (m.get("model") or "?", m.get("usage") or {})
                    for bloc in m.get("content") or []:
                        if not isinstance(bloc, dict):
                            continue
                        if bloc.get("type") == "tool_use":
                            nom = bloc.get("name") or "?"
                            if nom.startswith("mcp__"):
                                nom = "MCP " + nom.split("__")[1]
                            r["outils"][nom] += 1
                            entree = bloc.get("input") or {}
                            if nom == "Bash":
                                cmd = (entree.get("command") or "").strip()
                                if re.search(r"\bgit commit\b", cmd):
                                    r["commits"] += 1
                                mot = re.match(r"(?:cd [^&;]+(?:&&|;)\s*)?(?:\w+=\S*\s+)*(?:sudo\s+)?([\w./-]+)(=?)", cmd)
                                if mot and not mot.group(2) and mot.group(1) not in MOTS_SHELL:
                                    r["bash"][os.path.basename(mot.group(1))[:20]] += 1
                            elif nom in ("Edit", "Write"):
                                p = entree.get("file_path")
                                if p:
                                    r["fichiers"][os.path.basename(p)] += 1
                        elif bloc.get("type") == "text":
                            t = bloc.get("text") or ""
                            if FLATTERIE.search(t[:400]):
                                r["flatteries"] += 1
                            if EXCUSE.search(t[:400]):
                                r["excuses"] += 1
                elif b"[Request interrupted by user" in ligne and len(ligne) < 6000:
                    r["interruptions"] += 1
            elif ligne.startswith(b'{"type":"cost-state"'):
                try:
                    cout = json.loads(ligne)
                except ValueError:
                    pass
    for modele, u in usages.values():
        r["reponses"] += 1
        r["modeles"][modele] += 1
        ecrit = u.get("cache_creation_input_tokens") or 0
        une_heure = (u.get("cache_creation") or {}).get("ephemeral_1h_input_tokens") or 0
        for sorte, n in (("entree", u.get("input_tokens") or 0), ("cache1h", min(une_heure, ecrit)),
                         ("cache5m", max(0, ecrit - une_heure)), ("cache_lu", u.get("cache_read_input_tokens") or 0),
                         ("sortie", u.get("output_tokens") or 0)):
            if n:
                r["jetons"][(modele, sorte)] += n
    if cout and r["reponses"]:
        r["cout"] = cout.get("totalCostUSD") or 0
        r["lignes_plus"] = cout.get("totalLinesAdded") or 0
        r["lignes_moins"] = cout.get("totalLinesRemoved") or 0
    return r


def analyser_transcripts(debut, fin):
    racine = os.path.join(CLAUDE, "projects")
    fichiers, sous_agents, octets = [], 0, 0
    for dossier, _, noms in os.walk(racine):
        for n in noms:
            if not n.endswith(".jsonl"):
                continue
            p = os.path.join(dossier, n)
            try:
                st = os.stat(p)
            except OSError:
                continue
            if st.st_mtime < debut.timestamp():
                continue
            fichiers.append(p)
            octets += st.st_size
            if "subagents" in p:
                sous_agents += 1
    if not fichiers:
        return None
    # les heures des transcripts sont en UTC
    decal = dt.datetime.now() - dt.datetime.utcnow()
    d_iso = (debut - decal).isoformat(timespec="seconds")
    f_iso = (fin - decal).isoformat(timespec="seconds")
    total = None
    fait = 0
    sys.stderr.write(dire("Lecture de %d transcripts (%.1f Go)…\n", "Reading %d transcripts (%.1f GB)…\n") % (len(fichiers), octets / 1e9))
    with Pool(max(1, (os.cpu_count() or 4) - 1)) as pool:
        for r in pool.imap_unordered(analyser_fichier, [(p, d_iso, f_iso) for p in fichiers], chunksize=16):
            fait += 1
            if fait % 1000 == 0:
                sys.stderr.write("  %d / %d\n" % (fait, len(fichiers)))
            if total is None:
                total = r
                continue
            for k, v in r.items():
                if isinstance(v, collections.Counter):
                    total[k].update(v)
                elif k == "tmin":
                    total[k] = min(x for x in (total[k], v) if x) if (total[k] or v) else None
                elif k == "tmax":
                    total[k] = max(x for x in (total[k], v) if x) if (total[k] or v) else None
                else:
                    total[k] += v
    sortes = collections.Counter()
    for (_, sorte), n in total["jetons"].items():
        sortes[sorte] += n
    total["sortie"], total["cache_lu"] = sortes["sortie"], sortes["cache_lu"]
    # Début réel de la période : quelques vieux transcripts isolés (moins de 0,05 % des réponses) ne
    # comptent pas, sinon le bilan annonce « depuis juin » pour des données qui démarrent en octobre.
    jours, vus = total.pop("jours"), 0
    for jour in sorted(jours):
        if vus + jours[jour] > sum(jours.values()) * 0.0005:
            total["tmin"] = jour
            break
        vus += jours[jour]
    usd, sans_tarif, voisins, detail = cout_claude(total["jetons"])
    return {
        "note": dire("Compté dans les transcripts encore sur le disque : de %s à %s. "
                     "Si cette période est plus courte que l'année, le dire dans le bilan.",
                     "Counted from the transcripts still on disk: %s to %s. "
                     "If that is shorter than the year, say so in the recap.")
                % ((total["tmin"] or "?")[:10], (total["tmax"] or "?")[:10]),
        "couvre_du": (total["tmin"] or "")[:10],
        "couvre_au": (total["tmax"] or "")[:10],
        "fichiers_lus": len(fichiers),
        "sous_agents_lances": sous_agents,
        "reponses_de_claude": total["reponses"],
        "appels_d_outils": sum(total["outils"].values()),
        "outils_top": total["outils"].most_common(20),
        "commandes_bash_top": total["bash"].most_common(20),
        "fichiers_les_plus_modifies": total["fichiers"].most_common(15),
        "modeles": total["modeles"].most_common(10),
        "jetons": {"total": sum(sortes.values()), "entree": sortes["entree"],
                   "ecriture_du_cache": sortes["cache5m"] + sortes["cache1h"],
                   "lecture_du_cache": sortes["cache_lu"], "sortie": sortes["sortie"]},
        "cout_au_tarif_api_usd": round(usd),
        "cout_note": dire("Ce que ces jetons auraient coûté facturés à l'API, au prix public. Ce n'est pas ce que la personne a payé.",
                          "What these tokens would have cost billed through the API at list price. Not what the person paid."),
        "cout_par_modele_usd": [[m, c] for m, c, _ in detail[:8]],
        "modeles_au_prix_de_la_version_d_avant": voisins,
        "jetons_sans_tarif_connu": sans_tarif,
        "jetons_ecrits_par_claude": total["sortie"],
        "equivalent_romans_ecrits": round(total["sortie"] * 0.75 / 90000, 1),
        "heures_de_reflexion": round(total["reflexion_ms"] / 3.6e6, 1),
        "git_commits": total["commits"],
        "lignes_ajoutees": total["lignes_plus"],
        "lignes_supprimees": total["lignes_moins"],
        "cout_selon_claude_code_usd": round(total["cout"]),
        "interruptions_par_la_personne": total["interruptions"],
        "fois_ou_claude_a_donne_raison": total["flatteries"],
        "fois_ou_claude_s_est_excuse": total["excuses"],
    }


# ---------------------------------------------------------- autres agents

def lire_codex(debut, fin):
    """Sessions Codex encore sur le disque : jetons par modèle et coût au tarif de l'API."""
    racine = os.path.join(HOME, ".codex", "sessions")
    if not os.path.isdir(racine):
        return None
    modeles, fichiers, usd, sans_tarif = collections.Counter(), 0, 0.0, 0
    jetons = collections.Counter()
    for dossier, _, noms in os.walk(racine):
        for n in noms:
            if not n.endswith(".jsonl"):
                continue
            p = os.path.join(dossier, n)
            try:
                if os.stat(p).st_mtime < debut.timestamp():
                    continue
                f = open(p, "rb")
            except OSError:
                continue
            modele, dernier = None, None
            with f:
                for ligne in f:
                    if b'"token_count"' in ligne and len(ligne) < 20000:
                        try:
                            dernier = (json.loads(ligne).get("payload") or {}).get("info", {}).get("total_token_usage") or dernier
                        except (ValueError, AttributeError):
                            pass
                    elif modele is None and b'"turn_context"' in ligne[:200]:
                        try:
                            modele = (json.loads(ligne).get("payload") or {}).get("model")
                        except ValueError:
                            pass
            if not dernier:
                continue
            fichiers += 1
            modele = modele or "?"
            modeles[modele] += 1
            entree, cache, sortie = dernier.get("input_tokens") or 0, dernier.get("cached_input_tokens") or 0, dernier.get("output_tokens") or 0
            cache = min(cache, entree)
            jetons["entree"] += entree - cache
            jetons["lecture_du_cache"] += cache
            jetons["sortie"] += sortie
            for motif, p_entree, p_cache, p_sortie in TARIFS_OPENAI:
                if re.match(motif, modele.lower()):
                    usd += ((entree - cache) * p_entree + cache * p_cache + sortie * p_sortie) / 1e6
                    break
            else:
                sans_tarif += entree + sortie
    if not fichiers:
        return None
    return {"note": dire("Sessions Codex encore sur le disque seulement. Les messages tapés dans Codex sont dans prompts.par_agent.",
                         "Only the Codex sessions still on disk. Messages typed into Codex are in prompts.by_agent."),
            "sessions_lues": fichiers, "modeles": modeles.most_common(6),
            "jetons": dict(jetons, total=sum(jetons.values())),
            "cout_au_tarif_api_usd": round(usd, 2), "jetons_sans_tarif_connu": sans_tarif}


def lire_cache_stats(debut, transcripts):
    """Les totaux que Claude Code tenait lui-même. Ils servent à remonter avant les transcripts :
    quand ceux-ci ont été effacés (30 jours par défaut), ce fichier garde les jetons par modèle."""
    chemin = os.path.join(CLAUDE, "stats-cache.json")
    try:
        s = json.load(open(chemin))
    except (OSError, ValueError):
        return None
    r = {"note": dire("Totaux tenus par Claude Code lui-même, toutes années confondues, arrêtés à calcule_le.",
                      "Totals kept by Claude Code itself, all years together, as of computed_on."),
         "calcule_le": s.get("lastComputedDate"),
         "premiere_session": (s.get("firstSessionDate") or "")[:10],
         "sessions": s.get("totalSessions"), "messages": s.get("totalMessages")}
    # Jetons d'avant les transcripts : seulement si ce fichier tient tout entier dans la période
    # demandée et s'arrête avant le premier transcript (sinon on compterait deux fois).
    premier, dernier = r["premiere_session"], r["calcule_le"] or ""
    du = (transcripts or {}).get("couvre_du") or ""
    if not (premier and dernier and premier >= debut.date().isoformat() and (not du or dernier < du)):
        return r
    jetons = collections.Counter()
    for modele, u in (s.get("modelUsage") or {}).items():
        jetons[(modele, "entree")] += u.get("inputTokens") or 0
        jetons[(modele, "sortie")] += u.get("outputTokens") or 0
        jetons[(modele, "cache_lu")] += u.get("cacheReadInputTokens") or 0
        jetons[(modele, "cache5m")] += u.get("cacheCreationInputTokens") or 0
    total = sum(jetons.values())
    if not total:
        return r
    usd, sans_tarif, _, _ = cout_claude(jetons)
    sortie = sum(n for (_, sorte), n in jetons.items() if sorte == "sortie")
    r["avant_les_transcripts"] = {
        "note": dire("Jetons comptés par Claude Code du %s au %s, avant les transcripts encore sur le disque. "
                     "À ajouter à ceux des transcripts. Entre les deux périodes, rien n'a été gardé : le dire.",
                     "Tokens counted by Claude Code from %s to %s, before the transcripts still on disk. "
                     "Add them to the transcripts' tokens. Nothing was kept between the two periods: say so.")
                % (premier, dernier),
        "couvre_du": premier, "couvre_au": dernier,
        "jetons": {"total": total, "sortie": sortie},
        "cout_au_tarif_api_usd": round(usd), "jetons_sans_tarif_connu": sans_tarif}
    t = (transcripts or {})
    if t.get("jetons", {}).get("total"):
        r["annee_connue"] = {
            "note": dire("Les deux périodes additionnées. C'est le chiffre à mettre en avant, avec les mois comptés.",
                         "Both periods added up. This is the figure to lead with, along with the months counted."),
            "periodes": [[premier, dernier], [t.get("couvre_du"), t.get("couvre_au")]],
            "jetons_total": total + t["jetons"]["total"],
            "jetons_ecrits_par_claude": sortie + (t.get("jetons_ecrits_par_claude") or 0),
            "cout_au_tarif_api_usd": round(usd) + round(t.get("cout_au_tarif_api_usd") or 0)}
    return r


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--annee", "--year", type=int, help=dire("année civile (défaut : l'année en cours)", "calendar year (default: this year)"))
    ap.add_argument("--depuis", "--since", help=dire("date de début AAAA-MM-JJ, à la place de --annee", "start date YYYY-MM-DD, instead of --year"))
    ap.add_argument("--rapide", "--fast", action="store_true", help=dire("ne lit pas les transcripts", "skip the transcripts"))
    ap.add_argument("--masquer-projets", "--hide-projects", action="store_true", dest="masquer",
                    help=dire("remplace les noms de projets par Projet 1, Projet 2…", "replace project names with Project 1, Project 2…"))
    ap.add_argument("--sortie", "--out", default="stats.json")
    args = ap.parse_args()
    debut, fin = periode(args)

    prompts, prive = analyser_prompts(tous_les_prompts(debut, fin), args.masquer)
    if not prompts:
        sys.exit(dire("Aucun prompt trouvé dans %s entre %s et %s.", "No prompt found in %s between %s and %s.") % (CLAUDE, debut.date(), fin.date()))
    transcripts = None if args.rapide else analyser_transcripts(debut, fin)
    resultat = {
        "periode": {"du": debut.date().isoformat(), "au": fin.date().isoformat()},
        "prompts": prompts,
        "transcripts": transcripts,
        "codex_sessions": lire_codex(debut, fin),
        "totaux_claude_code": lire_cache_stats(debut, transcripts),
        "matiere_privee": prive,
    }
    with open(args.sortie, "w", encoding="utf-8") as f:
        json.dump(en_anglais(resultat) if LANGUE == "en" else resultat, f, ensure_ascii=False, indent=1)
    print(dire("Écrit : %s (%d prompts, %d jours actifs)", "Wrote: %s (%d prompts, %d active days)") % (os.path.abspath(args.sortie), prompts["total"], prompts["jours_actifs"]))


if __name__ == "__main__":
    main()

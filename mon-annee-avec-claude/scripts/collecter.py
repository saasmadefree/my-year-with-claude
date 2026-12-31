#!/usr/bin/env python3
"""Compte une année d'agents de code en ligne de commande : Claude Code, Codex, Gemini CLI, OpenCode.
Counts a year of command-line coding agents: Claude Code, Codex, Gemini CLI, OpenCode.

Le script compte localement. Un agent distant peut recevoir les agrégats.
The script counts locally. A remote agent may receive the aggregates.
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
import shutil
import subprocess
import sys
from multiprocessing import Pool

# "fr" dans le skill français, "en" dans le skill anglais (my-year-with-claude) :
# noms des champs de stats.json et messages. Les chiffres sont les mêmes.
LANGUE = "fr"

HOME = os.path.expanduser("~")
CLAUDE = (os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(HOME, ".claude"))

# marques que Claude Code met à la place d'un collage ou d'une image
MARQUES = re.compile(r"\[(?:Pasted text|Image)[^\]]*\]", re.I)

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

# Petites phrases qui ouvrent les réponses de Claude. Liste fermée : rien d'autre n'est relevé.
TICS = {"Let me": r"let me\b", "Perfect": r"perfect\b", "Great": r"great\b", "Good question": r"(good|great) question",
        "Done": r"done\b", "Now": r"now\b", "Je vérifie": r"je vérifie", "Je regarde": r"je regarde", "Je lance": r"je lance",
        "Parfait": r"parfait\b", "Bonne question": r"bonne question", "C'est fait": r"c['’]est fait", "Trouvé": r"trouvé"}
TICS = {k: re.compile(v, re.I) for k, v in TICS.items()}

# Familles de réponses courtes. On compte la famille, jamais la phrase : stats.json ne contient
# aucun texte tapé. Le message entier doit être une de ces phrases, à la ponctuation près.
REPLIQUES = {
    "feu_vert": {"oui", "go", "ok", "okay", "vas-y", "vas y", "oui go", "ok go", "go go", "go go go", "d'accord", "dac", "fais-le", "fais le",
                 "oui vas-y", "oui fais", "oui stp", "oui merci", "allez", "let's go", "yes", "yep", "yeah", "y", "sure", "do it", "go ahead",
                 "yes please", "yes go", "lgtm", "sounds good", "proceed", "ok parfait", "ouais", "yes do it"},
    "relance": {"continue", "continuer", "encore", "suite", "la suite", "suivant", "et la suite", "reprends", "continue stp", "vas-y continue",
                "ok continue", "oui continue", "go on", "keep going", "next", "again", "resume", "continue please", "carry on", "finish"},
    "alors": {"alors", "et alors", "et donc", "alors c'est bon", "c'est bon", "c'est fini", "fini", "on a fini", "t'as fini", "tu as fini",
              "t'en es où", "où t'en es", "tu en es où", "ça avance", "ça donne quoi", "so", "well", "done", "finished", "are you done",
              "are we done", "status", "any update", "any news", "is it done", "how's it going", "you there", "still there"},
    "commit": {"commit", "push", "commit push", "commit et push", "commit + push", "commit and push", "push et commit", "push it", "merge",
               "deploy", "déploie", "déploie en prod", "deploy it", "ship it", "ship", "mets en prod", "met en prod", "pousse", "oui push",
               "oui commit"},
    "stop": {"non", "no", "nope", "stop", "arrête", "arrete", "wait", "attends", "annule", "cancel", "pause", "non non", "pas ça", "undo", "revert"},
    "merci": {"merci", "thanks", "thx", "thank you", "merci beaucoup", "merci claude", "thanks claude", "ty", "super merci", "parfait merci",
              "ok merci", "top merci", "perfect thanks"},
    "hein": {"quoi", "hein", "what", "huh", "pardon", "comment", "pourquoi", "why"},
}

# Commandes intégrées à Claude Code : leur nom est public. Les commandes perso ne sont pas relevées.
COMMANDES = {"/clear", "/compact", "/usage", "/login", "/logout", "/model", "/resume", "/cost", "/context", "/config", "/help", "/init", "/mcp",
             "/memory", "/permissions", "/review", "/status", "/agents", "/plugin", "/rewind", "/export", "/fast", "/loop", "/exit", "/doctor",
             "/ide", "/hooks", "/theme", "/vim", "/bug", "/effort", "/rename", "/tasks", "/stats", "/plan"}
# Outils et programmes publics : tout autre nom est rangé dans « autres ».
OUTILS = {"Bash", "Read", "Edit", "Write", "Grep", "Glob", "WebSearch", "WebFetch", "Task", "Agent", "Skill", "TodoWrite", "ToolSearch",
          "AskUserQuestion", "NotebookEdit", "MultiEdit", "Workflow", "Monitor", "ExitPlanMode", "EnterPlanMode", "SendMessage", "LSP",
          "TaskCreate", "TaskUpdate", "TaskOutput", "KillShell", "BashOutput", "LS"}
PROGRAMMES = {"git", "grep", "rg", "ls", "cat", "sed", "awk", "find", "npm", "npx", "pnpm", "yarn", "bun", "node", "python", "python3", "pip", "uv",
              "docker", "ssh", "curl", "gh", "make", "cargo", "go", "psql", "sqlite3", "head", "tail", "echo", "sleep", "rm", "mkdir", "cp", "mv",
              "jq", "ffmpeg", "open", "kill", "ps", "wc", "diff", "tsc", "vitest", "jest", "pytest", "eslint", "wrangler", "vercel", "supabase",
              "kubectl", "terraform", "ruby", "php", "java", "swift", "xcodebuild", "brew", "chmod", "tar", "rsync", "scp", "touch", "sort"}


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
    "exemples": "examples", "nuit": "night",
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
    "jetons_tous_agents": "tokens_all_agents", "autres_agents": "other_agents", "cout_par_agent_usd": "cost_by_agent_usd",
    "mois_comptes_claude_code": "claude_code_months_counted", "mois_de_la_periode": "months_in_period",
    "imprime": "printed", "hauteur_m": "height_m", "cases": "squares", "sur": "out_of",
    "sessions_compressees_non_lues": "compressed_sessions_unread", "a_faire": "to_do",
    "jetons_par_mois": "tokens_by_month", "cout_par_modele": "cost_by_model", "jour_record_jetons": "record_token_day",
    "prix_devines": "guessed_prices", "outils_connus": "known_tools", "programmes_connus": "known_programs",
    "tics_de_claude": "claude_opening_words", "heures_de_travail_de_claude": "hours_claude_worked",
    "heures_de_travail_par_jour": "hours_claude_worked_per_day", "jours_couverts": "days_covered",
    "commandes_refusees": "commands_refused", "memoires_effacees": "memory_wipes",
    "quota_atteint_heures": "limit_hit_hours", "quota_atteint_jours": "limit_hit_days",
    "repliques": "short_replies", "feu_vert": "green_light", "relance": "keep_going", "alors": "are_we_there_yet",
    "stop": "stop", "merci": "thanks", "hein": "huh", "point_d_interrogation_seul": "lone_question_mark",
    "commandes_integrees_top": "top_builtin_commands", "caracteres_tapes": "chars_typed", "romans_tapes": "novels_typed",
    "agacement_pct_par_heure": "annoyance_pct_by_hour", "pic_d_agacement": "annoyance_peak", "moyenne_pct": "average_pct",
    "messages_agaces": "annoyed_messages", "jurons_par_jour_semaine_lun_dim": "swearing_by_weekday_mon_sun",
    "cle": "key", "messages_un_vendredi_13": "messages_on_friday_13", "nuits_blanches": "all_nighters",
    "journee_la_plus_longue": "longest_day", "heures_actives_sur_24": "active_hours_out_of_24",
    "rafale_record": "record_burst", "messages_en_10_min": "messages_in_10_min", "quand": "when",
    "lettre": "letter", "mot": "word", "oppose": "opposite", "curseur": "slider", "mesure": "measure",
}


def en_anglais(x):
    if isinstance(x, dict):
        return {CHAMPS_EN.get(k, k): en_anglais(v) for k, v in x.items()}
    if isinstance(x, list) and any(isinstance(v, dict) for v in x):
        return [en_anglais(v) for v in x]
    return x


# Prix publics des API, en dollars par million de jetons : (entrée, sortie, lecture du cache).
# Écriture du cache : entrée × 1,25 (5 min) ou × 2 (1 h). Relevé le 31/12/2026 sur
# https://platform.claude.com/docs/en/about-claude/pricing
TARIFS_CLAUDE = {
    "fable-5-2": (8, 40, 0.2), "mythos-5-2": (8, 40, 0.2),
    "fable-5-1": (10, 50, 0.25), "mythos-5-1": (10, 50, 0.25), "fable-5": (10, 50, 1), "mythos-5": (10, 50, 1),
    "opus-5-6": (4, 20, 0.2), "opus-5-5": (4, 20, 0.2), "opus-5": (5, 25, 0.5), "opus-4-8": (5, 25, 0.5), "opus-4-7": (5, 25, 0.5),
    "opus-4-6": (5, 25, 0.5), "opus-4-5": (5, 25, 0.5), "opus-4-1": (15, 75, 1.5), "opus-4": (15, 75, 1.5),
    "sonnet-5-6": (2, 10, 0.1), "sonnet-5-5": (2, 10, 0.1), "sonnet-5": (2, 10, 0.2),
    "sonnet-4-6": (3, 15, 0.3), "sonnet-4-5": (3, 15, 0.3), "sonnet-4": (3, 15, 0.3),
    "haiku-5-5": (0.1, 0.5, 0.01), "haiku-5-5-long": (0.5, 2.5, 0.05), "haiku-4-5": (1, 5, 0.1),
}
# Haiku 5.5 change de prix quand la demande (cache compris) dépasse 100 000 jetons.
SEUIL_LONG = {"haiku-5-5": 100_000}
# OpenAI : (motif, entrée, entrée en cache, sortie), contexte court. Relevé le 31/12/2026 sur
# https://developers.openai.com/api/docs/pricing
TARIFS_OPENAI = [
    (r"^gpt-6\.3-astra", 8, 0.4, 40), (r"^gpt-6-astra", 10, 1, 50), (r"^gpt-6\.[12]-sol", 2, 0.1, 10), (r"^gpt-6-sol", 2, 0.2, 10),
    (r"^gpt-6\.1-terra", 1, 0.05, 5), (r"^gpt-6-luna", 0.1, 0.01, 0.5),
    (r"^gpt-5\.6-sol|^gpt-5\.6$", 5, 0.5, 30), (r"^gpt-5\.6-terra", 2, 0.2, 12), (r"^gpt-5\.6-luna", 0.2, 0.02, 1.2),
    (r"^gpt-5\.5", 5, 0.5, 30), (r"^gpt-5\.4-mini", 0.75, 0.075, 4.5), (r"^gpt-5\.4", 2.5, 0.25, 15),
    (r"^gpt-5\.(3-codex|2(-codex)?)", 1.75, 0.175, 14), (r"^gpt-5(\.1)?-codex", 1.25, 0.125, 10),
]

def tarif_claude(modele):
    """Rend (tarif, exact). Un modèle absent de la grille prend le prix de la version
    juste avant (fable-5-9 → fable-5-2), et c'est signalé dans stats.json."""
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


def paques(an):
    """Dimanche de Pâques (algorithme de Butcher)."""
    a, b, c = an % 19, an // 100, an % 100
    h = (19 * a + b - b // 4 - (b - (b + 8) // 25 + 1) // 3 + 15) % 30
    l = (32 + 2 * (b % 4) + 2 * (c // 4) - h - c % 4) % 7
    m = (a + 11 * h + 22 * l) // 451
    return dt.date(an, (h + l - 7 * m + 114) // 31, (h + l - 7 * m + 114) % 31 + 1)


def jours_speciaux(an):
    """Les jours où l'on est censé faire autre chose : {date: (clé, heure à partir de laquelle on compte)}."""
    j = {dt.date(an, 1, 1): ("nouvel_an", 0), dt.date(an, 2, 14): ("saint_valentin", 18), paques(an): ("paques", 0),
         dt.date(an, 5, 1): ("premier_mai", 0), dt.date(an, 10, 31): ("halloween", 18), dt.date(an, 12, 24): ("reveillon_noel", 18),
         dt.date(an, 12, 25): ("noel", 0), dt.date(an, 12, 31): ("reveillon_nouvel_an", 18)}
    if LANGUE == "fr":
        j.update({dt.date(an, 6, 21): ("fete_musique", 18), dt.date(an, 7, 14): ("quatorze_juillet", 0), dt.date(an, 8, 15): ("quinze_aout", 0)})
    else:
        jeudi = 1 + (3 - dt.date(an, 11, 1).weekday()) % 7 + 21  # quatrième jeudi de novembre
        j.update({dt.date(an, 7, 4): ("quatre_juillet", 0), dt.date(an, 11, jeudi): ("thanksgiving", 0)})
    return j


def type_de_codeur(total, nuit, mediane, fidelite, politesse):
    """Quatre lettres, à la façon des tests de personnalité. Mêmes seuils pour tout le monde : les codes se comparent.
    curseur : 0 à 100, 50 au seuil."""
    axes = []
    for valeur, seuil, haut, bas in (
            (100 * nuit / total, 15, dire("Nocturne", "Night"), dire("Jour", "Day")),
            (mediane, 80, dire("Long", "Wordy"), dire("Bref", "Brief")),
            (fidelite, 90, dire("Fidèle", "Faithful"), dire("Volage", "Cheater")),
            (100 * politesse / total, 3, dire("Poli", "Polite"), dire("Cash", "Rough"))):
        mot, autre = (haut, bas) if valeur >= seuil else (bas, haut)
        if haut == dire("Fidèle", "Faithful"):  # 90 à 100 % : l'échelle est serrée du côté fidèle
            curseur = 50 + 5 * (valeur - 90) if valeur >= 90 else valeur * 50 / 90
        else:
            curseur = min(96, 50 * valeur / seuil)
        axes.append({"lettre": mot[0], "mot": mot, "oppose": autre, "curseur": round(max(4, curseur if mot == haut else 100 - curseur)), "mesure": round(valeur, 1)})
    return {"code": "".join(a["lettre"] for a in axes), "axes": axes}


def analyser_prompts(lignes, citations=False):
    if not lignes:
        return None, None
    par_agent = collections.Counter()
    par_agent_mois = collections.defaultdict(collections.Counter)
    par_mois = collections.Counter()
    par_heure = [0] * 24
    par_jour_semaine = [0] * 7
    par_jour = collections.Counter()
    projets = collections.Counter()
    repetes = collections.Counter()
    lexique = collections.Counter()
    sessions = {}
    sessions_par_heure = collections.defaultdict(set)
    nuit_par_jour = collections.Counter()
    longueurs = []
    majuscules = points_excl = collages = questions = 0
    plus_long = (0, None)
    repliques = collections.Counter()
    commandes = collections.Counter()
    agace_heure, juron_jour = [0] * 24, [0] * 7
    heures_du_jour = collections.defaultdict(set)
    fetes = {}
    for an in {l[0].year for l in lignes}:
        fetes.update(jours_speciaux(an))
    alibis = collections.Counter()
    vendredi_13 = tapes = nuit_large = seul_point = 0

    for quand, texte, projet, session, colle, agent in lignes:
        jour = quand.date().isoformat()
        par_agent[agent] += 1
        par_agent_mois[agent][quand.strftime("%Y-%m")] += 1
        par_mois[quand.strftime("%Y-%m")] += 1
        par_heure[quand.hour] += 1
        par_jour_semaine[quand.weekday()] += 1
        par_jour[jour] += 1
        heures_du_jour[jour].add(quand.hour)
        nuit_large += quand.hour >= 22 or quand.hour < 5
        fete = fetes.get(quand.date())
        if fete and quand.hour >= fete[1]:
            alibis[(jour, fete[0])] += 1
        vendredi_13 += quand.day == 13 and quand.weekday() == 4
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
            mot = propre.split()[0]
            if mot in COMMANDES:
                commandes[mot] += 1
            continue
        longueurs.append(len(propre))
        if len(propre) > plus_long[0]:
            plus_long = (len(propre), jour)
        bas = propre.lower()
        if len(propre) <= 1000:  # au-delà, c'est presque toujours un collage
            tapes += len(propre)
        nu = re.sub(r"[\s.!?…,;:]+$", "", bas.replace("’", "'"))
        if not nu and "?" in bas:
            seul_point += 1
            repliques["hein"] += 1
        for famille, phrases in REPLIQUES.items():
            if nu in phrases:
                repliques[famille] += 1
                break
        if citations and bas in {"oui", "non", "continue", "encore", "merci", "alors ?", "yes", "no", "again", "thanks", "go on"}:
            repetes[bas] += 1
        lettres = [c for c in propre if c.isalpha()]
        crie = len(lettres) >= 8 and sum(c.isupper() for c in lettres) / len(lettres) > 0.8
        majuscules += crie
        if "!!" in propre:
            points_excl += 1
        if propre.endswith("?"):
            questions += 1
        # le lexique se lit sur ce qui est tapé, pas sur un journal collé
        tape = bas[:600]
        for cle, motif in LEXIQUE.items():
            if motif.search(tape):
                lexique[cle] += 1
        juron = LEXIQUE["gros_mots"].search(tape)
        juron_jour[quand.weekday()] += bool(juron)
        if juron or crie or "!!" in propre or LEXIQUE["ca_marche_pas"].search(tape):
            agace_heure[quand.hour] += 1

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

    # Agacement : part des messages de l'heure qui jurent, crient ou disent « toujours pas ».
    # Une heure presque vide ne veut rien dire : elle prend la moyenne de l'année.
    moyen = 100 * sum(agace_heure) / total
    agacement = [round(100 * a / n, 2) if n >= max(20, total * 0.004) else round(moyen, 2) for a, n in zip(agace_heure, par_heure)]
    pic = agacement.index(max(agacement))
    longue = max(heures_du_jour.items(), key=lambda kv: (len(kv[1]), kv[0]))
    rafale, k = (0, None), 0
    for i, l in enumerate(lignes):
        while (l[0] - lignes[k][0]).total_seconds() > 600:
            k += 1
        if i - k + 1 > rafale[0]:
            rafale = (i - k + 1, l[0].isoformat(timespec="minutes"))

    faux = {nom: dire("Projet %d", "Project %d") % (i + 1) for i, (nom, _) in enumerate(projets.most_common())}
    projets = collections.Counter({faux[k]: v for k, v in projets.items()})
    if marathon:
        marathon[3] = faux.get(marathon[3], "—")

    stats = {
        "total": total,
        "par_agent": dict(par_agent.most_common()),
        "agent_principal": par_agent.most_common(1)[0][0],
        "part_de_claude_pct": round(100 * par_agent.get("claude_code", 0) / total, 1),
        "messages_hors_claude": total - par_agent.get("claude_code", 0),
        "par_agent_par_mois": {a: dict(sorted(m.items())) for a, m in par_agent_mois.items()},
        "projets_masques": True,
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
        "longueur_mediane_caracteres": longueurs[len(longueurs) // 2] if longueurs else 0,
        "longueur_moyenne_caracteres": round(sum(longueurs) / len(longueurs)) if longueurs else 0,
        "prompts_de_moins_de_15_caracteres_pct": round(100 * sum(1 for x in longueurs if x < 15) / max(1, len(longueurs)), 1),
        "prompt_le_plus_long": {"caracteres": plus_long[0], "date": plus_long[1]},
        "avec_collage": collages,
        "en_majuscules": majuscules,
        "avec_double_point_exclamation": points_excl,
        "questions": questions,
        "lexique": dict(lexique),
        "repliques": dict(repliques.most_common()),
        "point_d_interrogation_seul": seul_point,
        "commandes_integrees_top": commandes.most_common(8),
        "caracteres_tapes": tapes,
        "romans_tapes": round(tapes / 500000, 1),
        "agacement_pct_par_heure": agacement,
        "pic_d_agacement": {"heure": pic, "pct": agacement[pic], "moyenne_pct": round(moyen, 2), "messages_agaces": sum(agace_heure)},
        "jurons_par_jour_semaine_lun_dim": juron_jour,
        "alibis": [{"cle": c, "date": j, "messages": n} for (j, c), n in sorted(alibis.items())],
        "messages_un_vendredi_13": vendredi_13,
        "nuits_blanches": sum(1 for h in heures_du_jour.values() if h >= {0, 1, 2, 3, 4, 5}),
        "journee_la_plus_longue": {"date": longue[0], "heures_actives_sur_24": len(longue[1])},
        "rafale_record": {"messages_en_10_min": rafale[0], "quand": rafale[1]},
        "type": type_de_codeur(total, nuit_large, longueurs[len(longueurs) // 2] if longueurs else 0,
                               100 * par_agent.most_common(1)[0][1] / total, lexique["politesse"]),
    }
    return stats, repetes.most_common(12) if citations else None


# ------------------------------------------------------------ transcripts

SORTES = ("entree", "cache5m", "cache1h", "cache_lu", "sortie")
LIMITE = re.compile(r"(hit|reached) your .{0,24}limit|limit reached", re.I)
HEURE = re.compile(rb'"timestamp":"([^"]+)"')


def lire_transcript(arg):
    """Lit un transcript de session. Ne décode que les lignes utiles : le reste
    (résultats d'outils, copies des requêtes) pèse des dizaines de Go.

    Rend les réponses par identifiant : une session reprise ou dérivée recopie les réponses
    d'avant dans un nouveau fichier, et seul l'identifiant permet de ne les compter qu'une fois."""
    chemin, debut_iso, fin_iso = arg
    r = {"messages": {}, "interruptions": set(), "refus": set(), "compactions": set(), "tours": set(), "limites": set(),
         "cout": 0.0, "lignes_plus": 0, "lignes_moins": 0}
    cout = None
    try:
        f = open(chemin, "rb")
    except OSError:
        return r

    def moment(ligne):
        """L'horodatage de la ligne, « ? » s'il manque, None s'il est hors période."""
        m = HEURE.search(ligne)
        if not m:
            return "?%s:%d" % (chemin, f.tell() if f.seekable() else id(ligne))
        ts = m.group(1).decode()
        return ts if debut_iso <= ts[:19] < fin_iso else None

    with f:
        for ligne in iter(f.readline, b""):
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
                    m = d.get("message") or {}
                    if d.get("isApiErrorMessage"):
                        if LIMITE.search(json.dumps(m.get("content"))):
                            r["limites"].add(ts[:13])
                        continue
                    # modèle, date, usage, outils, programmes, commits, flatteries, excuses, tics, réflexion
                    x = r["messages"].setdefault(m.get("id") or d.get("uuid") or ts, [None, ts, {}, [], [], 0, 0, 0, [], 0])
                    x[0], x[2] = m.get("model") or "?", m.get("usage") or {}
                    x[9] += d.get("thinkingDurationMs") or 0
                    for bloc in m.get("content") or []:
                        if not isinstance(bloc, dict):
                            continue
                        if bloc.get("type") == "tool_use":
                            nom = bloc.get("name") or "?"
                            if nom.startswith("mcp__"):
                                nom = "MCP " + nom.split("__")[1]
                            x[3].append(nom)
                            if nom == "Bash":
                                cmd = ((bloc.get("input") or {}).get("command") or "").strip()
                                x[5] += bool(re.search(r"\bgit commit\b", cmd))
                                mot = re.match(r"(?:cd [^&;]+(?:&&|;)\s*)?(?:\w+=\S*\s+)*(?:sudo\s+)?([\w./-]+)(=?)", cmd)
                                if mot and not mot.group(2) and os.path.basename(mot.group(1)) in PROGRAMMES:
                                    x[4].append(os.path.basename(mot.group(1)))
                        elif bloc.get("type") == "text":
                            t = (bloc.get("text") or "")[:400]
                            x[6] += bool(FLATTERIE.search(t))
                            x[7] += bool(EXCUSE.search(t))
                            x[8] += [k for k, motif in TICS.items() if motif.match(t)]
                elif b"[Request interrupted by user" in ligne and len(ligne) < 6000:
                    r["interruptions"].add(moment(ligne))
                elif b"doesn't want to proceed with this tool use" in ligne and len(ligne) < 6000:
                    r["refus"].add(moment(ligne))
                elif b'"subtype":"compact_boundary"' in ligne:
                    r["compactions"].add(moment(ligne))
                elif b'"subtype":"turn_duration"' in ligne:
                    ms = re.search(rb'"durationMs":(\d+)', ligne)
                    if ms and moment(ligne):
                        r["tours"].add((moment(ligne), int(ms.group(1))))
            elif ligne.startswith(b'{"type":"cost-state"'):
                try:
                    cout = json.loads(ligne)
                except ValueError:
                    pass
    for cle in ("interruptions", "refus", "compactions"):
        r[cle].discard(None)
    if cout and r["messages"]:
        r["cout"] = cout.get("totalCostUSD") or 0
        r["lignes_plus"] = cout.get("totalLinesAdded") or 0
        r["lignes_moins"] = cout.get("totalLinesRemoved") or 0
    return r


def additionner(messages):
    """Les totaux d'une suite de réponses, telles que lire_transcript les rend."""
    r = {"outils": collections.Counter(), "bash": collections.Counter(), "modeles": collections.Counter(), "tics": collections.Counter(),
         "jetons": collections.Counter(), "par_heure_utc": collections.Counter(), "reponses_par_jour": collections.Counter(),
         "reponses": 0, "commits": 0, "flatteries": 0, "excuses": 0, "reflexion_ms": 0}
    for modele, ts, u, outils, programmes, commits, flatteries, excuses, tics, reflexion in messages:
        r["reponses"] += 1
        r["modeles"][modele] += 1
        r["reponses_par_jour"][ts[:10]] += 1
        r["outils"].update(outils)
        r["bash"].update(programmes)
        r["tics"].update(tics)
        r["commits"] += commits
        r["flatteries"] += flatteries
        r["excuses"] += excuses
        r["reflexion_ms"] += reflexion
        entree, lu, ecrit = u.get("input_tokens") or 0, u.get("cache_read_input_tokens") or 0, u.get("cache_creation_input_tokens") or 0
        une_heure = min((u.get("cache_creation") or {}).get("ephemeral_1h_input_tokens") or 0, ecrit)
        for famille, seuil in SEUIL_LONG.items():
            if famille in modele and entree + lu + ecrit > seuil:
                modele = "claude-%s-long" % famille
        for sorte, n in zip(SORTES, (entree, ecrit - une_heure, une_heure, lu, u.get("output_tokens") or 0)):
            if n:
                r["jetons"][(modele, sorte)] += n
                r["par_heure_utc"][ts[:13]] += n
    return r


def analyser_fichier(arg):
    """Un transcript seul, totaux compris."""
    r = lire_transcript(arg)
    r.update(additionner(r["messages"].values()))
    r["interruptions"] = len(r["interruptions"])
    return r


def nom_modele(modele):
    """« claude-opus-5-5-20260101 » → « Opus 5.5 ». None pour un nom qui n'est pas un modèle public."""
    m = re.search(r"claude-(opus|sonnet|haiku|fable|mythos)-(\d{1,2})(?:-(\d{1,2}))?(?!\d)", modele.lower())
    if m:
        return "%s %s%s" % (m.group(1).capitalize(), m.group(2), "." + m.group(3) if m.group(3) else "")
    m = re.match(r"(gpt-\d(?:\.\d+)?)(?:-(codex|astra|sol|terra|luna|mini))?$|(gemini-\d(?:\.\d+)?-(?:pro|flash|flash-lite))", modele.lower())
    if not m:
        return None
    if m.group(3):
        return m.group(3).replace("-", " ").title()
    return m.group(1).upper() + (" " + m.group(2).capitalize() if m.group(2) else "")


def par_modele(detail):
    """[(modèle, dollars, jetons)] → [["Opus 5.5", dollars, jetons]], noms publics seulement, le reste dans « autres »."""
    dollars, nombres = collections.Counter(), collections.Counter()
    for modele, usd, n in detail:
        nom = nom_modele(modele) or dire("autres", "others")
        dollars[nom] += usd
        nombres[nom] += n
    return [[k, round(v), nombres[k]] for k, v in dollars.most_common(6)]


def publics(compteur, permis, n=12):
    """Ne garde que les noms publics ; les serveurs MCP deviennent « MCP », le reste « autres »."""
    r = collections.Counter()
    for nom, v in compteur.items():
        r[nom if nom in permis else "MCP" if nom.startswith("MCP ") else dire("autres", "others")] += v
    return r.most_common(n)


def en_local(heure_utc, decal):
    return dt.datetime.fromisoformat(heure_utc + ":00:00") + decal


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
            fichiers.append((st.st_size, p))
            octets += st.st_size
            if "subagents" in p:
                sous_agents += 1
    if not fichiers:
        return None
    # les heures des transcripts sont en UTC
    decal = dt.timedelta(seconds=round((dt.datetime.now() - dt.datetime.utcnow()).total_seconds()))
    d_iso = (debut - decal).isoformat(timespec="seconds")
    f_iso = (fin - decal).isoformat(timespec="seconds")
    sys.stderr.write(dire("Lecture de %d transcripts (%.1f Go)…\n", "Reading %d transcripts (%.1f GB)…\n") % (len(fichiers), octets / 1e9))
    fichiers.sort(reverse=True)  # les gros d'abord : aucun cœur n'attend le dernier fichier
    vus, ensembles = {}, {k: set() for k in ("interruptions", "refus", "compactions", "tours", "limites")}
    sommes = collections.Counter()
    with Pool(max(1, (os.cpu_count() or 4) - 1)) as pool:
        for r in pool.imap_unordered(lire_transcript, [(p, d_iso, f_iso) for _, p in fichiers], chunksize=4):
            for cle, x in r["messages"].items():
                vus.setdefault(cle, x)
            for k, e in ensembles.items():
                e |= r[k]
            for k in ("cout", "lignes_plus", "lignes_moins"):
                sommes[k] += r[k]
    if not vus:
        return None
    total = additionner(vus.values())
    sortes = collections.Counter()
    for (_, sorte), n in total["jetons"].items():
        sortes[sorte] += n
    # Début réel de la période : quelques vieux transcripts isolés (moins de 0,05 % des réponses) ne
    # comptent pas, sinon le bilan annonce « depuis juin » pour des données qui démarrent en octobre.
    jours, cumul, du = total["reponses_par_jour"], 0, min(total["reponses_par_jour"])
    for jour in sorted(jours):
        if cumul + jours[jour] > total["reponses"] * 0.0005:
            du = jour
            break
        cumul += jours[jour]
    au = max(jours)
    duree = (dt.date.fromisoformat(au) - dt.date.fromisoformat(du)).days + 1
    par_mois, par_jour = collections.Counter(), collections.Counter()
    for h, n in total["par_heure_utc"].items():
        jour = en_local(h, decal).date().isoformat()
        par_mois[jour[:7]] += n
        par_jour[jour] += n
    record = par_jour.most_common(1)[0] if par_jour else (None, 0)
    travail = sum(ms for _, ms in ensembles["tours"]) / 3.6e6
    usd, sans_tarif, voisins, detail = cout_claude(total["jetons"])
    return {
        "note": dire("Compté dans les transcripts encore sur le disque : de %s à %s. "
                     "Si cette période est plus courte que l'année, le dire dans le bilan.",
                     "Counted from the transcripts still on disk: %s to %s. "
                     "If that is shorter than the year, say so in the recap.") % (du, au),
        "couvre_du": du,
        "couvre_au": au,
        "fichiers_lus": len(fichiers),
        "sous_agents_lances": sous_agents,
        "reponses_de_claude": total["reponses"],
        "appels_d_outils": sum(total["outils"].values()),
        "outils_connus": publics(total["outils"], OUTILS),
        "programmes_connus": total["bash"].most_common(10),
        "tics_de_claude": total["tics"].most_common(),
        "jetons": {"total": sum(sortes.values()), "entree": sortes["entree"],
                   "ecriture_du_cache": sortes["cache5m"] + sortes["cache1h"],
                   "lecture_du_cache": sortes["cache_lu"], "sortie": sortes["sortie"]},
        "jetons_par_mois": dict(sorted(par_mois.items())),
        "jour_record_jetons": {"date": record[0], "jetons": record[1]},
        "cout_au_tarif_api_usd": round(usd),
        "cout_note": dire("Ce que ces jetons auraient coûté facturés à l'API, au prix public. Ce n'est pas ce que la personne a payé.",
                          "What these tokens would have cost billed through the API at list price. Not what the person paid."),
        "cout_par_modele": par_modele(detail),
        "prix_devines": bool(voisins),
        "jetons_sans_tarif_connu": sans_tarif,
        "jetons_ecrits_par_claude": sortes["sortie"],
        "equivalent_romans_ecrits": round(sortes["sortie"] * 0.75 / 90000, 1),
        "heures_de_reflexion": round(total["reflexion_ms"] / 3.6e6, 1),
        "heures_de_travail_de_claude": round(travail),
        "heures_de_travail_par_jour": round(travail / duree, 1),
        "jours_couverts": duree,
        "git_commits": total["commits"],
        "lignes_ajoutees": sommes["lignes_plus"],
        "lignes_supprimees": sommes["lignes_moins"],
        "cout_selon_claude_code_usd": round(sommes["cout"]),
        "interruptions_par_la_personne": len(ensembles["interruptions"]),
        "commandes_refusees": len(ensembles["refus"]),
        "fois_ou_claude_a_donne_raison": total["flatteries"],
        "fois_ou_claude_s_est_excuse": total["excuses"],
        "memoires_effacees": len(ensembles["compactions"]),
        "quota_atteint_heures": len(ensembles["limites"]),
        "quota_atteint_jours": len({h[:10] for h in ensembles["limites"]}),
    }


# ---------------------------------------------------------- autres agents

def ouvre_zst():
    """Codex compresse ses vieilles sessions en .jsonl.zst. Rend la façon de les lire sur cette machine, ou None."""
    try:
        from compression import zstd  # Python 3.14 et plus
        return "python"
    except ImportError:
        pass
    try:
        import zstandard  # noqa: F401
        return "zstandard"
    except ImportError:
        pass
    if shutil.which("zstd"):
        return "zstd"
    if shutil.which("node"):
        essai = subprocess.run(["node", "-e", "process.exit(require('zlib').zstdDecompressSync ? 0 : 1)"], capture_output=True)
        if essai.returncode == 0:
            return "node"
    return None


def contenu(chemin, moyen):
    if not chemin.endswith(".zst"):
        with open(chemin, "rb") as f:
            return f.read()
    if moyen == "python":
        from compression import zstd
        with zstd.open(chemin, "rb") as f:
            return f.read()
    if moyen == "zstandard":
        import zstandard
        with open(chemin, "rb") as f:
            return zstandard.ZstdDecompressor().stream_reader(f).read()
    if moyen == "zstd":
        return subprocess.run(["zstd", "-dcq", chemin], capture_output=True).stdout
    return subprocess.run(["node", "-e", "const z=require('zlib'),f=require('fs');f.writeSync(1,z.zstdDecompressSync(f.readFileSync(process.argv[1])))", chemin],
                          capture_output=True).stdout


def lire_session_codex(arg):
    """Une session Codex : la liste de ses appels (heure UTC, modèle, entrée, cache, sortie).

    Le compteur total d'une session reprise ou dérivée part de celui de sa mère : le lire à la fin
    compterait la mère deux fois. On additionne donc les appels un à un."""
    chemin, moyen, debut_iso, fin_iso = arg
    appels, modele, avant = [], "?", None
    try:
        brut = contenu(chemin, moyen)
    except (OSError, ValueError, EOFError):
        return appels
    for ligne in brut.split(b"\n"):
        if b'"token_count"' in ligne and len(ligne) < 20000:
            try:
                d = json.loads(ligne)
                info = (d.get("payload") or {}).get("info") or {}
                total, u = info["total_token_usage"]["total_tokens"], info["last_token_usage"]
            except (ValueError, KeyError, TypeError, AttributeError):
                continue
            ts = d.get("timestamp") or ""
            if total == avant or not debut_iso <= ts[:19] < fin_iso:  # même total : la ligne est répétée
                continue
            avant = total
            entree = u.get("input_tokens") or 0
            appels.append((ts[:13], modele, entree, min(u.get("cached_input_tokens") or 0, entree), u.get("output_tokens") or 0))
        elif b'"turn_context"' in ligne[:200]:
            try:
                modele = (json.loads(ligne).get("payload") or {}).get("model") or modele
            except ValueError:
                pass
    return appels


def cout_openai(modele, entree, cache, sortie):
    for motif, p_entree, p_cache, p_sortie in TARIFS_OPENAI:
        if re.match(motif, modele.lower()):
            return ((entree - cache) * p_entree + cache * p_cache + sortie * p_sortie) / 1e6
    return None


def lire_codex(debut, fin):
    """Sessions Codex sur le disque, compressées ou non : jetons par mois, par modèle, et coût au tarif de l'API."""
    base = (os.environ.get("CODEX_HOME") or os.path.join(HOME, ".codex"))
    fichiers = []
    for racine in ("sessions", "archived_sessions"):
        for dossier, _, noms in os.walk(os.path.join(base, racine)):
            for n in noms:
                p = os.path.join(dossier, n)
                try:
                    if n.endswith((".jsonl", ".jsonl.zst")) and os.stat(p).st_mtime >= debut.timestamp():
                        fichiers.append((os.stat(p).st_size, p))
                except OSError:
                    continue
    if not fichiers:
        return None
    moyen = ouvre_zst() if any(p.endswith(".zst") for _, p in fichiers) else None
    lisibles = sorted((x for x in fichiers if moyen or not x[1].endswith(".zst")), reverse=True)
    decal = dt.timedelta(seconds=round((dt.datetime.now() - dt.datetime.utcnow()).total_seconds()))
    bornes = [(b - decal).isoformat(timespec="seconds") for b in (debut, fin)]
    sys.stderr.write(dire("Lecture de %d sessions Codex…\n", "Reading %d Codex sessions…\n") % len(lisibles))
    vus, sessions = set(), 0
    jetons, mois = collections.Counter(), collections.Counter()
    dollars, nombres = collections.Counter(), collections.Counter()
    usd, sans_tarif = 0.0, 0
    with Pool(max(1, (os.cpu_count() or 4) - 1)) as pool:
        for appels in pool.imap_unordered(lire_session_codex, [(p, moyen, *bornes) for _, p in lisibles], chunksize=4):
            sessions += bool(appels)
            for heure, modele, entree, cache, sortie in appels:
                # une session dérivée peut recopier les appels de sa mère : deux gros appels identiques au jeton près n'en font qu'un
                empreinte = (entree, cache, sortie)
                if entree > 5000:
                    if empreinte in vus:
                        continue
                    vus.add(empreinte)
                jetons["entree"] += entree - cache
                jetons["lecture_du_cache"] += cache
                jetons["sortie"] += sortie
                mois[en_local(heure, decal).strftime("%Y-%m")] += entree + sortie
                prix = cout_openai(modele, entree, cache, sortie)
                if prix is None:
                    sans_tarif += entree + sortie
                else:
                    usd += prix
                nom = nom_modele(modele) or dire("autres", "others")
                dollars[nom] += prix or 0
                nombres[nom] += entree + sortie
    non_lues = len(fichiers) - len(lisibles)
    return {"note": dire("Jetons des sessions Codex sur le disque. Les messages tapés dans Codex sont dans prompts.par_agent.",
                         "Tokens of the Codex sessions on disk. Messages typed into Codex are in prompts.by_agent."),
            "sessions_lues": sessions, "sessions_compressees_non_lues": non_lues,
            "a_faire": dire("%d sessions Codex sont compressées et n'ont pas pu être lues : installer zstd (brew install zstd, apt install zstd) puis relancer.",
                            "%d Codex sessions are compressed and could not be read: install zstd (brew install zstd, apt install zstd), then run again.") % non_lues if non_lues else None,
            "jetons": dict(jetons, total=sum(jetons.values())), "jetons_par_mois": dict(sorted(mois.items())),
            "cout_par_modele": [[k, round(v), nombres[k]] for k, v in dollars.most_common(6)],
            "cout_au_tarif_api_usd": round(usd, 2), "jetons_sans_tarif_connu": sans_tarif}


def lire_gemini(debut, fin):
    """Gemini CLI : ~/.gemini/tmp/<projet>/chats/session-*.json, jetons notés réponse par réponse."""
    jetons, mois, vus = collections.Counter(), collections.Counter(), set()
    racine = os.path.join(HOME, ".gemini", "tmp")
    for dossier, _, noms in os.walk(racine):
        if os.path.basename(dossier) != "chats":
            continue
        for n in noms:
            try:
                texte = open(os.path.join(dossier, n), encoding="utf-8", errors="replace").read()
                messages = [json.loads(l) for l in texte.splitlines() if l.strip()] if n.endswith(".jsonl") else json.loads(texte).get("messages") or []
            except (OSError, ValueError, AttributeError):
                continue
            for m in messages:
                try:
                    u = m.get("tokens") or {}
                    quand = dt.datetime.fromisoformat(m["timestamp"].replace("Z", "+00:00")).astimezone().replace(tzinfo=None)
                except (ValueError, KeyError, TypeError, AttributeError):
                    continue
                if not u or not debut <= quand < fin or m.get("id") in vus:
                    continue
                vus.add(m.get("id"))
                entree, cache = u.get("input") or 0, u.get("cached") or 0
                sortie = (u.get("output") or 0) + (u.get("thoughts") or 0)
                jetons.update({"entree": max(0, entree - cache), "lecture_du_cache": cache, "sortie": sortie})
                mois[quand.strftime("%Y-%m")] += max(entree, cache) + sortie
    total = sum(jetons.values())
    return {"jetons": dict(jetons, total=total), "jetons_par_mois": dict(sorted(mois.items())), "cout_au_tarif_api_usd": 0, "jetons_sans_tarif_connu": total} if total else None


def lire_opencode(debut, fin):
    """OpenCode note lui-même les jetons et le coût de chaque réponse."""
    import sqlite3
    chemin = os.path.join(HOME, ".local", "share", "opencode", "opencode.db")
    if not os.path.exists(chemin):
        return None
    try:
        base = sqlite3.connect("file:%s?mode=ro" % chemin, uri=True)
        rangs = base.execute("select time_created, data from message where json_extract(data, '$.role') = 'assistant'").fetchall()
        base.close()
    except sqlite3.Error:
        return None
    jetons, mois, usd = collections.Counter(), collections.Counter(), 0.0
    for ts, brut in rangs:
        try:
            d = json.loads(brut)
            quand, u = dt.datetime.fromtimestamp(ts / 1000), d.get("tokens") or {}
        except (ValueError, TypeError, OSError):
            continue
        if not debut <= quand < fin:
            continue
        c = u.get("cache") or {}
        part = {"entree": u.get("input") or 0, "ecriture_du_cache": c.get("write") or 0, "lecture_du_cache": c.get("read") or 0,
                "sortie": (u.get("output") or 0) + (u.get("reasoning") or 0)}
        jetons.update(part)
        mois[quand.strftime("%Y-%m")] += sum(part.values())
        usd += d.get("cost") or 0
    total = sum(jetons.values())
    return {"jetons": dict(jetons, total=total), "jetons_par_mois": dict(sorted(mois.items())), "cout_au_tarif_api_usd": round(usd, 2), "jetons_sans_tarif_connu": 0} if total else None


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


def mois_de(du, au):
    if not du or not au:
        return set()
    a, m = int(du[:4]), int(du[5:7])
    r = set()
    while "%d-%02d" % (a, m) <= au[:7]:
        r.add("%d-%02d" % (a, m))
        a, m = a + m // 12, m % 12 + 1
    return r


def tous_agents(transcripts, cache, autres, debut, fin):
    """Les jetons de tous les agents réunis : le chiffre à mettre en avant."""
    t, connue, avant = transcripts or {}, (cache or {}).get("annee_connue"), (cache or {}).get("avant_les_transcripts")
    par_agent = {}
    if connue:
        par_agent["claude_code"] = [connue["jetons_total"], connue["cout_au_tarif_api_usd"]]
    elif t.get("jetons", {}).get("total"):
        par_agent["claude_code"] = [t["jetons"]["total"], t["cout_au_tarif_api_usd"]]
    elif avant:
        par_agent["claude_code"] = [avant["jetons"]["total"], avant["cout_au_tarif_api_usd"]]
    periodes = (connue or {}).get("periodes") or [[(t or avant or {}).get("couvre_du"), (t or avant or {}).get("couvre_au")]]
    for nom, a in autres.items():
        if a:
            par_agent[nom] = [a["jetons"]["total"], round(a["cout_au_tarif_api_usd"])]
    total = sum(n for n, _ in par_agent.values())
    if not total:
        return None
    mois = set().union(*(mois_de(a, b) for a, b in periodes))
    # 0,75 mot par jeton, 500 mots par page, recto verso, une feuille = 0,1 mm
    pages = total * 0.75 / 500
    return {
        "total": total, "cout_au_tarif_api_usd": sum(c for _, c in par_agent.values()),
        "par_agent": {k: v[0] for k, v in sorted(par_agent.items(), key=lambda kv: -kv[1][0])},
        "cout_par_agent_usd": {k: v[1] for k, v in par_agent.items()},
        "mois_comptes_claude_code": len(mois), "mois_de_la_periode": len(mois_de(debut.date().isoformat(), (fin - dt.timedelta(seconds=1)).date().isoformat())),
        "imprime": {"pages": round(pages), "hauteur_m": round(pages / 2 * 0.0001, 2),
                    "note": dire("Une feuille recto verso, 500 mots par page, 0,1 mm d'épaisseur.", "Printed on both sides, 500 words a page, 0.1 mm a sheet.")},
    }


def bingo(p, t, jetons):
    """Les 16 cases, dans l'ordre de la grille. Mêmes règles pour tout le monde : les scores se comparent."""
    t, lex = t or {}, p["lexique"]
    alibis = {a["cle"]: a["messages"] for a in p["alibis"]}
    regles = [
        ("noel", alibis.get("noel", 0) > 0), ("nuit_blanche", p["nuits_blanches"] > 0),
        ("majuscules", p["en_majuscules"] > 0), ("milliard", ((jetons or {}).get("total") or 0) >= 1e9),
        ("toujours_pas", lex.get("ca_marche_pas", 0) >= 50), ("dix_claude", p["sessions_en_meme_temps_record"] and p["sessions_en_meme_temps_record"]["sessions"] >= 10),
        ("vacances", p["plus_longue_pause_jours"]["jours"] >= 7), ("merci", lex.get("politesse", 0) >= 100),
        ("quota", t.get("quota_atteint_heures", 0) > 0), ("infidele", sum(1 for n in p["par_agent"].values() if n >= 10) > 1),
        ("juron", lex.get("gros_mots", 0) > 0), ("amnesie", t.get("memoires_effacees", 0) >= 10),
        ("hein", p["point_d_interrogation_seul"] > 0), ("serie_30", p["plus_longue_serie_jours"]["jours"] >= 30),
        ("commits", t.get("git_commits", 0) >= 1000), ("dimanche", p["par_jour_semaine_lun_dim"][6] <= 0.03 * p["total"]),
    ]
    return {"cases": [[cle, bool(ok)] for cle, ok in regles], "score": sum(1 for _, ok in regles if ok), "sur": len(regles)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--annee", "--year", type=int, help=dire("année civile (défaut : l'année en cours)", "calendar year (default: this year)"))
    ap.add_argument("--depuis", "--since", help=dire("date de début AAAA-MM-JJ, à la place de --annee", "start date YYYY-MM-DD, instead of --year"))
    ap.add_argument("--rapide", "--fast", action="store_true", help=dire("ne lit pas les transcripts", "skip the transcripts"))
    ap.add_argument("--masquer-projets", "--hide-projects", action="store_true", dest="masquer",
                    help=dire("remplace les noms de projets par Projet 1, Projet 2…", "replace project names with Project 1, Project 2…"))
    ap.add_argument("--citations", "--quotes", metavar="FILE",
                    help=dire("phrases génériques filtrées dans un fichier privé neuf", "filtered generic phrases in a new private file"))
    ap.add_argument("--sortie", "--out", default="stats.json")
    args = ap.parse_args()
    debut, fin = periode(args)

    prompts, prive = analyser_prompts(tous_les_prompts(debut, fin), bool(args.citations))
    if not prompts:
        sys.exit(dire("Aucun prompt trouvé dans %s entre %s et %s.", "No prompt found in %s between %s and %s.") % (CLAUDE, debut.date(), fin.date()))
    transcripts = None if args.rapide else analyser_transcripts(debut, fin)
    cache = lire_cache_stats(debut, transcripts)
    codex = lire_codex(debut, fin)
    autres = {"codex": codex, "gemini_cli": lire_gemini(debut, fin), "opencode": lire_opencode(debut, fin)}
    jetons = tous_agents(transcripts, cache, autres, debut, fin)
    resultat = {
        "periode": {"du": debut.date().isoformat(), "au": fin.date().isoformat()},
        "prompts": prompts,
        "jetons_tous_agents": jetons,
        "bingo": bingo(prompts, transcripts, jetons),
        "transcripts": transcripts,
        "codex_sessions": codex,
        "autres_agents": {k: v for k, v in autres.items() if v and k != "codex"},
        "totaux_claude_code": cache,
    }
    if codex and codex["a_faire"]:
        print(codex["a_faire"])
    if args.citations:
        if os.path.realpath(args.citations) == os.path.realpath(args.sortie):
            ap.error("Choose two different files")
        fd = os.open(args.citations, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(prive, f, ensure_ascii=False)
    with open(args.sortie, "w", encoding="utf-8") as f:
        json.dump(en_anglais(resultat) if LANGUE == "en" else resultat, f, ensure_ascii=False, indent=1)
    print(dire("Écrit : %s (%d prompts, %d jours actifs)", "Wrote: %s (%d prompts, %d active days)") % (os.path.abspath(args.sortie), prompts["total"], prompts["jours_actifs"]))


if __name__ == "__main__":
    main()

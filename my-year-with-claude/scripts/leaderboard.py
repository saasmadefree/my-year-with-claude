#!/usr/bin/env python3
"""Prépare le lien vers les classements de saasmadefree.com/en/tokens/.

Lit stats.json (écrit par collecter.py), montre les chiffres et affiche un lien. Le script
n'envoie rien : les chiffres sont dans la fin du lien, après le #, que le navigateur garde
pour lui. La page les affiche, et ne publie qu'après un clic et une connexion avec X.

Dans le lien : total de jetons, coût au tarif de l'API, mois comptés, agent principal,
messages, jours d'affilée, nuits blanches, « ça marche pas » et cases du bingo. Ni message,
ni projet, ni nom de fichier.

  python3 classement.py stats.json
"""
import glob
import importlib.util
import json
import os
import sys
import urllib.parse

LANGUE = "en"
ADRESSE = "https://saasmadefree.com/en/tokens/"


def dire(fr, en):
    return fr if LANGUE == "fr" else en


def en_francais(x):
    """stats.json anglais → clés françaises, d'après la table du collecteur voisin."""
    ici = os.path.dirname(os.path.abspath(__file__))
    chemin = next(iter(glob.glob(os.path.join(ici, "collect*.py"))), None)
    if not chemin:
        return x
    spec = importlib.util.spec_from_file_location("collecteur", chemin)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    inverse = {v: k for k, v in m.CHAMPS_EN.items()}

    def tr(v):
        if isinstance(v, dict):
            return {inverse.get(k, k): tr(w) for k, w in v.items()}
        if isinstance(v, list):
            return [tr(w) for w in v]
        return v
    return tr(x)


def mois_entre(du, au):
    if not du or not au:
        return set()
    a, b = (int(du[:4]), int(du[5:7])), (int(au[:4]), int(au[5:7]))
    mois = set()
    while a <= b:
        mois.add(a)
        a = (a[0] + (a[1] == 12), a[1] % 12 + 1)
    return mois


def score(stats):
    """Les mêmes totaux que le bilan met en avant, un par classement. Un chiffre inconnu est absent."""
    s = stats if "periode" in stats else en_francais(stats)
    t = s.get("transcripts") or {}
    cache = s.get("totaux_claude_code") or {}
    connue = cache.get("annee_connue")
    avant = cache.get("avant_les_transcripts")
    if connue:
        jetons, cout = connue["jetons_total"], connue["cout_au_tarif_api_usd"]
        periodes = connue["periodes"]
    elif t.get("jetons", {}).get("total"):
        jetons, cout = t["jetons"]["total"], t.get("cout_au_tarif_api_usd") or 0
        periodes = [[t.get("couvre_du"), t.get("couvre_au")]]
    elif avant:
        jetons, cout = avant["jetons"]["total"], avant.get("cout_au_tarif_api_usd") or 0
        periodes = [[avant.get("couvre_du"), avant.get("couvre_au")]]
    else:
        jetons, cout, periodes = 0, 0, []
    codex = s.get("codex_sessions") or {}
    jetons_codex = (codex.get("jetons") or {}).get("total") or 0
    autres = [a for a in (s.get("autres_agents") or {}).values() if a]  # Gemini CLI, OpenCode
    jetons_autres = sum(a["jetons"]["total"] for a in autres)
    total = jetons + jetons_codex + jetons_autres
    mois = set()
    for du, au in periodes:
        mois |= mois_entre(du, au)
    for a in [codex] + autres:  # un mois passé seulement avec un autre agent compte aussi
        mois |= {(int(m[:4]), int(m[5:7])) for m in a.get("jetons_par_mois") or {}}
    agent = "claude-code"
    if total and jetons_codex / total >= 0.5:
        agent = "codex"
    elif total and (jetons_codex + jetons_autres) / total >= 0.1:
        agent = "mixed"
    sc = {"tokens": int(total), "costUsd": int(round(cout + sum(a.get("cout_au_tarif_api_usd") or 0 for a in [codex] + autres))),
          "months": max(1, min(12, len(mois))), "agent": agent, "lang": LANGUE}
    p = s.get("prompts") or {}
    for cle, valeur in (("messages", p.get("total")), ("streak", (p.get("plus_longue_serie_jours") or {}).get("jours")),
                        ("nights", p.get("nuits_blanches")), ("broken", (p.get("lexique") or {}).get("ca_marche_pas")),
                        ("bingo", (s.get("bingo") or {}).get("score"))):
        if valeur is not None:
            sc[cle] = int(valeur)
    return sc


def lien(sc, origine="skill"):
    """L'adresse du classement, avec les chiffres après le # (le navigateur ne les envoie pas)."""
    suivi = {"utm_source": origine, "utm_medium": "referral", "utm_campaign": "my-year-with-claude", "utm_content": "leaderboard"}
    chiffres = {k: v for k, v in sc.items() if k != "lang"}
    return "%s?%s#join=1&%s" % (ADRESSE, urllib.parse.urlencode(suivi), urllib.parse.urlencode(chiffres))


def main():
    chemin = next((a for a in sys.argv[1:] if not a.startswith("--")), "stats.json")
    with open(chemin, encoding="utf-8") as f:
        sc = score(json.load(f))
    if not sc["tokens"]:
        sys.exit(dire("Aucun jeton compté dans %s : pas de classement.", "No tokens counted in %s: no leaderboard.") % chemin)
    print(json.dumps(sc, indent=1))
    print(dire("Rien n'est parti. Ouvre ce lien : la page montre ces chiffres, et ne les publie qu'après ta connexion avec X.\n%s",
               "Nothing was sent. Open this link: the page shows these numbers, and publishes them only after you sign in with X.\n%s") % lien(sc))


if __name__ == "__main__":
    main()

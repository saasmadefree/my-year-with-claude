#!/usr/bin/env python3
"""Envoie le total de jetons au classement de saasmadefree.com/en/tokens/.

Lit stats.json (écrit par collecter.py), montre ce qui partirait, et n'envoie rien sans
--envoyer. Partent seulement : le total de jetons, le coût au tarif de l'API, le nombre de
mois comptés et l'agent principal. Ni message, ni projet, ni nom de fichier.

Après l'envoi, le script affiche un lien : la personne l'ouvre, se connecte avec X, et sa
ligne apparaît. Sans connexion dans les 30 minutes, rien n'est publié.

  python3 classement.py stats.json            # montre ce qui partirait
  python3 classement.py stats.json --envoyer  # envoie, puis affiche le lien de connexion X
"""
import glob
import importlib.util
import json
import os
import sys
import urllib.request

LANGUE = "en"
ADRESSE = "https://votes.saasmadefree.com/api/v1/tokens/claim"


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
    """Rend {tokens, costUsd, months, agent} : les mêmes totaux que le bilan met en avant."""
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
    return {"tokens": int(total), "costUsd": int(round(cout + sum(a.get("cout_au_tarif_api_usd") or 0 for a in [codex] + autres))),
            "months": max(1, min(12, len(mois))), "agent": agent, "lang": LANGUE}


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    envoyer = "--envoyer" in sys.argv or "--send" in sys.argv
    chemin = args[0] if args else "stats.json"
    with open(chemin, encoding="utf-8") as f:
        sc = score(json.load(f))
    if not sc["tokens"]:
        sys.exit(dire("Aucun jeton compté dans %s : rien à envoyer.", "No tokens counted in %s: nothing to send.") % chemin)
    print(json.dumps(sc, indent=1))
    if not envoyer:
        print(dire("Rien n'est parti. Ajoute --envoyer pour l'envoyer.", "Nothing was sent. Add --send to send it."))
        return
    req = urllib.request.Request(ADRESSE, data=json.dumps(sc).encode(), method="POST",
                                 headers={"content-type": "application/json", "user-agent": "my-year-with-claude"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            rep = json.load(r)
    except Exception as e:  # réseau coupé, 4xx, 5xx : on le dit, sans trace Python
        sys.exit(dire("Envoi impossible : %s", "Could not send: %s") % e)
    print(dire("Ouvre ce lien et connecte-toi avec X dans les %d minutes :\n%s",
               "Open this link and sign in with X within %d minutes:\n%s") % (rep["expiresInMinutes"], rep["loginUrl"]))


if __name__ == "__main__":
    main()

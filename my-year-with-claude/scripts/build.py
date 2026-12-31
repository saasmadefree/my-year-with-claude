#!/usr/bin/env python3
"""Remplit bilan.json avec les chiffres de stats.json, le vérifie, puis le pose dans le gabarit animé.
Fills the recap file with the numbers from stats.json, checks it, then drops it into the animated template.

    python3 monter.py bilan.json stats.json mon-annee-avec-claude.html
    python3 monter.py recap.json stats.json my-year-with-claude.html
"""
import glob
import importlib.util
import json
import os
import sys

LANGUE = "en"  # "en" dans le skill anglais


def dire(fr, en):
    return en if LANGUE == "en" else fr


# Le skill anglais écrit bilan.json avec des noms anglais ; le gabarit lit les noms français.
TYPES_EN = {"title": "titre", "number": "chiffre", "ranking": "classement", "clock": "horloge",
            "calendar": "calendrier", "words": "mots", "quote": "citation", "versus": "duel",
            "award": "prix", "profile": "profil", "share": "partage", "quiz": "quiz", "alibis": "alibis", "seismograph": "sismo",
            "race": "course", "tower": "tour", "bill": "facture", "arcade": "arcade", "bingo": "bingo"}
CHAMPS_EN = {"language": "langue", "title": "titre", "kicker": "sur", "text": "texte", "value": "valeur",
             "unit": "unite", "prefix": "prefixe", "suffix": "suffixe", "rows": "lignes", "hours": "heures",
             "night": "nuit", "days": "jours", "words": "mots", "quote": "citation", "left": "gauche",
             "right": "droite", "numbers": "chiffres", "profile": "profil", "duration": "duree",
             "says": "dit", "rain": "pluie", "log": "journal", "question": "question", "choices": "choix", "answer": "reponse",
             "right_line": "gagne", "wrong_line": "perdu", "silent_line": "muet", "stamp": "tampon", "subtitle": "sous", "extras": "extras",
             "total": "total", "traits": "traits", "tweet": "tweet"}
POSES = ["coucou", "choque", "loupe", "pointe", "telephone", "balai", "argent", "cadeau"]
POSES_EN = {"wave": "coucou", "shocked": "choque", "magnifier": "loupe", "pointing": "pointe",
            "phone": "telephone", "broom": "balai", "money": "argent", "gift": "cadeau"}
# cartes déjà pleines : avec Pixl, pas de « texte » en plus
DENSES = ("classement", "calendrier", "mots", "horloge", "profil", "sismo", "facture")
# ces cartes prennent toute la hauteur, ou ont déjà leur Pixl
SANS_PIXL = ("partage", "tour", "arcade", "bingo", "alibis", "course")
MAX_CARTES = 15
# champs posés par remplir() : absents, c'est que la personne n'a pas ces données
CALCULES = ("jours", "heures", "alibis", "pct", "mots", "agents", "valeur", "hauteur_m", "lignes", "total", "cases", "chiffres")
CALCULEES = ("calendrier", "horloge", "alibis", "sismo", "mots", "course", "tour", "facture", "arcade", "bingo", "partage")


def en_francais(x, racine=True):
    """Accepte les noms anglais. Les clés de données (dates de « days ») ne sont pas touchées."""
    if isinstance(x, list):
        return [en_francais(v, False) for v in x]
    if not isinstance(x, dict):
        return x
    out = {}
    for k, v in x.items():
        cle = CHAMPS_EN.get(k, k)
        if k in ("type",):
            out[k] = TYPES_EN.get(v, v)
        elif k == "pose":
            out[k] = POSES_EN.get(v, v)
        elif k == "pixl" and isinstance(v, str):
            out[k] = {"pose": "coucou", "dit": v}
        elif cle in ("jours",):
            out[cle] = v
        else:
            out[cle] = en_francais(v, False)
    return out


REQUIS = {
    "titre": ["titre"],
    "chiffre": ["valeur"],
    "classement": ["lignes"],
    "horloge": ["heures"],
    "calendrier": ["jours"],
    "mots": ["mots"],
    "citation": ["citation"],
    "duel": ["gauche", "droite"],
    "prix": ["titre"],
    "profil": ["titre"],
    "partage": ["titre", "chiffres"],
    "quiz": ["question", "choix", "reponse"],
    "alibis": ["titre", "alibis"],
    "sismo": ["titre", "pct"],
    "course": ["agents"],
    "tour": ["valeur", "hauteur_m"],
    "facture": ["lignes", "total"],
    "arcade": ["lignes"],
    "bingo": ["cases"],
}

NOMS = {"claude_code": "Claude Code", "codex": "Codex", "gemini_cli": "Gemini CLI", "opencode": "OpenCode"}


def lire_stats(chemin):
    """stats.json avec ses noms de champs français, même s'il a été écrit par le skill anglais."""
    x = json.load(open(chemin, encoding="utf-8"))
    if "periode" in x:
        return x
    voisin = next(iter(glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), "collect*.py"))))
    spec = importlib.util.spec_from_file_location("collecteur", voisin)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    inverse = {v: k for k, v in m.CHAMPS_EN.items()}

    def tr(v):
        if isinstance(v, dict):
            return {inverse.get(k, k): tr(w) for k, w in v.items()}
        return [tr(w) for w in v] if isinstance(v, list) else v
    return tr(x)


def abrege(n):
    """288379296723 → « 288 Md » (« 288B » en anglais), pour l'affiche et le post."""
    for seuil, fr, en in ((1e12, None, "T"), (1e9, " Md", "B"), (1e6, " M", "M"), (1e3, " k", "K")):
        if n >= seuil and dire(fr, en):
            x = n / seuil
            t = "%d" % round(x) if x >= 100 else ("%.1f" % x).rstrip("0").rstrip(".")
            return t.replace(".", dire(",", ".")) + dire(fr, en)
    return str(n)


def milliers(n):
    return "{:,}".format(n).replace(",", dire("\u202f", ","))


def lien_classement(s):
    """Le lien vers les classements, calculé par le script voisin (classement.py, leaderboard.py en anglais)."""
    ici = os.path.dirname(os.path.abspath(__file__))
    for nom in ("classement.py", "leaderboard.py"):
        chemin = os.path.join(ici, nom)
        if os.path.exists(chemin):
            spec = importlib.util.spec_from_file_location("voisin_classement", chemin)
            m = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(m)
            sc = m.score(s)
            return m.lien(sc, "recap") if sc["tokens"] else None


def remplir(slides, s):
    """Pose les chiffres de stats.json dans les cartes calculées. Un champ déjà écrit à la main est gardé."""
    p, t, j = s["prompts"], s.get("transcripts") or {}, s.get("jetons_tous_agents") or {}
    for c in slides:
        def pose(**champs):
            for k, v in champs.items():
                if c.get(k) in (None, "", [], {}) and v not in (None, [], {}):
                    c[k] = v
        genre = c.get("type")
        if genre == "calendrier":
            pose(jours=p["par_jour"])
            c.setdefault("nuits_blanches", p.get("nuits_blanches"))
        elif genre == "horloge":
            pose(heures=p["par_heure"])
        elif genre == "alibis":
            pires = sorted(p.get("alibis") or [], key=lambda a: -a["messages"])[:6]
            pose(alibis=[[a["cle"], a["date"], a["messages"]] for a in sorted(pires, key=lambda a: a["date"])])
        elif genre == "sismo":
            if any(p.get("agacement_pct_par_heure") or []):  # personne ne s'est énervé : pas de séisme
                pose(pct=p["agacement_pct_par_heure"])
        elif genre == "mots":
            noms = {"feu_vert": dire("oui, ok, go", "yes, ok, go"), "relance": "continue", "commit": "commit, push", "alors": dire("alors ?", "done yet?"),
                    "stop": dire("non, stop", "no, stop"), "hein": dire("quoi ?", "what?"), "merci": dire("merci (tout seul)", "thanks (just that)")}
            pose(mots=[[noms[k], n] for k, n in (p.get("repliques") or {}).items() if k in noms][:7])
        elif genre == "course":
            if len(p["par_agent_par_mois"]) > 1:  # une course se court à plusieurs
                pose(agents=p["par_agent_par_mois"], jetons=j.get("par_agent"))
        elif genre == "tour" and j:
            pose(valeur=j["total"], hauteur_m=j["imprime"]["hauteur_m"])
        elif genre == "facture" and j:
            pose(lignes=[[NOMS.get(k, k), j["cout_par_agent_usd"][k]] for k in j["par_agent"] if j["cout_par_agent_usd"][k]], total=j["cout_au_tarif_api_usd"])
        elif genre == "arcade":
            pose(lignes=[l for l in (
                [dire("Outils lancés", "Tools fired"), t.get("appels_d_outils")], [dire("Lignes ajoutées", "Lines added"), t.get("lignes_ajoutees")],
                [dire("Sous-agents", "Subagents"), t.get("sous_agents_lances")], ["Commits", t.get("git_commits")],
                [dire("Trous de mémoire", "Memory wipes"), t.get("memoires_effacees")], [dire("Coupé par toi", "Cut off by you"), t.get("interruptions_par_la_personne")],
                [dire("Excuses", "Apologies"), t.get("fois_ou_claude_s_est_excuse")]) if l[1]])
        elif genre == "bingo":
            pose(cases=s["bingo"]["cases"], score=s["bingo"]["score"])
        elif genre == "profil":
            pose(code=p["type"]["code"], axes=p["type"]["axes"])
        elif genre == "partage":
            chiffres = [[p["total"], "messages"]]
            if j:
                chiffres.append([abrege(j["total"]), dire("jetons", "tokens")])
            chiffres += [["%d/%d" % (p["jours_actifs"], jours_de(s["periode"])), dire("jours avec mes agents", "days with my agents")]]
            chiffres += [[heure(p["par_heure"].index(max(p["par_heure"]))), dire("mon heure de pointe", "my rush hour")]]
            pose(chiffres=chiffres, code=p["type"]["code"], cases=s["bingo"]["cases"], classement=lien_classement(s))
            morceaux = [dire("%s messages", "%s messages") % milliers(p["total"])] + ([dire("%s de jetons", "%s tokens") % abrege(j["total"])] if j else [])
            pose(tweet=dire("Mon année avec mes agents de code : %s.\nBingo : %d/16. Mon type : %s.\n\nEt toi ?",
                            "My year with my coding agents: %s.\nBingo: %d/16. My type: %s.\n\nWhat's yours?")
                 % (", ".join(morceaux), s["bingo"]["score"], p["type"]["code"]))


def nom_type(genre):
    return genre if LANGUE == "fr" else {v: k for k, v in TYPES_EN.items()}.get(genre, genre)


def nom_champ(champ):
    return champ if LANGUE == "fr" else {v: k for k, v in CHAMPS_EN.items()}.get(champ, champ)


def heure(h):
    return dire("%d h" % h, "%d %s" % (h % 12 or 12, "a.m." if h < 12 else "p.m."))


def jours_de(periode):
    import datetime as dt
    du, au = (dt.date.fromisoformat(periode[k]) for k in ("du", "au"))
    return (au - du).days + (0 if (au.month, au.day) == (1, 1) else 1)


def verifier(bilan):
    erreurs = []
    slides = bilan.get("slides")
    if not isinstance(slides, list) or not slides:
        return [dire("« slides » doit être une liste non vide.", '"slides" must be a non-empty list.')]
    if len(slides) > MAX_CARTES:
        erreurs.append(dire("%d cartes : %d au plus. Garder les plus drôles.", "%d cards: %d at most. Keep the funniest.") % (len(slides), MAX_CARTES))
    for i, s in enumerate(slides, 1):
        genre = s.get("type")
        if genre not in REQUIS:
            erreurs.append(dire("carte %d : type inconnu « %s » (types : %s)", 'card %d: unknown type "%s" (types: %s)')
                           % (i, genre, ", ".join(TYPES_EN if LANGUE == "en" else REQUIS)))
            continue
        for champ in REQUIS[genre]:
            if s.get(champ) in (None, "", [], {}):
                if genre in CALCULEES and champ in CALCULES:
                    erreurs.append(dire("carte %d (%s) : rien dans stats.json pour cette carte, la retirer", "card %d (%s): nothing in stats.json for this card, remove it") % (i, nom_type(genre)))
                    break
                erreurs.append(dire("carte %d (%s) : champ « %s » manquant", 'card %d (%s): field "%s" is missing') % (i, nom_type(genre), nom_champ(champ)))
        if genre == "horloge" and len(s.get("heures") or []) != 24:
            erreurs.append(dire("carte %d (horloge) : « heures » doit avoir 24 valeurs", 'card %d (clock): "hours" needs 24 values') % i)
        if genre in ("classement", "mots"):
            for l in s.get(REQUIS[genre][0]) or []:
                if not isinstance(l, list) or not l:
                    erreurs.append(dire("carte %d (%s) : chaque ligne s'écrit [\"nom\", nombre]", 'card %d (%s): each row is ["name", number]') % (i, genre))
                    break
        if genre == "quiz" and s.get("choix") and (s.get("reponse") not in s["choix"] or not 2 <= len(s["choix"]) <= 3):
            erreurs.append(dire("carte %d (quiz) : 2 ou 3 choix, et « reponse » doit être l'un d'eux", 'card %d (quiz): 2 or 3 choices, and "answer" must be one of them') % i)
        if genre == "titre" and any(not isinstance(l, list) or len(l) != 2 for l in s.get("journal") or []):
            erreurs.append(dire("carte %d (titre) : chaque ligne du journal s'écrit [\"nom\", nombre ou texte]", 'card %d (title): each log line is ["name", number or text]') % i)
        pixl = s.get("pixl")
        if pixl:
            if genre in SANS_PIXL:
                erreurs.append(dire("carte %d (%s) : pas de « pixl » ici, écrire la chute dans « texte »", 'card %d (%s): no "pixl" here, put the punchline in "text"') % (i, genre))
            if pixl.get("pose", "coucou") not in POSES:
                erreurs.append(dire("carte %d : pose de Pixl inconnue (poses : %s)", "card %d: unknown Pixl pose (poses: %s)")
                               % (i, ", ".join(POSES_EN if LANGUE == "en" else POSES)))
            if not pixl.get("dit") or len(pixl["dit"]) > 110:
                erreurs.append(dire("carte %d : la phrase de Pixl manque ou dépasse 110 caractères", "card %d: Pixl's line is missing or over 110 characters") % i)
            if genre in DENSES and s.get("texte"):
                erreurs.append(dire("carte %d (%s) : carte déjà pleine, garder « texte » ou « pixl », pas les deux",
                                    'card %d (%s): this card is already full, keep "text" or "pixl", not both') % (i, genre))
        if len(s.get("texte") or "") > 190:
            erreurs.append(dire("carte %d : le texte dépasse 190 caractères, il débordera", "card %d: the text is over 190 characters, it will overflow") % i)
    if slides[-1].get("type") != "partage":
        erreurs.append(dire("la dernière carte doit être de type « partage »", 'the last card must be of type "share"'))
    return erreurs


def main():
    if len(sys.argv) not in (3, 4):
        sys.exit(__doc__)
    bilan = en_francais(json.load(open(sys.argv[1], encoding="utf-8")))
    bilan.setdefault("langue", LANGUE)
    if len(sys.argv) == 4 and isinstance(bilan.get("slides"), list):
        remplir(bilan["slides"], lire_stats(sys.argv[2]))
    erreurs = verifier(bilan)
    if erreurs:
        sys.exit(dire("bilan.json à corriger :\n- ", "Fix the recap file:\n- ") + "\n- ".join(erreurs))
    gabarit = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "template.html")
    page = open(gabarit, encoding="utf-8").read()
    # « < » échappé : un texte ne peut pas fermer la balise script
    donnees = json.dumps(bilan, ensure_ascii=False).replace("<", "\\u003c")
    assert page.count("__BILAN__") == 1
    with open(sys.argv[-1], "w", encoding="utf-8") as f:
        f.write(page.replace("__BILAN__", donnees))
    print(dire("Écrit : %s (%d cartes)", "Wrote: %s (%d cards)") % (os.path.abspath(sys.argv[-1]), len(bilan["slides"])))


if __name__ == "__main__":
    main()

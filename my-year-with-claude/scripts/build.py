#!/usr/bin/env python3
"""Vérifie bilan.json puis le pose dans le gabarit animé.
Checks the recap file, then drops it into the animated template.

    python3 monter.py bilan.json mon-annee-avec-claude.html
    python3 monter.py recap.json my-year-with-claude.html
"""
import json
import os
import sys

LANGUE = "en"  # "en" dans le skill anglais


def dire(fr, en):
    return en if LANGUE == "en" else fr


# Le skill anglais écrit bilan.json avec des noms anglais ; le gabarit lit les noms français.
TYPES_EN = {"title": "titre", "number": "chiffre", "ranking": "classement", "clock": "horloge",
            "calendar": "calendrier", "words": "mots", "quote": "citation", "versus": "duel",
            "award": "prix", "profile": "profil", "share": "partage"}
CHAMPS_EN = {"language": "langue", "title": "titre", "kicker": "sur", "text": "texte", "value": "valeur",
             "unit": "unite", "prefix": "prefixe", "suffix": "suffixe", "rows": "lignes", "hours": "heures",
             "night": "nuit", "days": "jours", "words": "mots", "quote": "citation", "left": "gauche",
             "right": "droite", "numbers": "chiffres", "profile": "profil", "duration": "duree",
             "says": "dit", "rain": "pluie"}
POSES = ["coucou", "choque", "loupe", "pointe", "telephone", "balai", "argent", "cadeau"]
POSES_EN = {"wave": "coucou", "shocked": "choque", "magnifier": "loupe", "pointing": "pointe",
            "phone": "telephone", "broom": "balai", "money": "argent", "gift": "cadeau"}
# cartes déjà pleines : avec Pixl, pas de « texte » en plus
DENSES = ("classement", "calendrier", "mots", "horloge", "profil")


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
}


def verifier(bilan):
    erreurs = []
    slides = bilan.get("slides")
    if not isinstance(slides, list) or not slides:
        return [dire("« slides » doit être une liste non vide.", '"slides" must be a non-empty list.')]
    for i, s in enumerate(slides, 1):
        genre = s.get("type")
        if genre not in REQUIS:
            erreurs.append(dire("carte %d : type inconnu « %s » (types : %s)", 'card %d: unknown type "%s" (types: %s)')
                           % (i, genre, ", ".join(TYPES_EN if LANGUE == "en" else REQUIS)))
            continue
        for champ in REQUIS[genre]:
            if s.get(champ) in (None, "", [], {}):
                erreurs.append(dire("carte %d (%s) : champ « %s » manquant", 'card %d (%s): field "%s" (French name) is missing') % (i, genre, champ))
        if genre == "horloge" and len(s.get("heures") or []) != 24:
            erreurs.append(dire("carte %d (horloge) : « heures » doit avoir 24 valeurs", 'card %d (clock): "hours" needs 24 values') % i)
        if genre in ("classement", "mots"):
            for l in s.get(REQUIS[genre][0]) or []:
                if not isinstance(l, list) or not l:
                    erreurs.append(dire("carte %d (%s) : chaque ligne s'écrit [\"nom\", nombre]", 'card %d (%s): each row is ["name", number]') % (i, genre))
                    break
        pixl = s.get("pixl")
        if pixl:
            if genre == "partage":
                erreurs.append(dire("carte %d : pas de « pixl » sur la carte partage, il y est déjà", 'card %d: no "pixl" on the share card, he is already there') % i)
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
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    bilan = en_francais(json.load(open(sys.argv[1], encoding="utf-8")))
    bilan.setdefault("langue", LANGUE)
    erreurs = verifier(bilan)
    if erreurs:
        sys.exit(dire("bilan.json à corriger :\n- ", "Fix the recap file:\n- ") + "\n- ".join(erreurs))
    gabarit = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "template.html")
    page = open(gabarit, encoding="utf-8").read()
    # « < » échappé : un texte ne peut pas fermer la balise script
    donnees = json.dumps(bilan, ensure_ascii=False).replace("<", "\\u003c")
    assert page.count("__BILAN__") == 1
    with open(sys.argv[2], "w", encoding="utf-8") as f:
        f.write(page.replace("__BILAN__", donnees))
    print(dire("Écrit : %s (%d cartes)", "Wrote: %s (%d cards)") % (os.path.abspath(sys.argv[2]), len(bilan["slides"])))


if __name__ == "__main__":
    main()

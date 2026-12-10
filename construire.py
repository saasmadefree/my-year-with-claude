#!/usr/bin/env python3
"""Fabrique le skill anglais à partir du français, puis les deux zips.

La source des scripts et du gabarit est mon-annee-avec-claude/ (français). Le skill anglais
my-year-with-claude/ n'a en propre que SKILL.md et references/cards.md : ses scripts
et son gabarit sont recopiés ici, avec LANGUE = "en" et des noms de fichiers anglais.

    python3 construire.py             # refait l'anglais et les zips
    python3 construire.py --installer # et copie le français dans ~/.claude/skills
    python3 construire.py --qr        # redessine d'abord les QR codes (si une adresse change)
"""
import os
import shutil
import sys

# Les deux pages vers lesquelles pointe le QR code de la dernière carte.
QR_ADRESSES = {
    "fr": "https://la-minute-ia.fr/mon-annee-avec-claude?utm_source=skill&utm_medium=qr&utm_campaign=mon-annee-avec-claude",
    "en": "https://fiveminuteai.com/my-year-with-claude?utm_source=skill&utm_medium=qr&utm_campaign=my-year-with-claude",
}

ICI = os.path.dirname(os.path.abspath(__file__))
FR, EN = os.path.join(ICI, "mon-annee-avec-claude"), os.path.join(ICI, "my-year-with-claude")


def copier(source, cible, remplacements):
    texte = open(os.path.join(FR, source), encoding="utf-8").read()
    for avant, apres in remplacements:
        assert texte.count(avant) >= 1, "introuvable dans %s : %s" % (source, avant)
        texte = texte.replace(avant, apres)
    os.makedirs(os.path.dirname(os.path.join(EN, cible)), exist_ok=True)
    with open(os.path.join(EN, cible), "w", encoding="utf-8") as f:
        f.write(texte)


def refaire_qr():
    """Redessine les deux QR codes dans le gabarit français (pip install qrcode)."""
    import json
    import re
    import qrcode
    grilles = {}
    for langue, adresse in QR_ADRESSES.items():
        q = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, border=0)
        q.add_data(adresse)
        q.make(fit=True)
        grilles[langue] = ["".join("1" if c else "0" for c in ligne) for ligne in q.get_matrix()]
    chemin = os.path.join(FR, "assets", "gabarit.html")
    page = open(chemin, encoding="utf-8").read()
    page, n = re.subn(r"/\*QR\*/.*?/\*FINQR\*/", lambda _: "/*QR*/" + json.dumps(grilles) + "/*FINQR*/", page, flags=re.S)
    assert n == 1
    open(chemin, "w", encoding="utf-8").write(page)
    print("QR codes :", {k: len(v) for k, v in grilles.items()}, "modules")


if "--qr" in sys.argv:
    refaire_qr()

copier("scripts/collecter.py", "scripts/collect.py", [('LANGUE = "fr"', 'LANGUE = "en"')])
copier("scripts/classement.py", "scripts/leaderboard.py", [('LANGUE = "fr"', 'LANGUE = "en"'), ("saasmadefree.com/fr/tokens/", "saasmadefree.com/en/tokens/")])
copier("scripts/monter.py", "scripts/build.py", [('LANGUE = "fr"', 'LANGUE = "en"'), ('"gabarit.html"', '"template.html"')])
copier("assets/gabarit.html", "assets/template.html", [("params.get('carte')", "(params.get('card') || params.get('carte'))")])

for dossier in (FR, EN):
    for racine, dossiers, _ in os.walk(dossier):
        for d in dossiers:
            if d == "__pycache__":
                shutil.rmtree(os.path.join(racine, d))
    nom = os.path.basename(dossier)
    shutil.make_archive(os.path.join(ICI, nom), "zip", ICI, nom)
    print("zip :", os.path.join(ICI, nom + ".zip"))

if "--installer" in sys.argv:
    shutil.rmtree(os.path.expanduser("~/.claude/skills/annee-claude"), ignore_errors=True)  # ancien nom
    cible = os.path.expanduser("~/.claude/skills/mon-annee-avec-claude")
    shutil.rmtree(cible, ignore_errors=True)
    shutil.copytree(FR, cible)
    print("installé :", cible)

"""Lecture du « Tableau des titres de participation » (ETIC CGNC) d'une liasse PDF : proposition de périmètre pour la consolidation.

Ce que le tableau contient (par société émettrice) : raison sociale, secteur, capital, % de participation au capital, prix d'acquisition global,
valeur nette comptable, date de clôture, situation nette et résultat net de l'émettrice, produits inscrits au CPC (dividendes).
Ce qu'il NE contient PAS : droits de vote, méthode de consolidation, capitaux propres À L'ACQUISITION, juste valeurs, balance de l'émettrice.
La situation nette lue est celle de la DERNIÈRE clôture : elle ne remplace jamais les capitaux propres à la date d'acquisition.
Module sans Streamlit.
"""
from __future__ import annotations

import io
import re

import pandas as pd

ESP = r"[ \u00a0\u202f]"
MONTANT = r"-?\d{1,3}(?:" + ESP + r"\d{3})*,\d{2}"
DATE = re.compile(r"\b(\d{2}/\d{2}/\d{4})\b")
LIGNE = re.compile(r"^(?P<avant>.+?)\s*(?P<cap>" + MONTANT + r")\s+(?P<pct>\d{1,3}(?:,\d{1,2})?)(?P<signe>\s*%)?\s+(?P<prix>" + MONTANT + r")\s+(?P<vnc>" + MONTANT + r")(?P<apres>(?:\s.*)?)$")
COLONNES = ["Société émettrice", "Secteur", "Capital (MAD)", "% du capital détenu", "Prix d'acquisition (MAD)", "Valeur nette comptable (MAD)",
            "Date de clôture", "Situation nette (MAD)", "Résultat net (MAD)", "Dividendes inscrits au CPC (MAD)"]


def _nombre(t):
    return float(re.sub(ESP, "", t).replace(",", "."))


def _ligne(texte: str):
    """Une ligne du tableau : nom [N° IF] secteur capital % prix valeur [date situation résultat produits]."""
    f = LIGNE.match(texte.strip())
    if not f:
        return None
    jetons = f["avant"].split()
    nom, secteur = " ".join(jetons), ""
    for i, j in enumerate(jetons):                      # le N° IF (jeton entièrement numérique après le nom) sépare le nom du secteur ; sinon nom et secteur restent ensemble
        if re.fullmatch(r"\d+", j) and i > 0:
            nom, secteur = " ".join(jetons[:i]), " ".join(jetons[i + 1:])
            break
    nom = nom.lstrip("-– ").strip()
    apres = f["apres"]
    d = DATE.search(apres)
    nombres = re.findall(MONTANT, apres[d.end():] if d else apres)
    try:
        cap, pct, prix, vnc = _nombre(f["cap"]), _nombre(f["pct"]), _nombre(f["prix"]), _nombre(f["vnc"])
        sn = _nombre(nombres[0]) if len(nombres) > 0 else None
        rn = _nombre(nombres[1]) if len(nombres) > 1 else None
        div = _nombre(nombres[2]) if len(nombres) > 2 else 0.0
    except ValueError:
        return None
    if not (d or f["signe"]):                           # une vraie ligne du tableau porte un « % » ou une date de clôture : écarte les lignes de bilan
        return None
    if not nom or not (0 <= pct <= 100) or re.match(r"(?i)^(sous[- ]?total|total)\b", nom):
        return None
    return [nom, secteur.strip(), cap, pct, prix, vnc, d.group(1) if d else "", sn, rn, div]


def lire_titres_participation(octets: bytes) -> pd.DataFrame:
    """Lignes du tableau des titres de participation d'un PDF texte (vide si le document n'en contient pas)."""
    import pdfplumber
    lignes = []
    with pdfplumber.open(io.BytesIO(octets)) as pdf:
        for page in pdf.pages:
            t = page.extract_text() or ""
            lignes_page = t.splitlines()
            debut = next((i for i, l in enumerate(lignes_page) if "TABLEAU DES TITRES DE PARTICIPATION" in l.upper().replace("É", "E")), None)
            if debut is None:
                continue                                    # seule la page portant le titre du tableau est lue (pas les lignes du bilan)
            for l in lignes_page[debut:]:
                r = _ligne(l)
                if r:
                    lignes.append(r)
    return pd.DataFrame(lignes, columns=COLONNES).drop_duplicates().reset_index(drop=True)


def _norm(t: str) -> str:
    import unicodedata
    t = unicodedata.normalize("NFD", str(t)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "", t)


def proposer(noms: list[str], titres: pd.DataFrame) -> dict:
    """Associe chaque société du groupe (nom du fichier) à une ligne du tableau des titres de participation (nom contenu dans l'autre, accents et ponctuation ignorés).
    Retourne {nom: {pct, prix, vnc, situation_nette, resultat, dividendes_recus, ligne}}. Aucune valeur n'est devinée : sans correspondance, rien n'est proposé."""
    res = {}
    if titres is None or titres.empty:
        return res
    for nom in noms:
        n = _norm(nom)
        for _, r in titres.iterrows():
            ligne = _norm(r["Société émettrice"])
            if len(ligne) >= 3 and (ligne in n or (len(n) >= 4 and n in ligne)):
                res[nom] = {"pct": float(r["% du capital détenu"]), "prix": float(r["Prix d'acquisition (MAD)"]), "vnc": float(r["Valeur nette comptable (MAD)"]),
                            "situation_nette": r["Situation nette (MAD)"], "resultat": r["Résultat net (MAD)"],
                            "dividendes_recus": float(r["Dividendes inscrits au CPC (MAD)"] or 0.0), "ligne": r["Société émettrice"]}
                break
    return res

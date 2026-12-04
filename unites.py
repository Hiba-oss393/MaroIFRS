"""MaroIFRS - unité des montants d'un document (dirhams, milliers, millions).

Règle : l'unité du document est conservée telle quelle. Un document en milliers de dirhams reste en milliers : aucun chiffre n'est supprimé ni ajouté.
Ce module ne modifie aucun montant : il détecte l'unité annoncée dans le texte et fournit le diviseur pour exprimer un montant en milliers.
"""
import re

UNITES = ["Dirhams (MAD)", "Milliers de dirhams", "Millions de dirhams"]
_MOTIFS = [
    (2, re.compile(r"en\s+millions?\s+(?:de\s+)?(?:dirhams?|dhs?|mad)|\bmillions?\s+(?:de\s+)?(?:mad|dh)\b|\bmmad\b|\bmdh\b", re.I)),
    (1, re.compile(r"en\s+milliers?\s+(?:de\s+)?(?:dirhams?|dhs?|mad)|\bmilliers?\s+(?:de\s+)?(?:mad|dh|dirhams)\b|\bk\s?mad\b|\bkdh\b|\bk\s?dhs?\b", re.I)),
    (0, re.compile(r"montants?\s+en\s+(?:dhs?|dirhams?|mad)\b|en\s+(?:dirhams?|dhs?)\b", re.I)),
]


def detecter_unite(texte):
    """Retourne l'indice dans UNITES annoncé par le texte (0 par défaut) ; la première mention rencontrée l'emporte."""
    meilleur, pos = 0, None
    for idx, motif in _MOTIFS:
        mt = motif.search(texte or "")
        if mt and (pos is None or mt.start() < pos):
            meilleur, pos = idx, mt.start()
    return meilleur


def diviseur_vers_milliers(indice):
    """Diviseur à appliquer pour exprimer en milliers un montant lu dans l'unité du document."""
    return (1000.0, 1.0, 0.001)[indice]


def suffixe(indice):
    return ("MAD", "k MAD", "M MAD")[indice]

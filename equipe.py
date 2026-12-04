"""Équipe du projet MaroIFRS (page « À propos »).

POUR AJOUTER UNE PERSONNE : copiez une ligne dans EQUIPE ci-dessous, changez le nom et le rôle,
puis déposez sa photo dans le dossier assets/equipe/ (fichier .jpg ou .png, de préférence carré)
et écrivez le nom du fichier dans « photo ». Sans photo, ses initiales s'affichent.
N'ajoutez une personne qu'avec son accord.
"""
import base64
import html
from pathlib import Path

DOSSIER = Path(__file__).resolve().parent / "assets" / "equipe"

# nom, rôle, photo (nom du fichier dans assets/equipe/, ou "" pour afficher les initiales)
EQUIPE = [
    {"nom": "Hiba EL MAGHAT", "role": "Étudiante à l'ENCG", "detail": "4e année · Contrôle, Audit et Conseil", "photo": "hiba_el_maghat.jpg"},
    {"nom": "Oumaima BOUTAHIR", "role": "Étudiante à l'ENCG", "detail": "4e année · Contrôle, Audit et Conseil", "photo": "oumaima_boutahir.jpg"},
    {"nom": "Imane BOUCHNAFATI", "role": "Étudiante à l'ENCG", "detail": "4e année · Contrôle, Audit et Conseil", "photo": "imane_bouchnafati.jpg"},
    {"nom": "Maroua AOUTOUF", "role": "Étudiante à l'ENCG", "detail": "4e année · Contrôle, Audit et Conseil", "photo": "maroua_aoutouf.jpg"},
    {"nom": "Chaymae EDDEGOUJ", "role": "Étudiante à l'ENCG", "detail": "4e année · Contrôle, Audit et Conseil", "photo": "chaymae_eddegouj.jpg"},
    {"nom": "Saliha EL YAMANI", "role": "Étudiante à l'ENCG", "detail": "4e année · Contrôle, Audit et Conseil", "photo": "saliha_el_yamani.jpg"},
    {"nom": "Raja FATIH", "role": "Étudiante à l'ENCG", "detail": "4e année · Contrôle, Audit et Conseil", "photo": "raja_fatih.jpg"},
    {"nom": "Inssaf AABOUZ", "role": "Étudiante à l'ENCG", "detail": "4e année · Contrôle, Audit et Conseil", "photo": "inssaf_aabouz.jpg"},
    {"nom": "Ilham AFQIR", "role": "Étudiante à l'ENCG", "detail": "4e année · Contrôle, Audit et Conseil", "photo": "ilham_afqir.jpg"},
    {"nom": "Hiba ERRAMDANI", "role": "Étudiante à l'ENCG", "detail": "4e année · Contrôle, Audit et Conseil", "photo": "hiba_erramdani.jpg"},
    {"nom": "Oumayma AGHRIS", "role": "Étudiante à l'ENCG", "detail": "4e année · Contrôle, Audit et Conseil", "photo": "oumayma_aghris.jpg"},
]

# professeur encadrant du projet (affiché avant l'équipe)
ENCADRANT = {"nom": "Abdelghani ESSAHLI", "role": "Professeur chercheur à l'ENCGO", "photo": "abdelghani_essahli.jpg"}


def _uri(fichier):
    if not fichier:
        return ""
    try:
        import interface_maroifrs as _ui
        chemin = _ui.trouver_fichier(fichier, DOSSIER) or (DOSSIER / fichier)
    except ImportError:
        chemin = DOSSIER / fichier
    try:
        mime = "image/png" if chemin.suffix.lower() == ".png" else "image/jpeg"
        return "data:%s;base64,%s" % (mime, base64.b64encode(chemin.read_bytes()).decode("ascii"))
    except OSError:
        return ""


def _initiales(nom):
    mots = [m for m in nom.replace("-", " ").split() if m]
    return (mots[0][0] + (mots[-1][0] if len(mots) > 1 else "")).upper() if mots else "?"


def equipe_html(membres=None):
    """Cartes de l'équipe (HTML). Aucune donnée comptable n'est lue ici."""
    cartes = []
    for p in (EQUIPE if membres is None else membres):
        uri = _uri(p.get("photo", ""))
        visuel = ('<img src="%s" alt="%s" loading="lazy">' % (uri, html.escape(p["nom"]))) if uri else '<span>%s</span>' % html.escape(_initiales(p["nom"]))
        detail = '<small>%s</small>' % html.escape(p["detail"]) if p.get("detail") else ""
        cartes.append('<div class="eq-c"><div class="eq-p">%s</div><b>%s</b><em>%s</em>%s</div>'
                      % (visuel, html.escape(p["nom"]), html.escape(p["role"]), detail))
    return '<div class="eq">%s</div>' % "".join(cartes)


def encadrant_html(p=None):
    """Carte du professeur encadrant : même style que les cartes de l'équipe (photo, nom en dessous, fonction en gris clair)."""
    p = p or ENCADRANT
    uri = _uri(p.get("photo", ""))
    visuel = ('<img src="%s" alt="%s" loading="lazy">' % (uri, html.escape(p["nom"]))) if uri else '<span>%s</span>' % html.escape(_initiales(p["nom"]))
    return ('<div class="eq eq-prof"><div class="eq-c"><div class="eq-p">%s</div><b>%s</b><small>%s</small></div></div>'
            % (visuel, html.escape(p["nom"]), html.escape(p["role"])))

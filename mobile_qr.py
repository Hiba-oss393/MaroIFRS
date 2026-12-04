"""Code QR de l'adresse publique de MaroIFRS (accès mobile). Hors ligne : utilise le générateur de QR inclus dans reportlab.

L'adresse publique n'existe qu'après le déploiement (voir GUIDE_DEPLOIEMENT.md). Elle est lue, dans cet ordre, depuis la variable d'environnement
MAROIFRS_URL, les secrets Streamlit (MAROIFRS_URL) ou le fichier adresse_publique.txt. Sans adresse, aucun code QR n'est affiché : rien n'est inventé.
"""
from __future__ import annotations

import io
import os
import re
from pathlib import Path

from reportlab.graphics.barcode import qrencoder

DOSSIER = Path(__file__).resolve().parent
FICHIER_ADRESSE = DOSSIER / "adresse_publique.txt"
PETROLE = "#0F4C5C"


def adresse_valide(url: str) -> bool:
    return bool(re.fullmatch(r"https://[A-Za-z0-9.-]+\.[A-Za-z]{2,}(/[^\s]*)?", (url or "").strip()))


def adresse_publique(fichier: Path = FICHIER_ADRESSE) -> str:
    """Adresse publique configurée, ou chaîne vide. Seule une adresse https bien formée est acceptée."""
    cand = os.environ.get("MAROIFRS_URL", "").strip()
    if not cand:
        try:
            import streamlit as st
            cand = str(st.secrets.get("MAROIFRS_URL", "")).strip()
        except Exception:
            cand = ""
    if not cand:
        try:
            cand = next((l.strip() for l in fichier.read_text(encoding="utf-8").splitlines() if l.strip() and not l.lstrip().startswith("#")), "")
        except OSError:
            cand = ""
    return cand if adresse_valide(cand) else ""


def matrice(url: str):
    """Matrice du code QR (liste de listes de booléens, True = module sombre), correction d'erreur niveau M."""
    q = qrencoder.QRCode(None, qrencoder.QRErrorCorrectLevel.M)
    q.addData(url)
    q.make()
    n = q.getModuleCount()
    return [[bool(q.isDark(r, c)) for c in range(n)] for r in range(n)]


def qr_svg(url: str, module: int = 8, couleur: str = PETROLE) -> str:
    m = matrice(url)
    n, marge = len(m), 4
    taille = (n + 2 * marge) * module
    rects = "".join(f'<rect x="{(c + marge) * module}" y="{(r + marge) * module}" width="{module}" height="{module}"/>'
                    for r in range(n) for c in range(n) if m[r][c])
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {taille} {taille}" width="{taille}" height="{taille}" role="img" '
            f'aria-label="Code QR de MaroIFRS"><rect width="100%" height="100%" fill="#FFFFFF"/><g fill="{couleur}" shape-rendering="crispEdges">{rects}</g></svg>')


def qr_png(url: str, module: int = 14, couleur: str = PETROLE) -> bytes:
    from PIL import Image
    m = matrice(url)
    n, marge = len(m), 4
    img = Image.new("RGB", ((n + 2 * marge) * module,) * 2, "white")
    px = img.load()
    rgb = tuple(int(couleur[i:i + 2], 16) for i in (1, 3, 5))
    for r in range(n):
        for c in range(n):
            if m[r][c]:
                for dy in range(module):
                    for dx in range(module):
                        px[(c + marge) * module + dx, (r + marge) * module + dy] = rgb
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()


if __name__ == "__main__":
    import sys
    url = sys.argv[1].strip() if len(sys.argv) > 1 else adresse_publique()
    if not adresse_valide(url):
        sys.exit("Indiquez l'adresse publique complète, par exemple :  python mobile_qr.py https://maroifrs.streamlit.app")
    (DOSSIER / "qr_maroifrs.png").write_bytes(qr_png(url))
    (DOSSIER / "qr_maroifrs.svg").write_text(qr_svg(url), encoding="utf-8")
    print("Fichiers créés : qr_maroifrs.png et qr_maroifrs.svg pour", url)

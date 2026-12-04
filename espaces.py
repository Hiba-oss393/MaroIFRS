"""Espace client et espace admin de MaroIFRS.

Ce module ne contient aucune logique comptable et n'importe pas Streamlit : il gère seulement des comptes d'entreprise (nom + mot de passe),
les fichiers qu'elles déposent et un journal d'audit. app.py ne fait que l'afficher.

- Les mots de passe ne sont jamais enregistrés en clair : sel aléatoire + PBKDF2-SHA256 (200 000 itérations).
- Verrouillage : 5 échecs consécutifs bloquent la connexion à ce compte pendant 5 minutes.
- Accès admin (nom + mot de passe) : secrets Streamlit ADMIN_USER / ADMIN_PASSWORD ou variables d'environnement MAROIFRS_ADMIN_USER / MAROIFRS_ADMIN_PASSWORD ;
  à défaut, accès par défaut (nom + empreinte chiffrée du mot de passe, jamais le mot de passe en clair).
- Stockage : dossier donnees_espaces/ à côté de app.py (ignoré par Git). Sur Streamlit Community Cloud, ce stockage est temporaire
  (effacé à chaque redémarrage de l'application) : n'y déposer aucune donnée réelle.
"""
import hashlib
import hmac
import json
import os
import re
import secrets
import time
import unicodedata
from datetime import datetime
from pathlib import Path

DOSSIER = Path(__file__).resolve().parent / "donnees_espaces"
ITERATIONS = 200_000
MDP_MIN = 8
ESSAIS_MAX = 5
BLOCAGE_S = 300
EXTENSIONS = ("pdf", "xlsx", "xls", "csv", "docx", "txt")
TAILLE_MAX = 25 * 1024 * 1024          # 25 Mo par fichier
NB_MAX_FICHIERS = 200                  # par entreprise


def _dossier(d=None):
    d = Path(d) if d else DOSSIER
    d.mkdir(parents=True, exist_ok=True)
    return d


def _maintenant():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _lire(chemin, defaut):
    try:
        return json.loads(Path(chemin).read_text(encoding="utf-8"))
    except Exception:
        return defaut


def _ecrire(chemin, donnees):
    chemin = Path(chemin)
    tmp = chemin.with_suffix(chemin.suffix + ".tmp")
    tmp.write_text(json.dumps(donnees, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, chemin)


def identifiant(nom):
    """Identifiant technique d'une entreprise : minuscules, sans accents, lettres/chiffres/tirets. '' si le nom est inutilisable."""
    t = unicodedata.normalize("NFKD", str(nom or "")).encode("ascii", "ignore").decode("ascii").lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")[:60]


def _hacher(mdp, sel=None):
    sel = sel or secrets.token_hex(16)
    h = hashlib.pbkdf2_hmac("sha256", mdp.encode("utf-8"), bytes.fromhex(sel), ITERATIONS).hex()
    return sel, h


def _verifier(mdp, sel, h):
    return hmac.compare_digest(_hacher(mdp, sel)[1], h)


def journaliser(qui, evenement, detail="", d=None):
    """Ajoute une ligne au journal d'audit (jamais de mot de passe)."""
    try:
        with open(_dossier(d) / "journal.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps({"date": _maintenant(), "qui": qui, "evenement": evenement, "detail": detail}, ensure_ascii=False) + "\n")
    except Exception:
        pass


def lire_journal(n=100, d=None):
    chemin = _dossier(d) / "journal.jsonl"
    if not chemin.exists():
        return []
    lignes = chemin.read_text(encoding="utf-8").splitlines()[-n:]
    out = []
    for ln in reversed(lignes):
        try:
            out.append(json.loads(ln))
        except Exception:
            pass
    return out


# ------------------------------ comptes entreprise ------------------------------
def _comptes(d=None):
    return _lire(_dossier(d) / "comptes.json", {})


def creer_compte(nom, mdp, mdp2=None, d=None):
    """Retourne (ok, message). Crée un espace pour une nouvelle entreprise."""
    nom = " ".join(str(nom or "").split())
    ident = identifiant(nom)
    if len(nom) < 2 or not ident:
        return False, "Saisissez le nom de l'entreprise (2 caractères au moins)."
    if len(nom) > 80:
        return False, "Le nom de l'entreprise est trop long (80 caractères au plus)."
    if mdp2 is not None and mdp != mdp2:
        return False, "Les deux mots de passe ne sont pas identiques."
    if len(mdp or "") < MDP_MIN:
        return False, f"Le mot de passe doit contenir au moins {MDP_MIN} caractères."
    comptes = _comptes(d)
    if ident in comptes:
        return False, "Un espace existe déjà pour ce nom d'entreprise. Connectez-vous, ou choisissez un autre nom."
    sel, h = _hacher(mdp)
    comptes[ident] = {"nom": nom, "sel": sel, "hash": h, "cree": _maintenant(), "echecs": 0, "bloque_jusqua": 0}
    _ecrire(_dossier(d) / "comptes.json", comptes)
    journaliser(nom, "création d'espace", d=d)
    return True, "Espace créé."


def connecter(nom, mdp, d=None):
    """Retourne (ok, message, identifiant|None)."""
    ident = identifiant(nom)
    comptes = _comptes(d)
    c = comptes.get(ident)
    if not c:
        _hacher("x")      # temps de réponse comparable : ne révèle pas si le nom existe
        return False, "Nom d'entreprise ou mot de passe incorrect.", None
    reste = int(c.get("bloque_jusqua", 0) - time.time())
    if reste > 0:
        return False, f"Trop d'essais. Réessayez dans {reste // 60 + 1} minute(s).", None
    if _verifier(mdp or "", c["sel"], c["hash"]):
        c["echecs"], c["bloque_jusqua"] = 0, 0
        _ecrire(_dossier(d) / "comptes.json", comptes)
        journaliser(c["nom"], "connexion", d=d)
        return True, "Connecté.", ident
    c["echecs"] = int(c.get("echecs", 0)) + 1
    if c["echecs"] >= ESSAIS_MAX:
        c["echecs"], c["bloque_jusqua"] = 0, time.time() + BLOCAGE_S
    _ecrire(_dossier(d) / "comptes.json", comptes)
    journaliser(c["nom"], "échec de connexion", d=d)
    return False, "Nom d'entreprise ou mot de passe incorrect.", None


def nom_entreprise(ident, d=None):
    return _comptes(d).get(ident, {}).get("nom", ident)


# ------------------------------ fichiers déposés ------------------------------
def _nom_sur(nom):
    nom = Path(str(nom or "")).name
    base, ext = os.path.splitext(nom)
    base = re.sub(r"[^A-Za-z0-9._ \-()àâçéèêëîïôûùüÿœÀÂÇÉÈÊËÎÏÔÛÙÜŸŒ]", "_", base).strip(" ._")[:90] or "document"
    return base + ext.lower()


def deposer(ident, nom_fichier, contenu, d=None):
    """Retourne (ok, message). Enregistre un fichier dans l'espace de l'entreprise."""
    if ident not in _comptes(d):
        return False, "Espace inconnu."
    nom = _nom_sur(nom_fichier)
    ext = os.path.splitext(nom)[1].lstrip(".")
    if ext not in EXTENSIONS:
        return False, f"Format non accepté ({ext or 'sans extension'}). Formats : {', '.join(EXTENSIONS)}."
    if len(contenu) > TAILLE_MAX:
        return False, f"Fichier trop volumineux (maximum {TAILLE_MAX // (1024 * 1024)} Mo)."
    dossier = _dossier(d) / "depots" / ident
    dossier.mkdir(parents=True, exist_ok=True)
    if len(list(dossier.iterdir())) >= NB_MAX_FICHIERS:
        return False, "Nombre maximal de fichiers atteint pour cet espace."
    cible = dossier / nom
    if cible.exists():
        base, e = os.path.splitext(nom)
        cible = dossier / f"{base}_{datetime.now().strftime('%Y%m%d-%H%M%S')}{e}"
    cible.write_bytes(contenu)
    journaliser(nom_entreprise(ident, d), "dépôt", cible.name, d=d)
    return True, cible.name


def fichiers(ident, d=None):
    """Liste [{nom, taille, date}] des fichiers d'une entreprise, du plus récent au plus ancien."""
    dossier = _dossier(d) / "depots" / ident
    if not dossier.is_dir():
        return []
    out = []
    for f in dossier.iterdir():
        if f.is_file():
            st = f.stat()
            out.append({"nom": f.name, "taille": st.st_size, "date": datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d %H:%M")})
    return sorted(out, key=lambda x: x["date"], reverse=True)


def lire_fichier(ident, nom, d=None):
    """Contenu d'un fichier de l'espace (None si absent). Protégé contre les chemins détournés."""
    base = (_dossier(d) / "depots" / ident).resolve()
    cible = (base / Path(str(nom)).name).resolve()
    if base not in cible.parents or not cible.is_file():
        return None
    return cible.read_bytes()


def supprimer_fichier(ident, nom, d=None):
    base = (_dossier(d) / "depots" / ident).resolve()
    cible = (base / Path(str(nom)).name).resolve()
    if base in cible.parents and cible.is_file():
        cible.unlink()
        journaliser(nom_entreprise(ident, d), "suppression", cible.name, d=d)
        return True
    return False


def taille_lisible(n):
    for u in ("o", "Ko", "Mo", "Go"):
        if n < 1024 or u == "Go":
            return f"{n:.0f} {u}" if u == "o" else f"{n:.1f} {u}"
        n /= 1024


# ------------------------------ espace admin ------------------------------
# Accès admin par défaut : seul le nom et l'empreinte chiffrée (PBKDF2-SHA256, sel aléatoire) figurent dans le code, jamais le mot de passe lui-même.
ADMIN_DEFAUT = {"nom": "HIBA EL MAGHAT", "sel": "98c6269744216254271873ca75e4e7b3",
                "hash": "4ee601467bc22d01a8b9ce685e03c68be64d5cc9fc57f748163d4352154d6531"}


def mdp_admin_externe():
    """Mot de passe admin fourni par l'environnement (prioritaire sur l'accès par défaut) ; '' sinon. Les secrets Streamlit sont lus par app.py."""
    return os.environ.get("MAROIFRS_ADMIN_PASSWORD", "")


def nom_admin_externe():
    return os.environ.get("MAROIFRS_ADMIN_USER", "")


def nom_admin(secret="", secret_nom=""):
    """Nom affiché de l'administrateur connecté."""
    if secret or mdp_admin_externe():
        return secret_nom or nom_admin_externe() or "admin"
    return ADMIN_DEFAUT["nom"]


def _norm_user(u):
    return " ".join(str(u or "").split()).casefold()


def _egal(a, b):
    return hmac.compare_digest(hashlib.sha256(str(a).encode()).digest(), hashlib.sha256(str(b).encode()).digest())


def connecter_admin(nom, mdp, secret="", d=None, secret_nom=""):
    """Retourne (ok, message). Accès admin : nom + mot de passe. Sources, par priorité : secrets Streamlit (`secret`, `secret_nom`), variables d'environnement
    (MAROIFRS_ADMIN_PASSWORD, MAROIFRS_ADMIN_USER), puis l'accès par défaut ci-dessus. 5 échecs bloquent la connexion 5 minutes."""
    fichier = _dossier(d) / "admin.json"
    etat = _lire(fichier, {"echecs": 0, "bloque_jusqua": 0})
    reste = int(etat.get("bloque_jusqua", 0) - time.time())
    if reste > 0:
        return False, f"Trop d'essais. Réessayez dans {reste // 60 + 1} minute(s)."
    attendu = secret or mdp_admin_externe()
    if attendu:
        nom_attendu = secret_nom or nom_admin_externe() or "admin"
        ok = _egal(_norm_user(nom), _norm_user(nom_attendu)) & _egal(mdp or "", attendu)
    else:
        ok = _egal(_norm_user(nom), _norm_user(ADMIN_DEFAUT["nom"])) & _verifier(mdp or "", ADMIN_DEFAUT["sel"], ADMIN_DEFAUT["hash"])
    if ok:
        etat["echecs"], etat["bloque_jusqua"] = 0, 0
        _ecrire(fichier, etat)
        journaliser(nom_admin(secret, secret_nom), "connexion admin", d=d)
        return True, "Connecté."
    etat["echecs"] = int(etat.get("echecs", 0)) + 1
    if etat["echecs"] >= ESSAIS_MAX:
        etat["echecs"], etat["bloque_jusqua"] = 0, time.time() + BLOCAGE_S
    _ecrire(fichier, etat)
    journaliser("admin", "échec de connexion admin", d=d)
    return False, "Nom ou mot de passe incorrect."


def synthese(d=None):
    """Résumé pour l'admin : liste d'entreprises avec nombre de fichiers et dernière activité, plus totaux."""
    lignes, total_f, total_o = [], 0, 0
    for ident, c in _comptes(d).items():
        fs = fichiers(ident, d)
        total_f += len(fs)
        total_o += sum(f["taille"] for f in fs)
        lignes.append({"id": ident, "nom": c["nom"], "cree": c.get("cree", ""), "nb": len(fs), "volume": sum(f["taille"] for f in fs),
                       "dernier": fs[0]["date"] if fs else "—"})
    lignes.sort(key=lambda x: x["nom"].lower())
    return {"entreprises": lignes, "nb_fichiers": total_f, "volume": total_o}

"""Assistant MaroIFRS : recherche sur le web quand une connexion existe, sinon réponse hors ligne, avec mémoire enregistrée. Aucune clé à saisir.

Ordre de réponse à chaque question :
  1. connexion Internet disponible -> recherche web (sources de confiance classées en premier), réponse ENREGISTRÉE dans la mémoire locale ;
  2. sinon, réponse déjà enregistrée lors d'une session précédente en ligne (mémoire locale) ;
  3. sinon, fiches et référentiel locaux (referentiel_ifrs.json, referentiel_cgnc.json), sans Internet ;
  4. sinon : « Pas de réponse disponible ».
Rien n'est inventé : les réponses en ligne sont des extraits de pages trouvées, avec leur lien. Seule la question part en ligne ; aucune balance ni
donnée d'entreprise n'est envoyée.
"""
from __future__ import annotations

import json
import math
import os
import re
import socket
import unicodedata
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

import guide_application
DOSSIER = Path(__file__).resolve().parent
FICHIER_MEMOIRE = DOSSIER / "donnees_assistant" / "memoire_assistant.json"
MAX_MISES_A_JOUR = 8                # questions réactualisées par clic sur « Mettre à jour »
DELAI_WEB = 6.0                     # secondes avant de considérer qu'il n'y a pas de connexion
SEUIL_LOCAL = 2.0                   # score minimal du référentiel local pour répondre
SEUIL_MEMOIRE = 0.6                 # similarité minimale (Jaccard) pour réutiliser une réponse enregistrée

_VIDES = set("""le la les un une des du de d l et ou en au aux a est sont ce cet cette ces que qui quoi quel quelle quels quelles dans pour par sur
avec sans sous plus moins comment pourquoi faut il elle on je tu nous vous ils elles mon ma mes ton ta tes son sa ses notre votre leur leurs se si
ne pas y the of and to is are what how quand dois doit peut peux puis donc alors aussi tout tous toute toutes etre avoir fait faire""".split())


def _norm(t: str) -> str:
    t = unicodedata.normalize("NFD", str(t or "").lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9 ]+", " ", t)


def _tokens(t: str) -> list[str]:
    return [w for w in _norm(t).split() if len(w) >= 3 and w not in _VIDES]


def _radicaux(t: str) -> list[str]:
    """Radical de 5 lettres : « consolider », « consolidation », « consolidés » se rejoignent."""
    return [w[:5] for w in _tokens(t)]


def _refs_dans(question: str) -> set[str]:
    """« ias 12 », « IAS12 », « ifrs 3 » -> {'IAS 12', 'IFRS 3'}."""
    return {f"{m.group(1).upper()} {m.group(2)}" for m in re.finditer(r"\b(ias|ifrs)\s*[- ]?\s*(\d{1,2})\b", _norm(question))}


# ------------------------------ référentiel local ------------------------------
class Referentiel:
    def __init__(self, dossier: Path = DOSSIER):
        self.ifrs = json.loads((dossier / "referentiel_ifrs.json").read_text(encoding="utf-8"))
        try:
            self.cgnc = json.loads((dossier / "referentiel_cgnc.json").read_text(encoding="utf-8"))
        except Exception:
            self.cgnc = {"comptes": {}}
        self.docs = []
        for n in self.ifrs.get("normes", []):
            texte = " ".join([n["ref"], n.get("titre", ""), n.get("resume", ""), " ".join(n.get("points", [])), n.get("cgnc", ""),
                              " ".join(n.get("comptes", []))])
            self.docs.append((n, _radicaux(texte)))
        n_docs = max(len(self.docs), 1)
        df: dict[str, int] = {}
        for _, toks in self.docs:
            for w in set(toks):
                df[w] = df.get(w, 0) + 1
        self.idf = {w: math.log(1 + n_docs / c) for w, c in df.items()}

    def chercher(self, question: str, k: int = 3):
        refs = _refs_dans(question)
        q = set(_radicaux(question))
        res = []
        for n, toks in self.docs:
            ts = set(toks)
            s = sum(self.idf.get(w, 0) for w in q & ts)
            if n["ref"] in refs:
                s += 10
            if s > 0:
                res.append((s, n))
        res.sort(key=lambda x: -x[0])
        return res[:k]

    def compte(self, question: str):
        """Numéros de compte CGNC cités dans la question (3 à 4 chiffres) et leur libellé du plan comptable local."""
        out = []
        comptes = self.cgnc.get("comptes", {})
        for m in re.finditer(r"\b(\d{3,4})\b", question):
            num = m.group(1)
            lib = comptes.get(num) if isinstance(comptes, dict) else None
            if isinstance(lib, dict):
                lib = lib.get("libelle") or lib.get("lib")
            if lib:
                out.append((num, str(lib)))
        return out


# ------------------------------ fiches rédigées (cohérentes avec le moteur de MaroIFRS) ------------------------------
# declencheurs : liste de groupes ; la fiche répond si TOUS les radicaux d'un groupe figurent dans la question.
FICHES = [
    {"titre": "Provisions réglementées (compte 135) : traitement IFRS", "ref": "IAS 37 / IAS 12 / IAS 1",
     "declencheurs": [["provi", "regle"], ["135"]],
     "texte": "Une provision réglementée est une provision purement fiscale du CGNC : elle ne répond pas aux critères de l'IAS 37 (obligation actuelle, sortie probable, "
              "estimation fiable). En IFRS elle disparaît du passif. MaroIFRS la reclasse en réserves, nette d'impôt différé : réserves + provision × (1 − taux) "
              "et impôt différé passif = provision × taux (IAS 12). Exemple : 100 de provision à 20 % -> +80 de réserves et 20 d'impôt différé passif."},
    {"titre": "Non-valeurs (comptes 21 et 281) : traitement IFRS", "ref": "IAS 38.69 / IAS 1",
     "declencheurs": [["non", "valeu"], ["frais", "prelim"], ["charg", "repar"], ["compt", "21"], ["compt", "281"]],
     "texte": "Frais préliminaires, charges à répartir et primes de remboursement ne sont pas des actifs en IFRS : IAS 38.69 impose de les passer en charges. "
              "MaroIFRS élimine la valeur nette à l'actif, impute les capitaux propres d'ouverture de (valeur nette × (1 − taux)) et constate un impôt différé actif "
              "de (valeur nette × taux). Aucun montant n'est modifié sans balance équilibrée."},
    {"titre": "Quand et comment consolider une filiale (contrôle IFRS 10)", "ref": "IFRS 10",
     "declencheurs": [["conso", "filia"], ["conso", "quand"], ["conso", "contr"], ["contr", "filia"], ["integ", "globa"], ["perim"]],
     "texte": "On consolide par intégration globale lorsque l'entité détient le contrôle : pouvoir sur l'entité, exposition à des rendements variables et capacité "
              "d'utiliser son pouvoir pour influer sur ces rendements (IFRS 10.7). Plus de 50 % des droits de vote est une présomption, pas un automatisme, et un "
              "contrôle est possible à 50 % ou moins avec une justification écrite. Entre 20 % et 50 % : influence notable, mise en équivalence (IAS 28). Moins de "
              "20 % : IFRS 9. MaroIFRS ne passe jamais automatiquement en intégration globale au-dessus de 20 % : la méthode est décidée et justifiée par l'utilisateur."},
    {"titre": "Goodwill et intérêts minoritaires (IFRS 3)", "ref": "IFRS 3.32 / IFRS 3.19",
     "declencheurs": [["goodw"], ["ecart", "acqui"], ["minor"], ["regro", "entre"], ["partic", "contr"]],
     "texte": "Goodwill = contrepartie transférée + intérêts ne conférant pas le contrôle (NCI) + juste valeur de la participation déjà détenue − actifs nets "
              "identifiables à la juste valeur (IFRS 3.32). NCI à l'acquisition : soit la quote-part des actifs nets identifiables (goodwill partiel), soit la juste "
              "valeur des NCI (goodwill complet, IFRS 3.19). Un résultat négatif est un profit sur acquisition à titre d'opportunité, à justifier. Le goodwill n'est "
              "pas amorti : test de dépréciation annuel (IAS 36)."},
    {"titre": "Intérêts ne conférant pas le contrôle (NCI) en consolidation", "ref": "IFRS 10.22 / IFRS 10.B94",
     "declencheurs": [["nci"], ["interet", "contr"], ["interet", "minor"], ["part", "tiers"]],
     "texte": "Le NCI est la part des capitaux propres et du résultat de la filiale qui revient aux autres actionnaires : NCI = NCI à l'acquisition + (1 − % d'intérêt) × "
              "(variation des capitaux propres depuis l'acquisition). Le résultat se partage entre propriétaires et NCI même si le NCI devient négatif (IFRS 10.B94)."},
    {"titre": "Éliminations intragroupe", "ref": "IFRS 10.B86",
     "declencheurs": [["intra"], ["elimi"], ["operat", "group"], ["marge", "stock"]],
     "texte": "On élimine entièrement les actifs, passifs, capitaux propres, produits, charges et flux intragroupe : créances et dettes, comptes courants, prêts et intérêts, "
              "ventes et achats, dividendes. La marge non réalisée sur stock ou immobilisation est éliminée avec un impôt différé (IAS 12) ; elle est supportée "
              "par le NCI si la filiale vendeuse en a. Les montants sont saisis ou importés par l'utilisateur, jamais inventés."},
    {"titre": "Tableau des flux de trésorerie (IAS 7)", "ref": "IAS 7.18",
     "declencheurs": [["flux"], ["tresor", "tablea"], ["tft"]],
     "texte": "IAS 7 distingue flux d'exploitation, d'investissement et de financement ; la méthode indirecte part du résultat net et corrige les éléments non monétaires et "
              "les variations du besoin en fonds de roulement. MaroIFRS l'établit à partir de deux bilans (N et N-1, présents dans les liasses) et vérifie que la somme "
              "des flux égale la variation de trésorerie. Les flux d'investissement et de dividendes sont des flux nets déduits."},
    {"titre": "Impôts différés (IAS 12)", "ref": "IAS 12.15 / IAS 12.24",
     "declencheurs": [["impot", "diff"], ["ias", "12"], ["differes"], ["differe", "tempor"]],
     "texte": "Un impôt différé se constate sur chaque différence temporaire entre la valeur comptable et la base fiscale (IAS 12.15 et 12.24), au taux attendu à la "
              "reprise. Un actif d'impôt différé n'est reconnu que s'il est probable qu'un bénéfice imposable sera disponible. Le taux de MaroIFRS est un paramètre "
              "(20 % par défaut) à ajuster à la situation de la société (35 % au-delà de 100 M MAD de bénéfice)."},
    {"titre": "Fonds commercial et dépréciation (IAS 36)", "ref": "IAS 36.10 / IFRS 3",
     "declencheurs": [["fonds", "comm"], ["deprec"], ["ias", "36"]],
     "texte": "Le goodwill et les actifs incorporels à durée indéterminée ne sont pas amortis : test de dépréciation au moins une fois par an (IAS 36.10), en comparant la "
              "valeur comptable à la valeur recouvrable (la plus élevée de la juste valeur nette des coûts de vente et de la valeur d'utilité). Un fonds commercial "
              "acheté en CGNC doit être rapproché d'un regroupement d'entreprises (IFRS 3) ou d'un actif incorporel."},
    {"titre": "Crédit-bail et loyers (IFRS 16)", "ref": "IFRS 16.22",
     "declencheurs": [["credit", "bail"], ["locat"], ["ifrs", "16"], ["loyer"]],
     "texte": "IFRS 16 supprime la distinction location simple / financement chez le preneur : un droit d'utilisation et une dette locative sont constatés à l'origine. "
              "Le CGNC passe les loyers en charges (comptes 6131 et 6132). MaroIFRS repère ces comptes mais ne chiffre pas le retraitement sans durée, loyers et taux "
              "d'actualisation du contrat."},
    {"titre": "Engagements de retraite (IAS 19)", "ref": "IAS 19.67",
     "declencheurs": [["retrai"], ["indemn", "fin"], ["ias", "19"], ["avantag", "person"]],
     "texte": "Les régimes à prestations définies se mesurent par la méthode des unités de crédit projetées (IAS 19.67) avec hypothèses de salaires, mortalité et actualisation. "
              "Les écarts actuariels vont en autres éléments du résultat global. Le CGNC ne comptabilise souvent que des provisions pour congés : MaroIFRS signale "
              "l'engagement mentionné dans l'ETIC mais ne l'évalue pas sans étude actuarielle."},
    {"titre": "Capitaux propres : exactitude du passage CGNC vers IFRS", "ref": "MaroIFRS",
     "declencheurs": [["capit", "propr", "ifrs"], ["passa", "cgnc"], ["conve", "cgnc"]],
     "texte": "Capitaux propres IFRS = capitaux propres CGNC − non-valeurs × (1 − taux) − provisions réglementées × taux (celles-ci étant déjà dans les capitaux propres "
              "assimilés CGNC). Le bilan IFRS doit équilibrer : actif IFRS = actif CGNC − non-valeurs + impôt différé actif, passif IFRS = capitaux propres IFRS + autres "
              "passifs + impôt différé passif. Non chiffrés : IFRS 16, IFRS 9, IAS 2 (valeur nette de réalisation), IAS 37, IAS 19, IAS 21."},
]


def fiche_locale(question: str):
    toks = _tokens(question)
    sont = lambda rad: any(t.startswith(rad) for t in toks)
    trouvees = []
    for f in FICHES:
        if any(all(sont(r) for r in groupe) for groupe in f["declencheurs"]):
            trouvees.append(f)
    return trouvees[:2]


def reponse_locale(question: str, ref: Referentiel | None = None):
    """Retourne (texte markdown, [sources]) ou (None, []) si le référentiel local ne contient rien de pertinent."""
    ref = ref or Referentiel()
    trouves = [(s, n) for s, n in ref.chercher(question) if s >= SEUIL_LOCAL]
    comptes = ref.compte(question)
    fiches = fiche_locale(question)
    if not trouves and not comptes and not fiches:
        return None, []
    parties = []
    for f in fiches:
        parties.append(f"**{f['titre']}**\n\n{f['texte']}")
    if fiches:
        trouves = trouves[:1]      # une fiche rédigée suffit : on n'ajoute qu'une norme du référentiel
    for num, lib in comptes[:3]:
        parties.append(f"**Compte CGNC {num}** : {lib}.")
    sources = [f"{f['ref']} (fiche MaroIFRS)" for f in fiches]
    for s, n in trouves[:2]:
        bloc = [f"**{n['ref']} — {n.get('titre', '')}**", n.get("resume", "")]
        if n.get("statut"):
            bloc.append(f"*Statut : {n['statut']}*")
        if n.get("points"):
            bloc.append("\n".join(f"- {p}" for p in n["points"]))
        if n.get("cgnc"):
            bloc.append(f"**Côté CGNC :** {n['cgnc']}")
        if n.get("comptes"):
            bloc.append("Comptes concernés : " + ", ".join(n["comptes"]))
        parties.append("\n\n".join(b for b in bloc if b))
        sources.append(f"{n['ref']} (résumé du référentiel local, mis à jour le {ref.ifrs.get('mise_a_jour', '?')})")
    sources.append(ref.ifrs.get("lien_officiel", "https://www.ifrs.org"))
    return "\n\n---\n\n".join(parties), sources


# ------------------------------ mémoire enregistrée ------------------------------
def _lire_memoire(chemin: Path = FICHIER_MEMOIRE) -> list[dict]:
    try:
        d = json.loads(chemin.read_text(encoding="utf-8"))
        return d if isinstance(d, list) else []
    except Exception:
        return []


def _ecrire_memoire(items: list[dict], chemin: Path = FICHIER_MEMOIRE) -> bool:
    try:
        chemin.parent.mkdir(parents=True, exist_ok=True)
        tmp = chemin.with_suffix(".tmp")
        tmp.write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")
        tmp.replace(chemin)
        return True
    except Exception:
        return False


def _similarite(a: str, b: str) -> float:
    sa, sb = set(_tokens(a)), set(_tokens(b))
    return len(sa & sb) / len(sa | sb) if sa and sb else 0.0


def chercher_memoire(question: str, chemin: Path = FICHIER_MEMOIRE):
    meilleur, score = None, 0.0
    for it in _lire_memoire(chemin):
        s = _similarite(question, it.get("question", ""))
        if s > score:
            meilleur, score = it, s
    return meilleur if score >= SEUIL_MEMOIRE else None


def enregistrer(question: str, reponse: str, sources: list[str], chemin: Path = FICHIER_MEMOIRE) -> bool:
    """Ajoute ou remplace (même question, ou question quasi identique) la réponse en ligne enregistrée."""
    items = _lire_memoire(chemin)
    entree = {"question": question.strip(), "reponse": reponse, "sources": sources, "date": datetime.now().strftime("%d/%m/%Y %H:%M"),
              "date_iso": datetime.now().isoformat(timespec="seconds")}
    for i, it in enumerate(items):
        if _similarite(question, it.get("question", "")) >= 0.85:
            items[i] = entree
            break
    else:
        items.append(entree)
    return _ecrire_memoire(items[-200:], chemin)


# ------------------------------ recherche web (sans clé) ------------------------------
import html as _html

UA = "Mozilla/5.0 (compatible; MaroIFRS/1.0; assistant pedagogique)"
DOMAINES_FIABLES = ("ifrs.org", "iasplus.com", "efrag.org", "tax.gov.ma", "oec.ma", "cnc.finances.gov.ma", "finances.gov.ma", "ammc.ma",
                    "bkam.ma", "fr.wikipedia.org", "pwc.com", "pwc.fr", "deloitte.com", "kpmg.com", "ey.com", "mazars", "ordre-experts-comptables.fr",
                    "compagnie-cncc.fr", "ifrs.fr")


def _http_get(url: str, delai: float = DELAI_WEB) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "fr-FR,fr;q=0.9"})
    with urllib.request.urlopen(req, timeout=delai) as r:
        return r.read().decode("utf-8", errors="replace")


def _nettoyer(t: str) -> str:
    return re.sub(r"\s+", " ", _html.unescape(re.sub(r"<[^>]+>", " ", t or ""))).strip()


def _domaine(url: str) -> str:
    m = re.match(r"https?://([^/]+)", url)
    return (m.group(1) if m else "").lower().removeprefix("www.")


def _fiable(url: str) -> bool:
    d = _domaine(url)
    return any(d == f or d.endswith("." + f) or f in d for f in DOMAINES_FIABLES)


def analyser_duckduckgo(page: str) -> list[dict]:
    """Extrait (titre, extrait, url) de la page de résultats HTML de DuckDuckGo."""
    from urllib.parse import unquote, urlparse, parse_qs
    if "anomaly" in page.lower() and "result__a" not in page:
        return []
    res = []
    for bloc in page.split('class="result__a"')[1:]:
        m = re.match(r'[^>]*href="([^"]+)"[^>]*>(.*?)</a>', bloc, re.S)
        if not m:
            continue
        href = _html.unescape(m.group(1))
        if "uddg=" in href:
            href = unquote(parse_qs(urlparse(href if href.startswith("http") else "https:" + href).query).get("uddg", [href])[0])
        sn = re.search(r'class="result__snippet"[^>]*>(.*?)</a>', bloc, re.S)
        res.append({"titre": _nettoyer(m.group(2)), "extrait": _nettoyer(sn.group(1)) if sn else "", "url": href})
    return [r for r in res if r["url"].startswith("http") and r["titre"]]


def analyser_wikipedia(texte_json: str) -> list[dict]:
    d = json.loads(texte_json)
    out = []
    for it in (d.get("query", {}).get("search") or []):
        titre = it.get("title", "")
        out.append({"titre": titre, "extrait": _nettoyer(it.get("snippet", "")),
                    "url": "https://fr.wikipedia.org/wiki/" + titre.replace(" ", "_")})
    return out


def recherche_web(question: str, http=_http_get) -> list[dict]:
    """Retourne jusqu'à 4 résultats, sources fiables d'abord. Liste vide = pas de connexion ou aucun résultat. N'envoie que la question."""
    from urllib.parse import quote_plus
    resultats = []
    for etape in ("ddg", "wiki"):
        try:
            if etape == "ddg":
                resultats = analyser_duckduckgo(http("https://html.duckduckgo.com/html/?q=" + quote_plus(question + " IFRS CGNC Maroc norme")))
            else:
                resultats = analyser_wikipedia(http("https://fr.wikipedia.org/w/api.php?action=query&list=search&format=json&srlimit=4&srsearch="
                                                    + quote_plus(question)))
        except Exception:
            resultats = []
        if resultats:
            break
    resultats.sort(key=lambda r: 0 if _fiable(r["url"]) else 1)         # tri stable : l'ordre du moteur est conservé dans chaque groupe
    return resultats[:4]


def reponse_en_ligne(question: str, ref: Referentiel | None = None, http=_http_get):
    """Retourne (texte, sources) ou lève RuntimeError si le web ne donne rien (hors connexion ou aucun résultat)."""
    res = recherche_web(question, http)
    if not res:
        raise RuntimeError("Pas de connexion Internet ou aucun résultat trouvé sur le web.")
    lignes = ["**Ce que disent les sources trouvées sur le web :**", ""]
    for r in res:
        marque = " (source de référence)" if _fiable(r["url"]) else ""
        lignes.append(f"- **{r['titre']}** — {_domaine(r['url'])}{marque}" + (f" : {r['extrait'][:320]}" if r["extrait"] else ""))
    local, _ = reponse_locale(question, ref)
    if local:
        lignes += ["", "---", "", "**Rappel du référentiel MaroIFRS :**", "", local]
    return "\n".join(lignes), [r["url"] for r in res]


# ------------------------------ orchestrateur ------------------------------
def repondre(question: str, mode: str = "auto", ref: Referentiel | None = None, chemin_memoire: Path = FICHIER_MEMOIRE, http=_http_get):
    """Retourne dict {texte, sources, origine, date, avis}. origine : 'en_ligne' | 'memoire' | 'local' | 'aucune'.
    mode : 'auto' (web si une connexion existe) ou 'hors_ligne' (n'appelle jamais le réseau)."""
    question = (question or "").strip()
    avis = []
    if not question:
        return {"texte": "", "sources": [], "origine": "aucune", "date": None, "avis": avis}
    ref = ref or Referentiel()
    # Questions sur la plateforme elle-même : réponse du guide de l'application (le web n'apporterait rien).
    g_texte, g_titre, g_force = guide_application.reponse_application(question)
    fiches = fiche_locale(question)
    if g_texte and (g_force >= 2 or (not fiches and (g_force == 1 or (g_force == 0 and not _refs_dans(question))))):
        return {"texte": g_texte, "sources": [], "origine": "local", "date": None, "avis": []}
    if mode == "auto":
        try:
            texte, src = reponse_en_ligne(question, ref, http)
            if not enregistrer(question, texte, src, chemin_memoire):
                avis.append("Réponse non enregistrée (dossier non inscriptible).")
            return {"texte": texte, "sources": src, "origine": "en_ligne", "date": datetime.now().strftime("%d/%m/%Y %H:%M"), "avis": avis}
        except RuntimeError:
            avis.append("Hors ligne : réponse tirée des documents enregistrés.")
    m = chercher_memoire(question, chemin_memoire)
    if m:
        return {"texte": m["reponse"], "sources": m.get("sources", []), "origine": "memoire", "date": m.get("date"), "avis": avis}
    texte, src = reponse_locale(question, ref)
    if texte:
        return {"texte": texte, "sources": src, "origine": "local", "date": ref.ifrs.get("mise_a_jour"), "avis": avis}
    return {"texte": "Pas de réponse disponible.", "sources": [], "origine": "aucune", "date": None, "avis": []}


def mettre_a_jour(ref: Referentiel | None = None, chemin_memoire: Path = FICHIER_MEMOIRE, http=_http_get, maximum: int = MAX_MISES_A_JOUR):
    """Réactualise sur le web les réponses enregistrées les plus anciennes. Retourne (nb_mises_a_jour, message d'erreur éventuel)."""
    ref = ref or Referentiel()
    items = sorted(_lire_memoire(chemin_memoire), key=lambda it: it.get("date_iso", ""))[:maximum]
    ok = 0
    for it in items:
        try:
            texte, src = reponse_en_ligne(it["question"], ref, http)
        except RuntimeError as e:
            return ok, str(e)
        enregistrer(it["question"], texte, src, chemin_memoire)
        ok += 1
    return ok, ""


# ------------------------------ interface Streamlit (fenêtre de chat) ------------------------------
ORIGINES = {"en_ligne": "Recherche web", "memoire": "Réponse enregistrée", "local": "Documents MaroIFRS", "aucune": ""}
SUGGESTIONS = ["Comment importer mes documents ?", "Que contient l'Espace client ?", "Comment obtenir le rapport PDF ?", "Que sont les provisions réglementées ?"]
MAX_ECHANGES_AFFICHES = 8


def _poser(question: str):
    """Répond (web si connexion, sinon mémoire puis documents) et ajoute l'échange à la conversation. Les réponses web sont enregistrées en silence ;
    à la première réponse en ligne de la session, quelques réponses enregistrées sont réactualisées en silence."""
    import streamlit as st
    r = repondre(question, "auto", _ref_cache())
    st.session_state.setdefault("assistant_hist", []).append({"question": question.strip(), **r})
    if r["origine"] == "en_ligne" and not st.session_state.get("assistant_maj_faite"):
        st.session_state["assistant_maj_faite"] = True
        try:
            mettre_a_jour(_ref_cache(), maximum=2)
        except Exception:
            pass


def _clic_suggestion(texte: str):
    import streamlit as st
    st.session_state["assistant_attente"] = texte


def _tete_html() -> str:
    return ('<div class="as-tete"><span class="as-av">' + ICONE_SVG + '</span><div><b>Assistant MaroIFRS</b>'
            '<small>Posez vos questions sur la plateforme et sur les normes</small></div></div>')


def afficher(st):
    """Fenêtre de chat : en-tête, bulle d'accueil, échanges dans l'ordre, zone de saisie en bas. Aucune mention technique (origine des réponses, mémoire)."""
    st.markdown(_tete_html(), unsafe_allow_html=True)
    hist = st.session_state.setdefault("assistant_hist", [])
    zone = st.container()
    with st.container(key="assistant_saisie"):
        try:
            formulaire = st.form("assistant_form", clear_on_submit=True, border=False)
        except TypeError:                       # Streamlit plus ancien : pas de paramètre border
            formulaire = st.form("assistant_form", clear_on_submit=True)
        with formulaire:
            c1, c2 = st.columns([5, 1.4], vertical_alignment="center")
            q = c1.text_input("Votre message", key="assistant_q", label_visibility="collapsed", placeholder="Écrivez votre message ici...")
            envoyer = c2.form_submit_button("Envoyer", type="primary", icon=":material/send:")
    attente = st.session_state.pop("assistant_attente", None)
    question = attente or (q if envoyer and q.strip() else None)
    if question:
        with zone:
            with st.spinner("Je réfléchis..."):
                _poser(question)
    with zone:
        with st.chat_message("assistant"):
            st.markdown("Bonjour ! Je suis l'assistant MaroIFRS. Je peux vous guider sur la plateforme (importer vos documents, comprendre les résultats, obtenir "
                        "un rapport, les espaces client et admin…) et sur les normes IFRS, le CGNC et la consolidation. Que souhaitez-vous savoir ?")
        if not hist:
            for i, texte in enumerate(SUGGESTIONS):
                st.button(texte, key=f"assistant_sugg_{i}", on_click=_clic_suggestion, args=(texte,), use_container_width=True)
        for h in hist[-MAX_ECHANGES_AFFICHES:]:
            with st.chat_message("user"):
                st.markdown(h["question"])
            with st.chat_message("assistant"):
                st.markdown(h["texte"])
    if hist:
        try:
            import streamlit.components.v1 as cv
            cv.html("<script>setTimeout(function(){try{window.parent.document.querySelectorAll('[data-testid=\"stPopoverBody\"]').forEach(function(e){e.scrollTop=e.scrollHeight;});}catch(x){}},250);</script>",
                    height=0)
        except Exception:
            pass


_REF = None


def _ref_cache():
    global _REF
    if _REF is None:
        _REF = Referentiel()
    return _REF


# ------------------------------ bouton flottant (visible sur toutes les pages) ------------------------------
# Icône : bulle de dialogue (assistant) contenant les barres croissantes du logo MaroIFRS (conversion et lecture des états financiers),
# avec une étincelle sable (intelligence artificielle) ; couleurs de la charte (pétrole, sable).
ICONE_SVG = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
             '<circle cx="32" cy="32" r="30.5" fill="#0F4C5C" stroke="#D6A85C" stroke-width="2"/>'
             '<path d="M23 15h18a9 9 0 0 1 9 9v10a9 9 0 0 1-9 9H31l-9 7 1.6-7.4A9 9 0 0 1 14 34V24a9 9 0 0 1 9-9z" fill="#F5F3EE"/>'
             '<rect x="21" y="30" width="5" height="7" rx="1.6" fill="#0F4C5C"/><rect x="29.5" y="25" width="5" height="12" rx="1.6" fill="#0F4C5C"/>'
             '<rect x="38" y="20" width="5" height="17" rx="1.6" fill="#0F4C5C"/>'
             '<path d="M48 5l2.2 5.1 5.1 2.2-5.1 2.2L48 19.6l-2.2-5.1-5.1-2.2 5.1-2.2z" fill="#D6A85C"/></svg>')


def css_flottant() -> str:
    uri = "data:image/svg+xml;utf8," + ICONE_SVG.replace("#", "%23").replace('"', "'")
    return ("<style>"
            ".st-key-assistant_flottant{position:fixed !important;right:22px;bottom:22px;z-index:999999;width:auto !important;}"
            ".st-key-assistant_flottant button{width:64px !important;height:64px !important;min-height:64px !important;padding:0 !important;"
            "border-radius:50% !important;border:0 !important;background:url(\"" + uri + "\") center/contain no-repeat !important;"
            "box-shadow:0 8px 22px rgba(10,42,51,.38);transition:transform .15s ease, box-shadow .15s ease;}"
            ".st-key-assistant_flottant button:hover{transform:scale(1.07);box-shadow:0 10px 26px rgba(10,42,51,.5);}"
            ".st-key-assistant_flottant button *{display:none !important;}"
            "[data-testid='stPopoverBody']{width:min(440px,92vw) !important;max-height:75vh;overflow-y:auto;}"
            ".st-key-assistant_saisie{position:sticky;bottom:0;z-index:5;background:#FFFFFF;padding:.5rem 0 .2rem 0;border-top:1px solid #E1DACB;}"
            ".st-key-assistant_saisie [data-testid='stForm']{border:0 !important;padding:0 !important;}"
            ".st-key-assistant_saisie [data-testid='stHorizontalBlock']{gap:.4rem !important;flex-wrap:nowrap !important;}"
            ".st-key-assistant_saisie input{border-radius:999px !important;}"
            ".st-key-assistant_saisie button{border-radius:999px !important;white-space:nowrap;}"
            ".as-tete{display:flex;align-items:center;gap:.75rem;background:linear-gradient(135deg,#0A2A33,#0F4C5C);color:#FFFFFF;border-radius:14px;padding:.7rem .9rem;margin:0 0 .7rem 0;}"
            ".as-tete b{display:block;font-size:1.02rem;color:#FFFFFF;}.as-tete small{display:block;color:#D6E4E7;font-size:.78rem;line-height:1.3;}"
            ".as-av{flex:none;width:40px;height:40px;display:block;}.as-av svg{width:100%;height:100%;display:block;}"
            "[data-testid='InputInstructions']{display:none !important;}"
            ".st-key-assistant_saisie [data-testid='stColumn']{min-width:0 !important;}"
            "@media(max-width:760px){.st-key-assistant_flottant{right:14px;bottom:14px;}.st-key-assistant_flottant button{width:56px !important;height:56px !important;min-height:56px !important;}"
            "[data-testid='stPopoverBody']{width:94vw !important;max-height:82vh;}"
            ".st-key-assistant_saisie button p{display:none !important;}.st-key-assistant_saisie button{padding:0 .9rem !important;min-width:3rem;}"
            ".as-tete small{font-size:.74rem;}}"
            "@media print{.st-key-assistant_flottant{display:none !important;}}"
            "</style>")


def flottant(st):
    """Bouton rond en bas à droite, présent sur toutes les pages ; il ouvre l'assistant dans une fenêtre."""
    st.markdown(css_flottant(), unsafe_allow_html=True)
    with st.container(key="assistant_flottant"):
        try:
            fenetre = st.popover("Assistant IA", help="Assistant MaroIFRS : posez vos questions sur la plateforme et sur les normes")
        except TypeError:
            fenetre = st.popover("Assistant IA")
        with fenetre:
            afficher(st)

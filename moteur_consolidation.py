"""MaroIFRS - moteur de consolidation IFRS (IFRS 10, IFRS 3, IAS 28, IAS 1, IAS 12).

Module autonome (aucune dépendance à Streamlit). Il NE remplace PAS la conversion individuelle CGNC -> IFRS : il l'utilise pour chaque société,
puis harmonise, consolide et produit les états consolidés. Aucun compte CGNC n'est jamais additionné directement.

Chaîne de traitement
  1. contrôle des données (valider)                      : bloquants (rien n'est produit) et avertissements
  2. conversion IFRS de CHAQUE société (convertir_ifrs)  : non-valeurs, provisions réglementées, impôts différés, provisions 15 / 45
  3. harmonisation propre à chaque filiale               : ajustements saisis (poste, montant, contrepartie, justification)
  4. périmètre et méthode                                : pourcentages de droits de vote / d'intérêt (indirect compris), évaluation du contrôle
  5. IFRS 3 : goodwill à la date d'acquisition ; élimination des titres contre les capitaux propres À LA DATE D'ACQUISITION
  6. éliminations intragroupe, marges internes (avec impôt différé), dividendes ; mise en équivalence (IAS 28)
  7. états consolidés + tableaux de justification + contrôles + rapprochements

Formules (MAD ; E = capitaux propres IFRS harmonisés de clôture ; E0 = capitaux propres à la date d'acquisition ; i = intérêt économique du groupe)
  Actif net identifiable acquis     = E0 + écart de juste valeur (net d'impôt différé)
  NCI à l'acquisition (partiel)     = (1 - i) x actif net identifiable          (IFRS 3.19 (b))
  NCI à l'acquisition (complet)     = juste valeur des NCI saisie               (IFRS 3.19 (a))
  Goodwill                          = contrepartie transférée + NCI + juste valeur de l'intérêt antérieur - actif net identifiable   (IFRS 3.32)
  NCI de clôture                    = NCI à l'acquisition + (1 - i) x (E - E0 - amortissement cumulé de l'écart de juste valeur)
  Résultat NCI                      = (1 - i) x (résultat - dividendes intragroupe reçus - amortissement de l'écart de juste valeur)
  Valeur de mise en équivalence     = coût des titres + i x (E - E0 - amortissement cumulé) - dépréciation cumulée
  Marge interne non réalisée        = montant x (1 - taux d'impôt) en résultat ; montant x taux d'impôt en impôt différé actif (IAS 12)

Limites volontaires (affichées dans le résultat) : pas de conversion de devises (IAS 21), pas de variation de pourcentage en cours d'exercice,
pas de cession en cours d'exercice, pas de tableau des flux sans bilan d'ouverture, états de l'exercice seulement (pas de comparatif).
"""
from __future__ import annotations

import datetime as dt

import pandas as pd

from consolidation_groupe import TOL, _solde, agregats, preparer

CH_ACTIF = ["incorp", "corp", "financ", "stocks", "clients", "autres_creances", "vmp", "dispo", "dta"]
CH_PASSIF = ["emprunts", "fourn", "autres_dettes", "tres_passif", "prov", "dtl"]
CH_CPC = ["ca", "autres_prod", "achats", "perso", "autres_ch", "impt_tx", "dot", "fin", "non_cour", "impots"]
LIB_POSTE = {"incorp": "Immobilisations incorporelles", "corp": "Immobilisations corporelles", "financ": "Immobilisations financières",
             "stocks": "Stocks", "clients": "Clients", "autres_creances": "Autres créances", "vmp": "Valeurs mobilières de placement",
             "dispo": "Disponibilités", "dta": "Impôts différés actifs", "emprunts": "Emprunts et dettes financières", "fourn": "Fournisseurs",
             "autres_dettes": "Autres dettes", "tres_passif": "Trésorerie passif", "prov": "Provisions", "dtl": "Impôts différés passifs",
             "ca": "Chiffre d'affaires", "autres_prod": "Autres produits d'exploitation", "achats": "Achats consommés", "perso": "Charges de personnel",
             "autres_ch": "Autres charges d'exploitation", "impt_tx": "Impôts et taxes", "dot": "Dotations d'exploitation",
             "fin": "Résultat financier", "non_cour": "Éléments non courants", "impots": "Impôt sur les résultats"}
METHODES = {"MERE": "Société mère", "IG": "Intégration globale", "MEE": "Mise en équivalence", "HORS": "Hors périmètre (IFRS 9)"}
TYPES_INTRAGROUPE = ["Créance / dette", "Compte courant", "Prêt / emprunt", "Intérêts", "Vente / achat", "Marge en stock", "Marge en immobilisation", "Autre"]
ROLES = ["mere", "filiale", "associee", "coentreprise"]


# ------------------------------------------------------------------------------------------------ utilitaires
def _date(v):
    if v in (None, "") or (isinstance(v, float) and pd.isna(v)):
        return None
    if isinstance(v, dt.datetime):
        return v.date()
    if isinstance(v, dt.date):
        return v
    try:
        return dt.date.fromisoformat(str(v)[:10])
    except ValueError:
        return None


def _num(v, defaut=None):
    try:
        x = float(v)
        return defaut if pd.isna(x) else x
    except (TypeError, ValueError):
        return defaut


def _f(x):
    return f"{x:,.0f}".replace(",", " ")


def total_actif(ag):
    return sum(ag.get(c, 0.0) for c in CH_ACTIF)


def total_dettes(ag):
    return sum(ag.get(c, 0.0) for c in CH_PASSIF)


# ------------------------------------------------------------------------------------------------ 2. conversion IFRS d'une société
def convertir_ifrs(df: pd.DataFrame, taux_id: float = 0.20) -> dict:
    """Postes IFRS d'UNE société à partir de sa balance CGNC (comptes sociaux).
    Retraitements chiffrés : non-valeurs (21/281) éliminées, provisions réglementées (135) reclassées en réserves, impôt différé au taux `taux_id`,
    provisions (15 et 45). Les autres normes (IFRS 16, IFRS 9, IAS 37 détaillée, IAS 21...) ne sont PAS chiffrées : voir 'non_chiffre'."""
    d = preparer(df)
    s = lambda *p: _solde(d, *p)
    ag = agregats(d)
    ag["prov"] = -s("15", "45")
    ag["autres_dettes"] += s("45")                                  # le compte 45 est une provision, pas une dette
    nonval, preg = ag["nonval"], max(-s("135"), 0.0)
    ag["dta"], ag["dtl"] = nonval * taux_id, preg * taux_id
    cgnc = {"actif": total_actif(ag) - ag["dta"] + nonval, "fp": ag["fp"], "r_net": ag["r_net"], "ca": ag["ca"]}
    ag["fp"] = ag["fp"] - nonval * (1 - taux_id) - preg * taux_id    # non-valeurs nettes d'impôt différé ; 135 sorti des CP puis reclassé en réserves
    ag["retraitements"] = [
        {"Retraitement": "Non-valeurs (21 / 281) éliminées", "Base": nonval, "Effet capitaux propres": -nonval * (1 - taux_id), "Impôt différé": nonval * taux_id,
         "Norme": "IAS 38.69 / IAS 12"},
        {"Retraitement": "Provisions réglementées (135) reclassées en réserves", "Base": preg, "Effet capitaux propres": -preg * taux_id,
         "Impôt différé": -preg * taux_id, "Norme": "IAS 1 / IAS 12"}]
    ag["cgnc"] = cgnc
    ag["non_chiffre"] = [
        "IFRS 16 (contrats de location / crédit-bail) : droit d'utilisation et dette non comptabilisés",
        "IFRS 9 (pertes attendues) et IAS 2 (valeur nette de réalisation) : dépréciations CGNC reprises telles quelles",
        "IAS 37 : provisions CGNC reprises sans test des critères",
        "IAS 21 : écarts de conversion (27 / 17) repris sans passage par le résultat",
        "IAS 12 complet : impôts différés limités aux non-valeurs et aux provisions réglementées"]
    ag["equilibre"] = total_actif(ag) - total_dettes(ag) - ag["fp"]
    return ag


def harmoniser(ag: dict, ajustements: list[dict]) -> list[dict]:
    """Applique les ajustements d'harmonisation d'UNE filiale ; retourne les lignes de traçabilité.
    Ajustement : {poste (clé de bilan), variation (variation du poste), contrepartie ('reserves' | 'resultat'), ligne_cpc (si résultat), justification}.
    Effet sur les capitaux propres = variation (poste d'actif) ou - variation (poste de dettes)."""
    trace = []
    for a in ajustements or []:
        poste, var = a.get("poste"), _num(a.get("variation"), 0.0)
        if poste not in CH_ACTIF + CH_PASSIF or abs(var) < TOL:
            continue
        ag[poste] += var
        de = var if poste in CH_ACTIF else -var
        ag["fp"] += de
        cp = a.get("contrepartie", "reserves")
        if cp == "resultat":
            ligne = a.get("ligne_cpc") if a.get("ligne_cpc") in CH_CPC else "autres_ch"
            ag[ligne] += de
            ag["r_net"] += de
        trace.append({"Poste": LIB_POSTE[poste], "Variation (MAD)": var, "Effet capitaux propres (MAD)": de,
                      "Contrepartie": "Résultat" if cp == "resultat" else "Réserves", "Justification": a.get("justification", "")})
    return trace


# ------------------------------------------------------------------------------------------------ 4. contrôle et méthode
def evaluer_controle(e: dict, vote: float, eff: float) -> dict:
    """Évalue le contrôle (IFRS 10), l'influence notable (IAS 28) ou le contrôle conjoint (IFRS 11) ; jamais d'intégration globale automatique."""
    motifs, alertes = [], []
    pouvoir, rend = e.get("pouvoir"), e.get("rendements_variables")
    if e.get("co_controle"):
        return {"methode": "MEE", "motifs": ["Contrôle conjoint : co-entreprise comptabilisée par mise en équivalence (IFRS 11.24)."], "alertes": []}
    if vote > 50:
        motifs.append(f"{vote:.1f} % des droits de vote : contrôle présumé (IFRS 10.B35), à confirmer par le pouvoir et les rendements variables.")
        if e.get("droits_substantifs_tiers") or pouvoir is False or rend is False:
            alertes.append("Droits substantifs de tiers, absence de pouvoir ou de rendements variables déclarés : le contrôle n'est pas démontré (IFRS 10.7).")
            return {"methode": "A_ANALYSER", "motifs": motifs, "alertes": alertes}
        return {"methode": "IG", "motifs": motifs, "alertes": alertes}
    if 20 <= vote <= 50:
        motifs.append(f"{vote:.1f} % des droits de vote : influence notable présumée (IAS 28.5), pas de contrôle automatique.")
        if e.get("controle_de_fait"):
            alertes.append("Contrôle de fait déclaré : l'intégration globale exige de documenter le pouvoir et les rendements variables (IFRS 10.B38).")
            return {"methode": "A_ANALYSER", "motifs": motifs, "alertes": alertes}
        return {"methode": "MEE", "motifs": motifs, "alertes": alertes}
    if e.get("influence_notable"):
        return {"methode": "MEE", "motifs": [f"{vote:.1f} % des droits de vote avec influence notable déclarée (IAS 28.6)."], "alertes": []}
    return {"methode": "HORS", "motifs": [f"{vote:.1f} % des droits de vote : ni contrôle ni influence notable présumés ; titres en IFRS 9."], "alertes": []}


def _participations(e):
    return [p for p in (e.get("participations") or []) if p.get("detenteur")]


def resoudre_perimetre(entites: list[dict]) -> tuple[dict, list[str]]:
    """Méthode, intérêt économique (indirect compris) et droits de vote contrôlés par le groupe pour chaque société.
    Retourne ({nom: {...}}, bloquants)."""
    bloc, res = [], {}
    par_nom = {e["nom"]: e for e in entites}
    mere = next((e for e in entites if e.get("role") == "mere"), None)
    if mere is None:
        return {}, ["Aucune société mère désignée."]
    res[mere["nom"]] = {"methode": "MERE", "eff": 1.0, "vote": 100.0, "motifs": ["Société consolidante."], "alertes": []}
    attente = [e for e in entites if e is not mere]
    for _ in range(len(attente) + 2):
        for e in list(attente):
            parts = _participations(e)
            if not parts or any(p["detenteur"] not in par_nom for p in parts):
                continue
            if not all(p["detenteur"] in res for p in parts):
                continue
            conso = [p for p in parts if res[p["detenteur"]]["methode"] in ("MERE", "IG")]
            eff = sum(_num(p.get("pct_direct"), 0.0) / 100 * res[p["detenteur"]]["eff"] for p in conso)
            vote = sum(_num(p.get("pct_vote", p.get("pct_direct")), 0.0) for p in conso)
            ev = evaluer_controle(e, vote, eff)
            choix = e.get("methode") or None
            final = choix or ev["methode"]
            alertes = list(ev["alertes"])
            if final == "A_ANALYSER":
                bloc.append(f"{e['nom']} : le contrôle n'est pas démontré. Choisissez la méthode (IG avec justification, ou MEE) après analyse : {' '.join(ev['alertes'])}")
                final = "HORS"
            elif final == "IG" and ev["methode"] != "IG":
                if not (str(e.get("justification_controle") or "").strip() and e.get("pouvoir") and e.get("rendements_variables")):
                    bloc.append(f"{e['nom']} : intégration globale demandée avec {vote:.1f} % des droits de vote. IFRS 10 exige de justifier le pouvoir, "
                                "les rendements variables et leur lien (renseignez-les et la justification).")
                else:
                    alertes.append("Intégration globale retenue sur justification écrite du contrôle (IFRS 10.7).")
            elif final == "MEE" and ev["methode"] == "IG":
                if not str(e.get("justification_controle") or "").strip():
                    bloc.append(f"{e['nom']} : mise en équivalence demandée avec {vote:.1f} % des droits de vote : justifiez l'absence de contrôle (IFRS 10.7).")
            elif final == "MEE" and ev["methode"] == "HORS":
                bloc.append(f"{e['nom']} : mise en équivalence avec {vote:.1f} % des droits de vote : justifiez l'influence notable (IAS 28.6).")
            elif final == "HORS" and ev["methode"] in ("IG", "MEE") and choix == "HORS":
                alertes.append("Société volontairement exclue du périmètre : à justifier (IFRS 10.4 : toute entité contrôlée est consolidée).")
            res[e["nom"]] = {"methode": final, "eff": eff, "vote": vote, "motifs": ev["motifs"], "alertes": alertes, "recommandee": ev["methode"]}
            attente.remove(e)
    for e in attente:
        bloc.append(f"{e['nom']} : détenteur introuvable ou chaîne de participations circulaire : impossible de calculer le pourcentage d'intérêt.")
    for nom, p in res.items():
        tot = sum(_num(x.get("pct_direct"), 0.0) for x in _participations(par_nom[nom]))
        if tot > 100 + 1e-9:
            bloc.append(f"{nom} : la somme des pourcentages détenus ({tot:.1f} %) dépasse 100 %.")
    return res, bloc


# ------------------------------------------------------------------------------------------------ 1. validation
def valider(entites: list[dict], date_cloture, date_ouverture=None) -> tuple[list[str], list[str]]:
    bloc, warn = [], []
    cl = _date(date_cloture)
    if cl is None:
        bloc.append("Date de clôture invalide (format AAAA-MM-JJ).")
        return bloc, warn
    ouv = _date(date_ouverture) or dt.date(cl.year, 1, 1)
    noms = [e.get("nom") for e in entites]
    if len(set(noms)) != len(noms) or any(not n for n in noms):
        bloc.append("Chaque société doit avoir un nom unique.")
    if sum(1 for e in entites if e.get("role") == "mere") != 1:
        bloc.append("Il faut désigner exactement une société mère.")
    if len(entites) < 2:
        bloc.append("Au moins deux sociétés sont nécessaires (mère et au moins une filiale / entreprise associée).")
    for e in entites:
        nom = e.get("nom") or "(sans nom)"
        df = e.get("df")
        if df is None or len(df) == 0:
            bloc.append(f"{nom} : aucune balance importée (comptes sociaux CGNC).")
            continue
        d = preparer(df)
        if abs(float(d["debit"].sum() - d["credit"].sum())) > TOL:
            bloc.append(f"{nom} : balance déséquilibrée (écart {_f(d['debit'].sum() - d['credit'].sum())} MAD) : corriger avant de consolider.")
        if not d["compte"].astype(str).str.startswith(("6", "7")).any():
            bloc.append(f"{nom} : aucun compte de classe 6 ou 7 : le résultat ne peut pas être consolidé.")
        if str(e.get("devise") or "MAD").upper() != "MAD":
            bloc.append(f"{nom} : devise fonctionnelle {e.get('devise')} : la conversion de devises (IAS 21) n'est pas traitée ; fournissez la balance convertie en MAD.")
        if e.get("role") == "mere":
            continue
        if not _participations(e):
            bloc.append(f"{nom} : aucune participation renseignée (détenteur, % direct, % droits de vote).")
        for p in _participations(e):
            for k in ("pct_direct", "pct_vote"):
                v = _num(p.get(k, p.get("pct_direct")), None)
                if v is None or not (0 < v <= 100):
                    bloc.append(f"{nom} : pourcentage « {k} » du détenteur {p['detenteur']} à renseigner (entre 0 et 100).")
        da, dc = _date(e.get("date_acquisition")), _date(e.get("date_cession"))
        if da is None:
            bloc.append(f"{nom} : date d'acquisition à renseigner.")
        elif da > cl:
            bloc.append(f"{nom} : date d'acquisition postérieure à la clôture.")
        elif da > ouv:
            warn.append(f"{nom} : acquise en cours d'exercice ({da}) : le résultat d'avant l'acquisition n'est pas exclu du résultat consolidé (non traité).")
        if dc is not None and dc <= cl:
            bloc.append(f"{nom} : cession le {dc} : résultat jusqu'à la date de cession et plus-value de cession (IFRS 10.25) non traités. "
                        "Retirez la société du périmètre ou traitez la cession manuellement.")
        if e.get("methode") != "HORS":
            if _num(e.get("cout_titres")) is None:
                bloc.append(f"{nom} : coût d'acquisition des titres (contrepartie transférée) à renseigner.")
            if _num(e.get("fp_acquisition")) is None:
                bloc.append(f"{nom} : capitaux propres à la date d'acquisition à renseigner (goodwill et élimination des titres).")
            if str(e.get("methode_nci") or "partiel") == "complet" and _num(e.get("jv_nci")) is None and e.get("role") == "filiale":
                bloc.append(f"{nom} : méthode du goodwill complet choisie : la juste valeur des NCI à l'acquisition est à renseigner.")
    return bloc, warn


# ------------------------------------------------------------------------------------------------ 5-6. consolidation
def consolider_groupe(entites: list[dict], intragroupe: pd.DataFrame | None = None, date_cloture="2026-12-31", date_ouverture=None,
                      taux_id: float = 0.20) -> dict:
    """Voir le module pour le format des entités. Lève ValueError (message listant les bloquants) si les données sont insuffisantes."""
    bloc, warn = valider(entites, date_cloture, date_ouverture)
    if bloc:
        raise ValueError("Consolidation impossible : " + " | ".join(bloc))
    peri, bloc2 = resoudre_perimetre(entites)
    if bloc2:
        raise ValueError("Consolidation impossible : " + " | ".join(bloc2))
    cl = _date(date_cloture)
    par_nom = {e["nom"]: e for e in entites}
    manquantes, verif, controles, ecritures = [], [], [], []
    L = lambda etape, ent, lib, deb, cred, mt, norme, just: ecritures.append(
        {"Étape": etape, "Entité": ent, "Libellé": lib, "Compte débité": deb, "Compte crédité": cred, "Montant (MAD)": mt, "Norme": norme, "Justification": just})

    # ---- conversion IFRS et harmonisation de chaque société ----
    ag, trace_h, conv_rows = {}, [], []
    for e in entites:
        a = convertir_ifrs(e["df"], taux_id)
        cgnc = dict(a["cgnc"])
        h = harmoniser(a, e.get("harmonisations"))
        for t in h:
            trace_h.append({"Société": e["nom"], **t})
        a["equilibre"] = total_actif(a) - total_dettes(a) - a["fp"]
        ag[e["nom"]] = a
        conv_rows.append({"Société": e["nom"], "Total actif CGNC": cgnc["actif"], "Retraitements IFRS (actif)": total_actif(a) - cgnc["actif"],
                          "Capitaux propres CGNC": cgnc["fp"], "Retraitements IFRS + harmonisation (CP)": a["fp"] - cgnc["fp"],
                          "Résultat CGNC": cgnc["r_net"], "Résultat IFRS harmonisé": a["r_net"], "CA": a["ca"]})
        controles.append({"Contrôle": f"Équilibre actif = passif IFRS : {e['nom']}", "Résultat": "OK" if abs(a["equilibre"]) <= TOL else "Écart",
                          "Attendu": 0.0, "Obtenu": a["equilibre"], "Détail": "Total actif - dettes - capitaux propres après conversion et harmonisation."})
        for r in a["retraitements"]:
            if abs(r["Base"]) > TOL:
                L("Conversion IFRS", e["nom"], r["Retraitement"], "Capitaux propres / impôt différé", "Actif / passif", r["Base"], r["Norme"], "Retraitement de la société avant consolidation")
        for t in h:
            L("Harmonisation", e["nom"], t["Poste"], "Voir poste", "Capitaux propres", abs(t["Variation (MAD)"]), "Méthodes comptables du groupe (IFRS 10.19)", t["Justification"])
        if abs(a["equilibre"]) > TOL:
            raise ValueError(f"Consolidation impossible : {e['nom']} : l'actif IFRS ne correspond pas aux capitaux propres et aux dettes (écart {_f(a['equilibre'])} MAD). "
                             "Vérifier le plan de comptes de la balance.")

    mere = next(e for e in entites if e["role"] == "mere")
    ig = [e for e in entites if peri[e["nom"]]["methode"] == "IG"]
    mee = [e for e in entites if peri[e["nom"]]["methode"] == "MEE"]
    hors = [e for e in entites if peri[e["nom"]]["methode"] == "HORS"]
    noms_ig = {mere["nom"]} | {e["nom"] for e in ig}

    # ---- cumul IFRS harmonisé (mère + filiales IG à 100 %) ----
    tot = {k: 0.0 for k in CH_ACTIF + CH_PASSIF + CH_CPC}
    cumul = {"actif": 0.0, "dettes": 0.0, "cp": 0.0, "r": 0.0, "ca": 0.0}
    for nom in sorted(noms_ig, key=lambda n: (n != mere["nom"], n)):
        a = ag[nom]
        for k in tot:
            tot[k] += a[k]
        cumul["actif"] += total_actif(a); cumul["dettes"] += total_dettes(a); cumul["cp"] += a["fp"]; cumul["r"] += a["r_net"]; cumul["ca"] += a["ca"]
    suivi = [("Cumul des comptes IFRS harmonisés (mère + filiales IG à 100 %)", cumul["actif"], cumul["dettes"], cumul["r"], cumul["ca"])]
    step = {"dA": 0.0, "dL": 0.0, "dR": 0.0, "dCA": 0.0}

    def clore(libelle):
        suivi.append((libelle, step["dA"], step["dL"], step["dR"], step["dCA"]))
        for k in step:
            step[k] = 0.0

    # ---- IFRS 3 : goodwill, NCI, élimination des titres à la date d'acquisition ----
    gw_rows, nci_rows, perim_rows = [], [], []
    nci_total = nci_resultat = 0.0
    gw_net_total = goodwill_total = 0.0
    r_filiales_ens = 0.0
    nci_par_nom, div_recus, eq_formule_ajout = {}, {}, 0.0
    # dividendes versés à des sociétés du groupe
    div_groupe_ig = div_groupe_mee = 0.0
    for e in entites:
        D = _num(e.get("dividendes_verses"), 0.0)
        if D <= TOL:
            continue
        for p in _participations(e):
            h = p["detenteur"]
            if h in noms_ig:
                d = D * _num(p.get("pct_direct"), 0.0) / 100
                div_recus[h] = div_recus.get(h, 0.0) + d
                if peri[e["nom"]]["methode"] == "MEE":
                    div_groupe_mee += d
                else:
                    div_groupe_ig += d
    cout_ig = gw_ig = 0.0
    fv_net = amort_ex_tot = perte_ex_tot = perte_cum_tot = fv_cum_amort_tot = 0.0
    nci_dividendes = 0.0
    for e in ig:
        nom, pe = e["nom"], peri[e["nom"]]
        eff = pe["eff"]
        a = ag[nom]
        E, r = a["fp"], a["r_net"]
        E0 = _num(e.get("fp_acquisition"), 0.0)
        jv = _num(e.get("ecart_jv"), 0.0)
        am_cum, am_ex = _num(e.get("ecart_jv_amort_cumule"), 0.0), _num(e.get("ecart_jv_amort_exercice"), 0.0)
        cout, vc_ant, jv_ant = _num(e.get("cout_titres"), 0.0), _num(e.get("vc_interet_anterieur"), 0.0), _num(e.get("jv_interet_anterieur"), 0.0)
        methode_nci = str(e.get("methode_nci") or "partiel")
        pert_cum, pert_ex = _num(e.get("perte_valeur_gw_cumul"), 0.0), _num(e.get("perte_valeur_gw_exercice"), 0.0)
        netid = E0 + jv
        nci_acq = (1 - eff) * netid if methode_nci != "complet" else _num(e.get("jv_nci"), 0.0)
        gw = cout + nci_acq + jv_ant - netid
        gain_neg = 0.0
        if gw < 0:
            gain_neg, gw = -gw, 0.0
            warn.append(f"{nom} : écart d'acquisition négatif ({_f(gain_neg)} MAD) : profit d'acquisition à des conditions avantageuses (IFRS 3.34), "
                        "à vérifier après réexamen de l'évaluation des actifs et passifs.")
        gw_net = gw - pert_cum
        d_div = div_recus.get(nom, 0.0)
        amort_nci = (1 - eff) * am_cum
        nci_cl = nci_acq + (1 - eff) * (E - E0 - am_cum) - (((1 - eff) * pert_cum) if methode_nci == "complet" else 0.0)
        res_nci = (1 - eff) * (r - d_div - am_ex - (pert_ex if methode_nci == "complet" else 0.0))
        nci_par_nom[nom] = {"nci": nci_cl, "res": res_nci, "acq": nci_acq, "var": (1 - eff) * (E - E0 - am_cum), "pct": 1 - eff, "marge": 0.0}
        nci_total += nci_cl
        nci_resultat += res_nci
        tot["financ"] -= (cout + vc_ant)
        tot["corp"] += jv - am_cum
        cout_ig += cout + vc_ant
        gw_ig += gw
        goodwill_total += gw_net
        fv_net += jv - am_cum
        amort_ex_tot += am_ex
        perte_ex_tot += pert_ex
        perte_cum_tot += pert_cum
        fv_cum_amort_tot += am_cum
        tot["dot"] -= am_ex
        eq_formule_ajout += (E - E0 - am_cum) + nci_acq - pert_cum + gain_neg + (jv_ant - vc_ant)
        dn = _num(e.get("dividendes_verses"), 0.0)
        nci_dividendes += max(dn - sum(dn * _num(p.get("pct_direct"), 0.0) / 100 for p in _participations(e) if p["detenteur"] in noms_ig), 0.0)
        step["dA"] += -(cout + vc_ant) + gw + (jv - am_cum) - pert_cum
        step["dR"] += -am_ex - pert_ex
        gw_rows.append({"Société": nom, "Date d'acquisition": str(_date(e.get("date_acquisition"))), "% intérêt du groupe": eff * 100, "Contrepartie transférée": cout,
                        "NCI à l'acquisition": nci_acq, "Méthode NCI": "Goodwill complet (juste valeur)" if methode_nci == "complet" else "Goodwill partiel (quote-part d'actif net)",
                        "Juste valeur de l'intérêt antérieur": jv_ant, "Capitaux propres à l'acquisition": E0, "Écart de juste valeur (net d'impôt)": jv,
                        "Actif net identifiable": netid, "Goodwill": gw, "Profit d'acquisition (écart négatif)": gain_neg, "Dépréciation cumulée (IAS 36)": pert_cum,
                        "Goodwill net": gw_net})
        L("IFRS 3", nom, "Élimination des titres contre les capitaux propres à la date d'acquisition", "Capitaux propres de la filiale + écart de juste valeur + goodwill",
          "Titres de participation", cout + vc_ant, "IFRS 10.B86 (a) / IFRS 3.32",
          f"Capitaux propres à l'acquisition {_f(E0)}, écart de juste valeur {_f(jv)}, NCI {_f(nci_acq)}, goodwill {_f(gw)}")
        if gw:
            L("IFRS 3", nom, "Goodwill", "Goodwill", "Titres de participation / NCI", gw, "IFRS 3.32", "Contrepartie + NCI + intérêt antérieur - actif net identifiable")
        if abs(jv) > TOL:
            L("IFRS 3", nom, "Écart de juste valeur des actifs identifiables", "Immobilisations corporelles", "Capitaux propres à l'acquisition", jv, "IFRS 3.18", "Évaluation fournie à la date d'acquisition")
        if abs(am_ex) + abs(pert_ex) > TOL:
            L("IAS 36 / IAS 16", nom, "Amortissement de l'écart de juste valeur et dépréciation du goodwill de l'exercice", "Résultat", "Actifs", am_ex + pert_ex, "IAS 16 / IAS 36", "Montants saisis")
        perim_rows.append(nom)
    tot["goodwill"] = goodwill_total
    clore("Élimination des titres, goodwill et écarts de juste valeur (IFRS 3)")

    # ---- dividendes intragroupe (sociétés IG qui les versent) ----
    if div_groupe_ig > TOL:
        tot["fin"] -= div_groupe_ig
        step["dR"] -= div_groupe_ig
        L("Dividendes", "Groupe", "Dividendes intragroupe éliminés du résultat", "Produits de participation", "Réserves consolidées", div_groupe_ig, "IFRS 10.B86 (c)",
          "Les dividendes reçus d'une filiale consolidée ne sont pas un produit du groupe")
    clore("Dividendes intragroupe éliminés")

    # ---- éliminations intragroupe ----
    elim_rows, marge_net_tot, marge_dta_tot, marge_nci = [], 0.0, 0.0, 0.0
    sA = {"clients": 0.0, "creances": 0.0}
    if intragroupe is not None and len(intragroupe) > 0:
        for i, l in intragroupe.iterrows():
            typ = str(l.get("Type", "")).strip()
            A, B = l.get("Entité A"), l.get("Entité B")
            mt = _num(l.get("Montant"), 0.0)
            if abs(mt) < TOL:
                continue
            if A not in par_nom or B not in par_nom:
                raise ValueError(f"Élimination intragroupe ligne {i + 1} : société inconnue ({A} / {B}).")
            if A == B:
                raise ValueError(f"Élimination intragroupe ligne {i + 1} : les deux sociétés doivent être différentes.")
            if typ not in TYPES_INTRAGROUPE:
                raise ValueError(f"Élimination intragroupe ligne {i + 1} : type inconnu « {typ} ».")
            if A not in noms_ig or B not in noms_ig:
                manquantes.append(f"Opération « {typ} » {A} / {B} ({_f(mt)} MAD) non éliminée : une des sociétés n'est pas intégrée globalement "
                                  "(élimination partielle IAS 28.28 non traitée).")
                continue
            ref = f"{typ} {A}→{B}"
            if typ == "Créance / dette":
                tot["clients"] -= mt; tot["fourn"] -= mt; step["dA"] -= mt; step["dL"] -= mt
                L("Éliminations", f"{A} / {B}", ref, "Fournisseurs (B)", "Clients (A)", mt, "IFRS 10.B86 (c)", l.get("Libellé", "Créance commerciale intragroupe"))
            elif typ == "Compte courant":
                tot["autres_creances"] -= mt; tot["autres_dettes"] -= mt; step["dA"] -= mt; step["dL"] -= mt
                L("Éliminations", f"{A} / {B}", ref, "Autres dettes (B)", "Autres créances (A)", mt, "IFRS 10.B86 (c)", l.get("Libellé", "Compte courant intragroupe"))
            elif typ == "Prêt / emprunt":
                tot["financ"] -= mt; tot["emprunts"] -= mt; step["dA"] -= mt; step["dL"] -= mt
                L("Éliminations", f"{A} / {B}", ref, "Emprunts (B)", "Prêts (A)", mt, "IFRS 10.B86 (c)", l.get("Libellé", "Prêt intragroupe"))
            elif typ == "Intérêts":
                L("Éliminations", f"{A} / {B}", ref, "Produits financiers (A)", "Charges financières (B)", mt, "IFRS 10.B86 (c)",
                  l.get("Libellé", "Intérêts intragroupe : produit et charge de même montant, sans effet sur le résultat net"))
            elif typ == "Vente / achat":
                tot["ca"] -= mt; tot["achats"] += mt; step["dCA"] -= mt
                L("Éliminations", f"{A} / {B}", ref, "Chiffre d'affaires (A)", "Achats (B)", mt, "IFRS 10.B86 (c)", l.get("Libellé", "Ventes intragroupe"))
            elif typ in ("Marge en stock", "Marge en immobilisation"):
                net = mt * (1 - taux_id)
                dta = mt * taux_id
                marge_net_tot += net; marge_dta_tot += dta
                tot["dta"] += dta
                step["dA"] += -mt + dta; step["dR"] -= net
                if typ == "Marge en stock":
                    tot["stocks"] -= mt; tot["achats"] -= mt
                else:
                    tot["corp"] -= mt; tot["non_cour"] -= mt
                tot["impots"] += dta
                if A in nci_par_nom:
                    part = nci_par_nom[A]["pct"] * net
                    nci_total -= part; nci_resultat -= part; nci_par_nom[A]["marge"] -= part; nci_par_nom[A]["nci"] -= part; nci_par_nom[A]["res"] -= part
                L("Marges internes", f"{A} / {B}", ref, "Résultat (net d'impôt) + impôt différé actif", "Stocks" if typ == "Marge en stock" else "Immobilisations",
                  mt, "IFRS 10.B86 (c) / IAS 12.15", f"Marge non réalisée {_f(mt)} MAD, impôt différé {_f(dta)} MAD au taux de {taux_id:.0%}")
            else:  # Autre
                pa, pb = l.get("Poste A"), l.get("Poste B")
                if pa not in CH_ACTIF or pb not in CH_PASSIF:
                    raise ValueError(f"Élimination « Autre » ligne {i + 1} : « Poste A » doit être un poste d'actif et « Poste B » un poste de dettes "
                                     f"({', '.join(CH_ACTIF)} / {', '.join(CH_PASSIF)}).")
                tot[pa] -= mt; tot[pb] -= mt; step["dA"] -= mt; step["dL"] -= mt
                L("Éliminations", f"{A} / {B}", ref, LIB_POSTE[pb], LIB_POSTE[pa], mt, "IFRS 10.B86 (c)", l.get("Libellé", "Autre opération intragroupe"))
            elim_rows.append({"Type": typ, "Entité A": A, "Entité B": B, "Montant (MAD)": mt, "Libellé": l.get("Libellé", "")})
            # contrôle de réciprocité avec les soldes des sociétés
            a_, b_ = ag[A], ag[B]
            cible = {"Créance / dette": (a_["clients"], "clients de A", b_["fourn"], "fournisseurs de B"),
                     "Compte courant": (a_["autres_creances"], "autres créances de A", b_["autres_dettes"], "autres dettes de B"),
                     "Prêt / emprunt": (a_["financ"], "immobilisations financières de A", b_["emprunts"], "emprunts de B"),
                     "Vente / achat": (a_["ca"], "chiffre d'affaires de A", -b_["achats"], "achats de B"),
                     "Marge en stock": (b_["stocks"], "stocks de B", None, ""),
                     "Marge en immobilisation": (b_["corp"], "immobilisations corporelles de B", None, "")}.get(typ)
            if cible:
                for val, lib in ((cible[0], cible[1]), (cible[2], cible[3])):
                    if lib and mt > val + TOL:
                        verif.append(f"Élimination « {typ} » ({A} / {B}) de {_f(mt)} MAD supérieure au poste correspondant ({lib} : {_f(val)} MAD).")
    clore("Éliminations intragroupe et marges internes (nettes d'impôt différé)")
    # ---- mise en équivalence (IAS 28 / IFRS 11) ----
    mee_rows, mee_total, mee_res, mee_cout, nci_aucun = [], 0.0, 0.0, 0.0, 0.0
    mee_eq_ajout = 0.0
    for e in mee:
        nom, pe = e["nom"], peri[e["nom"]]
        eff, a = pe["eff"], ag[nom]
        E, r = a["fp"], a["r_net"]
        E0 = _num(e.get("fp_acquisition"), 0.0)
        jv = _num(e.get("ecart_jv"), 0.0)
        am_cum, am_ex = _num(e.get("ecart_jv_amort_cumule"), 0.0), _num(e.get("ecart_jv_amort_exercice"), 0.0)
        cout = _num(e.get("cout_titres"), 0.0)
        pert_cum, pert_ex = _num(e.get("perte_valeur_gw_cumul"), 0.0), _num(e.get("perte_valeur_gw_exercice"), 0.0)
        valeur = cout + eff * (E - E0 - am_cum) - pert_cum
        part_res = eff * (r - am_ex) - pert_ex
        d_recu = sum(_num(e.get("dividendes_verses"), 0.0) * _num(p.get("pct_direct"), 0.0) / 100 for p in _participations(e) if p["detenteur"] in noms_ig)
        gw_impl = cout - eff * (E0 + jv)
        tot["financ"] -= cout
        mee_total += valeur
        mee_res += part_res
        mee_cout += cout
        mee_eq_ajout += eff * (E - E0 - am_cum) - pert_cum
        tot["fin"] -= d_recu
        step["dA"] += -cout + valeur
        step["dR"] += part_res - d_recu
        mee_rows.append({"Société": nom, "Nature": "Co-entreprise" if e.get("co_controle") else "Entreprise associée", "% intérêt": eff * 100, "Coût des titres": cout,
                         "Capitaux propres à l'acquisition": E0, "Capitaux propres de clôture": E, "Goodwill implicite": gw_impl,
                         "Quote-part du résultat": part_res, "Dividendes reçus (éliminés)": d_recu, "Valeur de mise en équivalence": valeur})
        L("IAS 28", nom, "Titres mis en équivalence : remplacement du coût par la quote-part de capitaux propres", "Titres mis en équivalence", "Titres de participation",
          cout, "IAS 28.10", f"Valeur = coût {_f(cout)} + {eff:.1%} x variation des capitaux propres depuis l'acquisition ; goodwill implicite {_f(gw_impl)}")
        if d_recu > TOL:
            L("IAS 28", nom, "Dividendes reçus de l'entreprise associée : imputés sur la valeur des titres", "Réserves", "Produits de participation", d_recu, "IAS 28.10", "Ils ne sont pas un produit")
    tot["mee"] = mee_total
    clore("Mise en équivalence des entreprises associées et co-entreprises (IAS 28)")

    # ---- états ----
    actif_total = sum(tot[c] for c in CH_ACTIF) + tot["goodwill"] + tot["mee"]
    dettes = sum(tot[c] for c in CH_PASSIF)
    cp_total_bilan = actif_total - dettes                                    # capitaux propres déduits du bilan (contrôle indépendant)
    cp_total_formule = ag[mere["nom"]]["fp"] + eq_formule_ajout + mee_eq_ajout - marge_net_tot
    # résultat consolidé, par ligne
    r_expl = sum(tot[c] for c in ("ca", "autres_prod", "achats", "perso", "autres_ch", "impt_tx", "dot"))
    r_fin = tot["fin"]
    r_avant_impot = r_expl + r_fin + tot["non_cour"] - perte_ex_tot
    r_ens = r_avant_impot + tot["impots"] + mee_res
    gain_neg_ex = 0.0
    r_groupe = r_ens - nci_resultat
    nci_cp = nci_total
    cp_groupe = cp_total_bilan - nci_cp
    capital, primes = ag[mere["nom"]]["capital"], ag[mere["nom"]]["primes"]
    reserves = cp_groupe - capital - primes - r_groupe
    # OCI
    oci_lignes, oci_g, oci_n = {}, 0.0, 0.0
    for e in entites:
        for lib, v in (e.get("oci") or {}).items():
            v = _num(v, 0.0)
            if abs(v) < TOL or e["nom"] not in noms_ig and e["nom"] not in {x["nom"] for x in mee}:
                continue
            pe = peri[e["nom"]]
            if pe["methode"] == "IG":
                g, n = pe["eff"] * v, (1 - pe["eff"]) * v
                oci_lignes[lib] = oci_lignes.get(lib, 0.0) + v
            elif pe["methode"] == "MEE":
                g, n = pe["eff"] * v, 0.0
                oci_lignes[f"{lib} (quote-part des entreprises mises en équivalence)"] = oci_lignes.get(f"{lib} (quote-part des entreprises mises en équivalence)", 0.0) + g
            else:
                g, n = v, 0.0
                oci_lignes[lib] = oci_lignes.get(lib, 0.0) + v
            oci_g += g; oci_n += n
    if not oci_lignes:
        manquantes.append("Autres éléments du résultat global non renseignés (écarts actuariels IAS 19, couvertures, écarts de conversion, réévaluations) : état du résultat global limité au résultat net.")

    # ---- tableaux ----
    k = lambda x: x
    nci_lignes = []
    for nom, v in nci_par_nom.items():
        nci_lignes.append({"Société": nom, "% NCI": v["pct"] * 100, "NCI à l'acquisition": v["acq"], "Quote-part des variations des capitaux propres": v["var"],
                           "Marge interne imputée": v["marge"], "NCI à la clôture": v["nci"], "Résultat attribuable aux NCI": v["res"]})
    L_, T_, G_ = "ligne", "sous-total", "total"
    situation = pd.DataFrame([
        ("ACTIFS NON COURANTS", tot["incorp"] + tot["corp"] + tot["financ"] + tot["goodwill"] + tot["mee"] + tot["dta"], T_),
        ("Goodwill", tot["goodwill"], L_), ("Immobilisations incorporelles", tot["incorp"], L_), ("Immobilisations corporelles (y c. écarts de juste valeur)", tot["corp"], L_),
        ("Participations dans les entreprises mises en équivalence", tot["mee"], L_), ("Autres actifs financiers non courants", tot["financ"], L_),
        ("Impôts différés actifs", tot["dta"], L_),
        ("ACTIFS COURANTS", tot["stocks"] + tot["clients"] + tot["autres_creances"] + tot["vmp"] + tot["dispo"], T_),
        ("Stocks", tot["stocks"], L_), ("Clients et autres débiteurs", tot["clients"] + tot["autres_creances"], L_), ("Actifs financiers courants", tot["vmp"], L_),
        ("Trésorerie et équivalents de trésorerie", tot["dispo"], L_), ("TOTAL DES ACTIFS", actif_total, G_),
        ("CAPITAUX PROPRES ATTRIBUABLES AUX PROPRIÉTAIRES DE LA SOCIÉTÉ MÈRE", cp_groupe, T_), ("Capital", capital, L_), ("Primes d'émission", primes, L_),
        ("Réserves consolidées", reserves, L_), ("Résultat net de l'exercice (part du groupe)", r_groupe, L_),
        ("Participations ne donnant pas le contrôle", nci_cp, T_), ("TOTAL DES CAPITAUX PROPRES", cp_total_bilan, T_),
        ("PASSIFS NON COURANTS", tot["emprunts"] + tot["prov"] + tot["dtl"], T_), ("Emprunts et dettes financières", tot["emprunts"], L_),
        ("Provisions", tot["prov"], L_), ("Impôts différés passifs", tot["dtl"], L_),
        ("PASSIFS COURANTS", tot["fourn"] + tot["autres_dettes"] + tot["tres_passif"], T_), ("Fournisseurs", tot["fourn"], L_), ("Autres passifs courants", tot["autres_dettes"], L_),
        ("Concours bancaires courants", tot["tres_passif"], L_),
        ("TOTAL DES CAPITAUX PROPRES ET PASSIFS", cp_total_bilan + dettes, G_)], columns=["Poste", "Montant (MAD)", "Type"])
    resultat = pd.DataFrame([
        ("Chiffre d'affaires", tot["ca"], L_), ("Autres produits d'exploitation", tot["autres_prod"], L_), ("Achats consommés", tot["achats"], L_),
        ("Charges de personnel", tot["perso"], L_), ("Autres charges d'exploitation", tot["autres_ch"], L_), ("Impôts et taxes", tot["impt_tx"], L_),
        ("Dotations (y c. amortissement des écarts de juste valeur)", tot["dot"], L_), ("Résultat opérationnel courant", r_expl, T_),
        ("Résultat financier", r_fin, L_), ("Éléments non courants", tot["non_cour"], L_), ("Dépréciation du goodwill", -perte_ex_tot, L_),
        ("Résultat avant impôt", r_avant_impot, T_), ("Impôt sur le résultat (y c. impôts différés)", tot["impots"], L_),
        ("Quote-part du résultat des entreprises mises en équivalence", mee_res, L_), ("RÉSULTAT NET DE L'ENSEMBLE CONSOLIDÉ", r_ens, T_),
        ("Attribuable aux propriétaires de la société mère", r_groupe, L_), ("Attribuable aux participations ne donnant pas le contrôle", nci_resultat, L_)],
        columns=["Poste", "Montant (MAD)", "Type"])
    glob = [("Résultat net de l'ensemble consolidé", r_ens, T_)]
    for lib, v in oci_lignes.items():
        glob.append((lib, v, L_))
    glob += [("Autres éléments du résultat global", oci_g + oci_n, T_), ("RÉSULTAT GLOBAL TOTAL", r_ens + oci_g + oci_n, G_),
             ("Attribuable aux propriétaires de la société mère", r_groupe + oci_g, L_), ("Attribuable aux participations ne donnant pas le contrôle", nci_resultat + oci_n, L_)]
    resultat_global = pd.DataFrame(glob, columns=["Poste", "Montant (MAD)", "Type"])
    div_mere = _num(mere.get("dividendes_verses"), 0.0)
    ouverture_g = cp_groupe - r_groupe - oci_g + div_mere
    ouverture_n = nci_cp - nci_resultat - oci_n + nci_dividendes
    variations = pd.DataFrame([
        ("Solde de clôture", capital, primes, reserves, r_groupe, cp_groupe, nci_cp, cp_groupe + nci_cp),
        ("Dont résultat net de l'exercice", None, None, None, None, r_groupe, nci_resultat, r_groupe + nci_resultat),
        ("Dont autres éléments du résultat global", None, None, None, None, oci_g, oci_n, oci_g + oci_n),
        ("Dont dividendes versés (hors groupe)", None, None, None, None, -div_mere, -nci_dividendes, -div_mere - nci_dividendes),
        ("Solde d'ouverture DÉDUIT (clôture - mouvements identifiés)", None, None, None, None, ouverture_g, ouverture_n, ouverture_g + ouverture_n)],
        columns=["Élément", "Capital", "Primes", "Réserves consolidées", "Résultat de l'exercice", "Total part du groupe", "NCI", "Total capitaux propres"])
    manquantes.append("Tableau des flux de trésorerie non établi : il exige le bilan consolidé d'ouverture (exercice précédent) ou les flux de chaque société ; "
                      "aucun montant n'est inventé. Données disponibles : résultat net, dotations, variation de trésorerie à partir de deux bilans.")
    manquantes.append("Capitaux propres d'ouverture, augmentations de capital et variations de pourcentage d'intérêt : non fournis ; le solde d'ouverture affiché est déduit, "
                      "sous réserve de ces mouvements.")
    manquantes.append("Exercice précédent (comparatif) absent : les états ne présentent que l'exercice de clôture.")
    if all(abs(_num(e.get("ecart_jv"), 0.0)) < TOL for e in ig + mee):
        manquantes.append("Aucun écart de juste valeur saisi pour les filiales : les actifs et passifs identifiables sont repris à leur valeur comptable à l'acquisition (IFRS 3.18).")
    if not elim_rows:
        manquantes.append("Aucune opération intragroupe déclarée : les créances, dettes, ventes, achats, prêts et marges internes restent dans les comptes consolidés.")
    elif not any(r["Type"].startswith("Marge") for r in elim_rows):
        manquantes.append("Aucune marge interne en stock ou en immobilisation déclarée : les profits non réalisés ne sont pas éliminés.")
    # dividendes vs compte 732
    prod732 = sum(-_solde(preparer(par_nom[n]["df"]), "732") for n in noms_ig)
    recu_total = div_groupe_ig + div_groupe_mee
    if recu_total > prod732 + TOL:
        verif.append(f"Dividendes intragroupe déclarés ({_f(recu_total)} MAD) supérieurs aux produits de participation du groupe (compte 732 : {_f(prod732)} MAD).")
    if recu_total <= TOL and prod732 > TOL:
        manquantes.append(f"Le groupe comptabilise {_f(prod732)} MAD de produits de participation (compte 732) sans dividende intragroupe déclaré : "
                          "le résultat consolidé peut contenir des dividendes internes non éliminés.")
    # titres 251 vs coûts déclarés
    declare = sum(_num(e.get("cout_titres"), 0.0) + _num(e.get("vc_interet_anterieur"), 0.0) for e in ig + mee)
    t251 = sum(ag[n]["titres_participation"] for n in noms_ig)
    if abs(declare - t251) > max(TOL, 0.01 * abs(t251)):
        verif.append(f"Coût des titres déclaré ({_f(declare)} MAD) différent du compte 251 des sociétés intégrées ({_f(t251)} MAD) : "
                     "titres non consolidés, participations dans des sociétés hors périmètre ou erreur de saisie.")
    for e in hors:
        manquantes.append(f"{e['nom']} : hors périmètre ; titres conservés en actifs financiers (IFRS 9) sans évaluation à la juste valeur dans cet outil.")

    # ---- contrôles ----
    rr = lambda nom_, att, obt, det: controles.append({"Contrôle": nom_, "Résultat": "OK" if abs(att - obt) <= max(TOL, 1.0) else "Écart", "Attendu": att, "Obtenu": obt, "Détail": det})
    rr("Bilan consolidé : total actifs = capitaux propres + passifs", actif_total, cp_total_bilan + dettes, "Contrôle indépendant : les capitaux propres sont déduits du bilan.")
    rr("Capitaux propres consolidés : bilan = formule IFRS 10 / IFRS 3", cp_total_formule, cp_total_bilan,
       "Capitaux propres de la mère + variations des filiales depuis l'acquisition + NCI à l'acquisition - marges internes.")
    r_attendu = sum(ag[n]["r_net"] for n in noms_ig) - div_groupe_ig - div_groupe_mee - amort_ex_tot - perte_ex_tot - marge_net_tot + mee_res
    rr("Résultat consolidé = cumul des résultats - éliminations", r_attendu, r_ens, "Résultats IFRS harmonisés - dividendes internes - amortissement des écarts - marges + quote-part MEE.")
    rr("Résultat attribuable : propriétaires + NCI = ensemble", r_ens, r_groupe + nci_resultat, "")
    rr("Capitaux propres : propriétaires + NCI = total", cp_total_bilan, cp_groupe + nci_cp, "")
    rr("Réserves + capital + primes + résultat = capitaux propres part du groupe", cp_groupe, capital + primes + reserves + r_groupe, "")
    total_suivi = [sum(x[i] for x in suivi) for i in (1, 2, 3, 4)]
    rr("Rapprochement : total actifs", actif_total, total_suivi[0], "Cumul IFRS + ajustements de consolidation.")
    rr("Rapprochement : résultat net", r_ens, total_suivi[2], "")
    rr("Rapprochement : chiffre d'affaires", tot["ca"], total_suivi[3], "")
    for e in ig:
        n = e["nom"]
        rr(f"NCI de {n} = (1 - intérêt) x capitaux propres identifiables (hors goodwill)", nci_par_nom[n]["nci"],
           nci_par_nom[n]["acq"] + nci_par_nom[n]["var"] + nci_par_nom[n]["marge"] - (((1 - peri[n]["eff"]) * _num(par_nom[n].get("perte_valeur_gw_cumul"), 0.0))
                                                                                   if str(par_nom[n].get("methode_nci") or "partiel") == "complet" else 0.0), "Recalcul indépendant.")
    for t in verif:
        controles.append({"Contrôle": "Vérification de cohérence", "Résultat": "À vérifier", "Attendu": None, "Obtenu": None, "Détail": t})

    # ---- rapprochements ----
    libelles_etapes = [s[0] for s in suivi]
    cum = [0.0, 0.0, 0.0, 0.0]
    rap = []
    for lib, dA, dL, dR, dCA in suivi:
        cum[0] += dA; cum[1] += dA - dL; cum[2] += dR; cum[3] += dCA
        rap.append({"Étape": lib, "Total actifs": dA, "Capitaux propres (total)": dA - dL, "Résultat net": dR, "Chiffre d'affaires": dCA,
                    "Cumul actifs": cum[0], "Cumul capitaux propres": cum[1], "Cumul résultat": cum[2], "Cumul CA": cum[3]})
    rap.append({"Étape": "= ÉTATS CONSOLIDÉS", "Total actifs": cum[0], "Capitaux propres (total)": cum[1], "Résultat net": cum[2], "Chiffre d'affaires": cum[3],
                "Cumul actifs": cum[0], "Cumul capitaux propres": cum[1], "Cumul résultat": cum[2], "Cumul CA": cum[3]})
    perimetre = pd.DataFrame([{
        "Société": e["nom"], "Pays": e.get("pays", ""), "Devise": e.get("devise", "MAD"), "Méthode": METHODES[peri[e["nom"]]["methode"]],
        "% droits de vote contrôlés": peri[e["nom"]]["vote"], "% intérêt du groupe": peri[e["nom"]]["eff"] * 100,
        "% NCI": (1 - peri[e["nom"]]["eff"]) * 100 if peri[e["nom"]]["methode"] == "IG" else 0.0,
        "Date d'acquisition": str(_date(e.get("date_acquisition")) or ""), "Coût des titres": _num(e.get("cout_titres"), 0.0) if e is not mere else 0.0,
        "Évaluation du contrôle": " ".join(peri[e["nom"]]["motifs"] + peri[e["nom"]]["alertes"])} for e in entites])
    conformite = [
        ("IFRS 10 : contrôle apprécié société par société", "Traité", "Droits de vote contrôlés (indirects compris), pouvoir, rendements, droits substantifs : voir tableau du périmètre."),
        ("IFRS 3 : goodwill, NCI à l'acquisition", "Traité" if ig else "Sans objet", "Goodwill partiel ou complet, par acquisition."),
        ("IFRS 10 : titres éliminés à la date d'acquisition", "Traité", "Capitaux propres à l'acquisition saisis, jamais ceux de clôture."),
        ("IFRS 10 : éliminations intragroupe", "Traité selon déclaration" if elim_rows else "Données manquantes", "Seules les opérations saisies sont éliminées ; réciprocité contrôlée."),
        ("IAS 12 : impôts différés sur marges internes et retraitements", "Partiel", "Marges internes, non-valeurs, provisions réglementées ; pas de différences temporaires d'évaluation."),
        ("IAS 28 / IFRS 11 : mise en équivalence", "Traité" if mee else "Sans objet", "Quote-part du résultat, des dividendes et des variations de capitaux propres."),
        ("IAS 36 : test de dépréciation du goodwill", "Montants saisis", "Aucun test de valeur recouvrable n'est réalisé par l'outil."),
        ("IFRS 16, IFRS 9, IAS 37, IAS 19 : retraitements propres aux sociétés", "Non chiffré", "Signalés société par société ; à saisir en harmonisation si les données existent."),
        ("IAS 21 : conversion des devises", "Non traité", "Balances attendues en MAD."),
        ("IAS 7 : tableau des flux de trésorerie", "Non établi", "Bilan d'ouverture requis."),
        ("IAS 1 : présentation des états", "Traité avec limites", "Classement courant / non courant simplifié par numéro de compte ; pas de comparatif.")]
    return {
        "situation": situation, "resultat": resultat, "resultat_global": resultat_global, "variations_cp": variations,
        "flux": {"etabli": False, "raison": "Bilan consolidé d'ouverture requis ; aucun montant n'est inventé.",
                 "disponible": {"Résultat net de l'ensemble consolidé": r_ens, "Dotations aux amortissements et à l'écart de juste valeur": -(tot["dot"])}},
        "perimetre": perimetre, "goodwill": pd.DataFrame(gw_rows), "nci": pd.DataFrame(nci_lignes), "mee": pd.DataFrame(mee_rows),
        "eliminations": pd.DataFrame(elim_rows), "ecritures": pd.DataFrame(ecritures), "harmonisation": pd.DataFrame(trace_h),
        "conversion": pd.DataFrame(conv_rows), "rapprochement": pd.DataFrame(rap), "controles": pd.DataFrame(controles), "conformite": pd.DataFrame(conformite, columns=["Point de contrôle", "Statut", "Précision"]),
        "retraitements": {n: ag[n]["retraitements"] for n in ag}, "non_chiffre": ag[mere["nom"]]["non_chiffre"],
        "donnees_manquantes": manquantes, "avertissements": warn, "verifications": verif,
        "synthese": {"total_actifs": actif_total, "capitaux_propres": cp_total_bilan, "cp_groupe": cp_groupe, "nci": nci_cp, "goodwill": tot["goodwill"],
                     "resultat_ensemble": r_ens, "resultat_groupe": r_groupe, "resultat_nci": nci_resultat, "ca": tot["ca"], "mee": tot["mee"],
                     "reserves": reserves, "dettes": dettes, "capital": capital, "primes": primes},
        "postes": {**{k_: tot[k_] for k_ in CH_ACTIF + CH_PASSIF + CH_CPC}, "goodwill": tot["goodwill"], "mee": tot["mee"], "cp_total": cp_total_bilan,
                   "capital": capital, "primes": primes, "r_ens": r_ens, "oci": oci_g + oci_n},
        "taux_id": taux_id, "date_cloture": str(cl)}


def flux_tresorerie(res_n: dict, res_n1: dict) -> dict:
    """Tableau consolidé des flux de trésorerie (IAS 7, méthode indirecte) déduit de DEUX bilans consolidés : exercice N et exercice N-1.
    Chaque ligne est une variation de poste du bilan consolidé (aucun montant n'est saisi ni inventé) ; la trésorerie nette est
    disponibilités - concours bancaires courants. Les flux d'investissement sont des flux NETS (acquisitions - cessions), déduits : les cessions
    ne sont pas isolables. Les acquisitions de filiales en cours d'exercice ne sont pas isolées (variations de périmètre incluses dans les postes)."""
    a, b = res_n["postes"], res_n1["postes"]
    d = lambda k: a[k] - b[k]
    dot = -a["dot"]
    resultat = a["r_ens"]
    autres = d("cp_total") - resultat - a["oci"]
    lignes = [
        ("FLUX DE TRÉSORERIE LIÉS AUX ACTIVITÉS OPÉRATIONNELLES", None, "sous-total"),
        ("Résultat net de l'ensemble consolidé", resultat, "ligne"),
        ("Dotations d'exploitation (charges sans décaissement)", dot, "ligne"),
        ("Quote-part des entreprises mises en équivalence, nette des dividendes reçus", -d("mee"), "ligne"),
        ("Variation des impôts différés (actifs - passifs)", -d("dta") + d("dtl"), "ligne"),
        ("Variation des provisions", d("prov"), "ligne"),
        ("Variation des stocks", -d("stocks"), "ligne"),
        ("Variation des clients et autres créances", -(d("clients") + d("autres_creances")), "ligne"),
        ("Variation des fournisseurs et autres dettes", d("fourn") + d("autres_dettes"), "ligne"),
        ("Flux nets liés aux activités opérationnelles", None, "total"),
        ("FLUX DE TRÉSORERIE LIÉS AUX ACTIVITÉS D'INVESTISSEMENT", None, "sous-total"),
        ("Acquisitions nettes d'immobilisations corporelles et incorporelles (déduites)", -(d("incorp") + d("corp") + dot), "ligne"),
        ("Variation des actifs financiers non courants", -d("financ"), "ligne"),
        ("Variation du goodwill (acquisitions de filiales)", -d("goodwill"), "ligne"),
        ("Variation des actifs financiers courants", -d("vmp"), "ligne"),
        ("Flux nets liés aux activités d'investissement", None, "total"),
        ("FLUX DE TRÉSORERIE LIÉS AUX ACTIVITÉS DE FINANCEMENT", None, "sous-total"),
        ("Variation des emprunts et dettes financières", d("emprunts"), "ligne"),
        ("Variation du capital et des primes", d("capital") + d("primes"), "ligne"),
        ("Dividendes versés et autres variations des capitaux propres (déduits)", autres, "ligne"),
        ("Flux nets liés aux activités de financement", None, "total"),
    ]
    out, blocs, courant = [], {}, None
    for lib, v, t in lignes:
        if t == "sous-total":
            courant = lib
            blocs[courant] = 0.0
            out.append([lib, None, t])
        elif t == "ligne":
            blocs[courant] += v
            out.append([lib, v, t])
        else:
            out.append([lib, blocs[courant], t])
    f_op, f_inv, f_fin = (blocs[k] for k in blocs)
    var = f_op + f_inv + f_fin
    t_n, t_n1 = a["dispo"] - a["tres_passif"], b["dispo"] - b["tres_passif"]
    out += [["VARIATION DE TRÉSORERIE", var, "total"], ["Trésorerie nette à l'ouverture (exercice précédent)", t_n1, "ligne"],
            ["Trésorerie nette à la clôture", t_n, "ligne"]]
    tab = pd.DataFrame(out, columns=["Poste", "Montant (MAD)", "Type"])
    ecart = var - (t_n - t_n1)
    return {"tableau": tab, "ecart": ecart, "coherent": abs(ecart) <= max(TOL, 1.0), "tresorerie_ouverture": t_n1, "tresorerie_cloture": t_n,
            "notes": ["Méthode indirecte déduite de deux bilans consolidés ; la trésorerie de clôture est contrôlée par la variation des bilans.",
                      "Investissements, dividendes et cessions sont des flux nets déduits (non isolés) ; intérêts et impôts payés non séparés (IAS 7.31-35).",
                      "Les variations de périmètre (acquisitions et cessions de filiales) sont incluses dans les variations de postes, non isolées (IAS 7.39)."]}


def controles_ok(res: dict) -> bool:
    c = res["controles"]
    return bool((c["Résultat"] != "Écart").all())


# ================================================================================================ couche « interface » (testable sans Streamlit)
ROLES_UI = {"Mère": "mere", "Filiale": "filiale", "Entreprise associée": "associee", "Co-entreprise": "coentreprise"}
METHODES_UI = {"Automatique (selon l'analyse du contrôle)": None, "Intégration globale": "IG", "Mise en équivalence": "MEE", "Hors périmètre (IFRS 9)": "HORS"}
OUINON = {"Oui": True, "Non": False, "Non renseigné": None}
COL_ENTITES = ["Société", "Rôle", "Pays", "Devise", "Date d'acquisition", "Date de cession", "Coût des titres (MAD)", "Capitaux propres à l'acquisition (MAD)",
               "Écart de juste valeur net (MAD)", "Méthode retenue", "Méthode NCI", "Juste valeur des NCI (MAD)", "Dividendes versés (MAD)", "Pouvoir", "Rendements variables",
               "Droits substantifs de tiers", "Contrôle de fait", "Justification du contrôle", "Amort. cumulé écart JV (MAD)", "Amort. exercice écart JV (MAD)",
               "Dépréciation goodwill cumulée (MAD)", "Dépréciation goodwill exercice (MAD)"]
COL_PARTS = ["Société détenue", "Détenteur", "% direct", "% droits de vote"]
COL_HARM = ["Société", "Poste", "Variation (MAD)", "Contrepartie", "Justification"]
COL_OCI = ["Société", "Élément", "Montant (MAD)"]
POSTES_HARM = {LIB_POSTE[k]: k for k in CH_ACTIF + CH_PASSIF}


def _txt(v):
    return "" if v is None or (isinstance(v, float) and pd.isna(v)) else str(v).strip()


def entites_depuis_tableaux(balances: dict, ent: pd.DataFrame, parts: pd.DataFrame, harm: pd.DataFrame | None = None,
                            oci: pd.DataFrame | None = None) -> list[dict]:
    """Construit la liste d'entités du moteur à partir des tableaux saisis à l'écran. Les cellules vides restent vides (None) : rien n'est supposé."""
    res = []
    for _, r in ent.iterrows():
        nom = _txt(r.get("Société"))
        role = ROLES_UI.get(_txt(r.get("Rôle")))
        if not nom or role is None or nom not in balances:
            continue
        pcs = [{"detenteur": _txt(p["Détenteur"]), "pct_direct": _num(p["% direct"]),
                "pct_vote": _num(p["% droits de vote"], _num(p["% direct"]))}
               for _, p in (parts if parts is not None else pd.DataFrame(columns=COL_PARTS)).iterrows()
               if _txt(p.get("Société détenue")) == nom and _txt(p.get("Détenteur")) and _num(p.get("% direct")) is not None]
        h = [{"poste": POSTES_HARM.get(_txt(x.get("Poste"))), "variation": _num(x.get("Variation (MAD)"), 0.0),
              "contrepartie": "resultat" if _txt(x.get("Contrepartie")).lower().startswith("r") and "serve" not in _txt(x.get("Contrepartie")).lower() else "reserves",
              "justification": _txt(x.get("Justification"))}
             for _, x in (harm if harm is not None else pd.DataFrame(columns=COL_HARM)).iterrows() if _txt(x.get("Société")) == nom and POSTES_HARM.get(_txt(x.get("Poste")))]
        o = {_txt(x.get("Élément")): _num(x.get("Montant (MAD)"), 0.0) for _, x in (oci if oci is not None else pd.DataFrame(columns=COL_OCI)).iterrows()
             if _txt(x.get("Société")) == nom and _txt(x.get("Élément"))}
        res.append({
            "nom": nom, "role": role, "pays": _txt(r.get("Pays")), "devise": _txt(r.get("Devise")) or "MAD", "df": balances[nom], "participations": pcs,
            "date_acquisition": _txt(r.get("Date d'acquisition")) or None, "date_cession": _txt(r.get("Date de cession")) or None,
            "cout_titres": _num(r.get("Coût des titres (MAD)")), "fp_acquisition": _num(r.get("Capitaux propres à l'acquisition (MAD)")),
            "ecart_jv": _num(r.get("Écart de juste valeur net (MAD)"), 0.0), "methode": METHODES_UI.get(_txt(r.get("Méthode retenue"))),
            "methode_nci": "complet" if _txt(r.get("Méthode NCI")).lower().startswith("complet") else "partiel", "jv_nci": _num(r.get("Juste valeur des NCI (MAD)")),
            "dividendes_verses": _num(r.get("Dividendes versés (MAD)"), 0.0), "pouvoir": OUINON.get(_txt(r.get("Pouvoir")), None),
            "rendements_variables": OUINON.get(_txt(r.get("Rendements variables")), None), "droits_substantifs_tiers": OUINON.get(_txt(r.get("Droits substantifs de tiers")), None) is True,
            "controle_de_fait": bool(r.get("Contrôle de fait")) if _txt(r.get("Contrôle de fait")) not in ("", "False", "nan") else False,
            "justification_controle": _txt(r.get("Justification du contrôle")), "ecart_jv_amort_cumule": _num(r.get("Amort. cumulé écart JV (MAD)"), 0.0),
            "ecart_jv_amort_exercice": _num(r.get("Amort. exercice écart JV (MAD)"), 0.0), "perte_valeur_gw_cumul": _num(r.get("Dépréciation goodwill cumulée (MAD)"), 0.0),
            "perte_valeur_gw_exercice": _num(r.get("Dépréciation goodwill exercice (MAD)"), 0.0), "harmonisations": h, "oci": o})
    return res


def organigramme_dot(res: dict, entites: list[dict]) -> str:
    """Organigramme du groupe (format DOT) : un nœud par société (méthode), une flèche par participation (% direct)."""
    per = res["perimetre"].set_index("Société")
    lignes = ["digraph G { rankdir=TB; node [shape=box, style=\"rounded,filled\", fontname=\"Helvetica\", color=\"#0F4C5C\"]; edge [fontname=\"Helvetica\", color=\"#0A2A33\"];"]
    for e in entites:
        m = per.loc[e["nom"], "Méthode"] if e["nom"] in per.index else ""
        fill = "#0F4C5C" if e["role"] == "mere" else ("#F5F3EE" if m.startswith("Intégration") else "#D6A85C")
        fc = "white" if e["role"] == "mere" else "#0A2A33"
        lignes.append(f'"{e["nom"]}" [label="{e["nom"]}\\n{m}", fillcolor="{fill}", fontcolor="{fc}"];')
    for e in entites:
        for p in _participations(e):
            lignes.append(f'"{p["detenteur"]}" -> "{e["nom"]}" [label="{_num(p.get("pct_direct"), 0):.0f} %"];')
    lignes.append("}")
    return "\n".join(lignes)


def excel_consolidation(res: dict) -> bytes:
    """Classeur Excel de la consolidation (une feuille par état ou tableau de justification). Montants en MAD."""
    import io
    feuilles = [("Situation financière", "situation"), ("Résultat net", "resultat"), ("Résultat global", "resultat_global"), ("Variations CP", "variations_cp"),
                ("Périmètre", "perimetre"), ("Goodwill IFRS 3", "goodwill"), ("NCI", "nci"), ("Mise en équivalence", "mee"), ("Éliminations", "eliminations"),
                ("Écritures", "ecritures"), ("Harmonisation", "harmonisation"), ("Conversion IFRS", "conversion"), ("Rapprochements", "rapprochement"),
                ("Contrôles", "controles"), ("Conformité", "conformite")]
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as w:
        for titre, cle in feuilles:
            df = res.get(cle)
            if df is None or len(df) == 0:
                df = pd.DataFrame({"Information": ["Aucune donnée pour cette feuille."]})
            df.to_excel(w, sheet_name=titre[:31], index=False)
            ws = w.sheets[titre[:31]]
            for col in ws.columns:
                ws.column_dimensions[col[0].column_letter].width = min(max(len(str(c.value or "")) for c in col) + 2, 60)
            for c in ws[1]:
                c.font = c.font.copy(bold=True, color="FFFFFF")
                c.fill = c.fill.copy(fgColor="0F4C5C", fill_type="solid")
        manq = pd.DataFrame({"Donnée manquante ou limite": res["donnees_manquantes"] + res["avertissements"] + res["non_chiffre"]})
        manq.to_excel(w, sheet_name="Limites", index=False)
        w.sheets["Limites"].column_dimensions["A"].width = 120
    return buf.getvalue()

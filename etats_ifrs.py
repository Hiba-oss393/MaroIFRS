"""États financiers IFRS complets d'une société (présentation du modèle « États financiers consolidés types IFRS 2025 », IAS 1).

Cinq états : situation financière, résultat net, résultat global, variations des capitaux propres, flux de trésorerie.
Module de PRÉSENTATION : il ne relit aucun document et ne recalcule aucun retraitement. Il reprend les montants (en milliers) produits par
`etats_consolides` (app.py) et les range dans les rubriques du modèle. Les rubriques que la comptabilité CGNC ne permet pas de chiffrer
(droits d'utilisation IFRS 16, immeubles de placement, avantages du personnel, autres éléments du résultat global...) apparaissent avec « – » :
rien n'est inventé. Aucune dépendance à Streamlit.
"""
import pandas as pd

TITRE, LIGNE, SOUS, TOTAL = "titre", "ligne", "sous-total", "total"
TIRET = "–"


def _v(df, poste, defaut=0):
    """Montant d'un poste d'un état de `etats_consolides` (0 si absent)."""
    ligne = df.loc[df["Poste"] == poste, "Montant"]
    return float(ligne.iloc[0]) if len(ligne) else defaut


def fmt(v):
    """Montant à la française : milliers séparés par une espace, négatifs entre parenthèses, « – » pour une rubrique non chiffrée."""
    if v is None:
        return TIRET
    n = int(round(v))
    s = f"{abs(n):,}".replace(",", " ")
    return f"({s})" if n < 0 else s


def _somme(*valeurs):
    return sum(v for v in valeurs if v is not None)


def situation(conso):
    """État consolidé de la situation financière (actifs ; capitaux propres et passifs). Les totaux sont la somme des lignes affichées."""
    a, p, det = conso["actif"], conso["passif"], conso.get("details", {})
    dtl = det.get("dtl", 0)                                   # passif d'impôt différé, isolé des « autres dettes »
    incorp, corp = _v(a, "Immobilisations incorporelles"), _v(a, "Immobilisations corporelles")
    financ, dta = _v(a, "Immobilisations financières"), _v(a, "Impôt différé actif")
    gw, mee = _v(a, "Goodwill (écarts d'acquisition)"), _v(a, "Titres mis en équivalence")
    stocks, autres_cr, clients = _v(a, "Stocks et en-cours"), _v(a, "Autres créances et comptes de régularisation"), _v(a, "Clients et comptes rattachés")
    vmp, tres = _v(a, "Valeurs mobilières de placement"), _v(a, "Disponibilités")
    nc = _somme(gw, incorp, corp, mee, financ, dta)
    c = _somme(stocks, autres_cr, clients, vmp, tres)
    capital, primes = _v(p, "Capital"), _v(p, "Primes d'émission et de fusion")
    autres_cp, res_nd = _v(p, "Autres"), _v(p, "Réserves") + _v(p, "Résultat net part du groupe")
    cp_prop = _somme(capital, primes, autres_cp, res_nd)
    nci = _v(p, "Intérêts minoritaires")
    cp = cp_prop + nci
    prov, emprunts = _v(p, "Provisions pour risques et charges"), _v(p, "Emprunts et dettes financières")
    fourn, tres_p = _v(p, "Fournisseurs et comptes rattachés"), _v(p, "Trésorerie - Passif")
    autres_p = _v(p, "Autres dettes et comptes de régularisation") - dtl
    pnc = _somme(None, emprunts, dtl, prov)
    pc = _somme(tres_p, fourn, autres_p)
    L = []
    add = lambda poste, ref, mt, typ=LIGNE: L.append((poste, ref, mt, typ))
    add("ACTIFS", "", None, TITRE)
    add("Non courants", "IAS 1.60, IAS 1.66-67", None, TITRE)
    add("Goodwill", "IAS 1.55", gw)
    add("Autres immobilisations incorporelles", "IAS 1.54(c)", incorp)
    add("Immobilisations corporelles", "IAS 1.54(a)", corp)
    add("Actifs au titre de droits d'utilisation", "IFRS 16.47", None)
    add("Participations comptabilisées selon la méthode de la mise en équivalence", "IAS 1.54(e)", mee)
    add("Immeubles de placement", "IAS 1.54(b)", None)
    add("Autres actifs financiers non courants", "IAS 1.54(d)", financ)
    add("Actifs d'impôt différé", "IAS 1.54(o)", dta)
    add("Actifs non courants", "IAS 1.60", nc, SOUS)
    add("Courants", "IAS 1.60, IAS 1.66", None, TITRE)
    add("Stocks", "IAS 1.54(g)", stocks)
    add("Charges payées d'avance et autres actifs courants", "IAS 1.55", autres_cr)
    add("Clients et autres débiteurs", "IAS 1.54(h)", clients)
    add("Autres actifs financiers courants", "IAS 1.54(d)", vmp)
    add("Trésorerie et équivalents de trésorerie", "IAS 1.54(i)", tres)
    add("Actifs courants", "IAS 1.60", c, SOUS)
    add("Total des actifs", "IAS 1.55", nc + c, TOTAL)
    add("CAPITAUX PROPRES ET PASSIFS", "", None, TITRE)
    add("Capitaux propres attribuables aux propriétaires de la société mère", "", None, TITRE)
    add("Capital social", "IAS 1.54(r)", capital)
    add("Prime d'émission", "IAS 1.78(e)", primes)
    add("Autres composantes des capitaux propres", "IAS 1.78(e)", autres_cp)
    add("Résultats non distribués", "IAS 1.54(r)", res_nd)
    add("Capitaux propres attribuables aux propriétaires de la société mère", "", cp_prop, SOUS)
    add("Participations ne donnant pas le contrôle", "IAS 1.54(q)", nci)
    add("Total des capitaux propres", "IAS 1.55", cp, TOTAL)
    add("PASSIFS", "", None, TITRE)
    add("Non-courants", "IAS 1.60, IAS 1.69", None, TITRE)
    add("Passif net au titre de la retraite et autres avantages du personnel", "IAS 1.55", None)
    add("Emprunts", "IAS 1.54(m)", emprunts)
    add("Obligations locatives", "IFRS 16.47(b)", None)
    add("Passifs d'impôt différé", "IAS 1.54(o)", dtl)
    add("Provisions", "IAS 1.54(l)", prov)
    add("Passifs non courants", "IAS 1.60", pnc, SOUS)
    add("Courants", "IAS 1.60, IAS 1.69", None, TITRE)
    add("Emprunts (dont concours bancaires)", "IAS 1.54(m)", tres_p)
    add("Fournisseurs et autres créditeurs", "IAS 1.54(k)", fourn)
    add("Passifs sur contrat et autres passifs", "IAS 1.55", autres_p)
    add("Passifs courants", "IAS 1.60", pc, SOUS)
    add("Total des passifs", "IAS 1.55", pnc + pc, TOTAL)
    add("Total des capitaux propres et des passifs", "IAS 1.55", cp + pnc + pc, TOTAL)
    return {"lignes": L, "total_actif": nc + c, "total_passif": cp + pnc + pc, "ecart": (nc + c) - (cp + pnc + pc),
            "composantes": {"capital": capital, "primes": primes, "autres": autres_cp, "reserves_et_resultat": res_nd, "nci": nci,
                            "cp": cp, "stocks": stocks, "clients": clients, "autres_creances": autres_cr, "vmp": vmp, "tresorerie": tres,
                            "tresorerie_passif": tres_p, "immobilise": nc, "fournisseurs": fourn, "autres_passifs": autres_p + dtl,
                            "provisions": prov, "emprunts": emprunts}}


def resultat_net(conso, nb_actions=0):
    """État consolidé du résultat net, classement par nature (modèle IAS 1.82). Les éléments « non courants » du CGNC sont reclassés dans les
    autres produits / autres charges, car IAS 1.87 interdit les éléments extraordinaires."""
    c, det = conso["cpc"], conso.get("details", {})
    ca, autres_prod = _v(c, "Chiffre d'affaires"), _v(c, "Autres produits d'exploitation")
    achats, perso = _v(c, "Achats consommés"), _v(c, "Charges de personnel")
    autres_ch, impt_tx, dot = _v(c, "Autres charges d'exploitation"), _v(c, "Impôts et taxes"), _v(c, "Dotations d'exploitation")
    fin, non_cour, impots = _v(c, "Charges et produits financiers"), _v(c, "Charges et produits non-courants"), _v(c, "Impôts sur les résultats")
    mee, minor = _v(c, "Quote-part dans les résultats des entreprises mises en équivalence"), -_v(c, "Résultat minoritaire")
    vs_prod, vs_ach = det.get("var_stock_produits", 0), det.get("var_stock_achats", 0)
    var_stocks = vs_prod + vs_ach
    couts_mat = achats - vs_ach
    produits = autres_prod - vs_prod + max(non_cour, 0)
    charges = autres_ch + impt_tx + min(non_cour, 0)
    r_expl = ca + produits + var_stocks + couts_mat + perso + dot + charges
    charges_fin = det.get("charges_financieres", min(fin, 0))
    produits_fin = fin - charges_fin
    rai = r_expl + mee + fin
    r_net = rai + impots
    prop = r_net - minor
    L = []
    add = lambda poste, ref, mt, typ=LIGNE: L.append((poste, ref, mt, typ))
    add("Produits des activités ordinaires", "IAS 1.82(a)", ca)
    add("Autres produits", "IAS 1.85", produits)
    add("Variations des stocks", "IAS 1.85", var_stocks)
    add("Coûts des matériaux", "IAS 1.85", couts_mat)
    add("Charge au titre des avantages du personnel", "IAS 1.85", perso)
    add("Variation de la juste valeur des immeubles de placement", "IAS 1.85", None)
    add("Amortissements et dépréciation d'actifs non financiers", "IAS 1.85", dot)
    add("Pertes de valeur des actifs financiers et des actifs sur contrat", "IAS 1.82(ba)", None)
    add("Autres charges", "IAS 1.85", charges)
    add("Résultat d'exploitation", "", r_expl, SOUS)
    add("Quote-part du résultat des participations comptabilisées selon la méthode de la mise en équivalence", "IAS 1.82(c)", mee)
    add("Charges financières", "IAS 1.82(b)", charges_fin)
    add("Produits financiers", "IAS 1.85", produits_fin)
    add("Autres éléments financiers", "IAS 1.85", None)
    add("Résultat avant impôt", "", rai, SOUS)
    add("Charge d'impôt", "IAS 1.82(d)", impots)
    add("Résultat pour l'exercice des activités poursuivies", "", r_net, SOUS)
    add("Résultat pour l'exercice des activités abandonnées", "IAS 1.82(ea)", None)
    add("Résultat net pour l'exercice", "IAS 1.81A(a)", r_net, TOTAL)
    add("RÉSULTAT NET POUR L'EXERCICE ATTRIBUABLE AUX :", "", None, TITRE)
    add("Participations ne donnant pas le contrôle", "IAS 1.81B(a)(i)", minor)
    add("Propriétaires de la société mère", "IAS 1.81B(a)(ii)", prop)
    if nb_actions and nb_actions > 0:
        eps = r_net * 1000.0 / nb_actions            # montants en milliers de dirhams
        add("RÉSULTAT PAR ACTION (dirhams)", "", None, TITRE)
        add("Résultat de base par action – total", "IAS 33.66", round(eps, 2))
        add("Résultat dilué par action – total (aucun instrument dilutif connu)", "IAS 33.66", round(eps, 2))
    return {"lignes": L, "resultat_net": r_net, "resultat_exploitation": r_expl, "ecart_cpc": r_net - _v(c, "Résultat net de l'ensemble consolidé"),
            "nci": minor, "proprietaires": prop}


def resultat_global(conso, r_net, nci=0.0):
    """État du résultat global. Les autres éléments du résultat global (réévaluations, écarts actuariels, couvertures, écarts de conversion)
    ne se déduisent pas d'une balance CGNC : ils sont présentés « – » (non renseignés) et le résultat global est égal au résultat net."""
    L = []
    add = lambda poste, ref, mt, typ=LIGNE: L.append((poste, ref, mt, typ))
    add("Résultat net pour l'exercice", "IAS 1.81A(a)", r_net, SOUS)
    add("AUTRES ÉLÉMENTS DU RÉSULTAT GLOBAL", "", None, TITRE)
    add("Éléments qui ne seront pas reclassés ultérieurement en résultat net", "IAS 1.82A(a)(i)", None, TITRE)
    add("Réévaluation des terrains et constructions", "IAS 16.77(f)", None)
    add("Réévaluations du passif net au titre des régimes à prestations définies", "IAS 19.120(c)", None)
    add("Impôt sur le résultat relatif aux éléments qui ne seront pas reclassés", "IAS 1.90, 91(b)", None)
    add("Éléments qui seront reclassés ultérieurement en résultat net", "IAS 1.82A(a)(ii)", None, TITRE)
    add("Couvertures de flux de trésorerie – profits (pertes) de l'exercice", "IFRS 7.24C(b)(i)", None)
    add("Couvertures de flux de trésorerie – reclassement en résultat net", "IAS 1.92", None)
    add("Écarts de change provenant de la conversion des établissements à l'étranger", "IAS 21.52(b)", None)
    add("Quote-part des autres éléments du résultat global des participations mises en équivalence", "IAS 1.82A(b)", None)
    add("Impôt sur le résultat relatif aux éléments qui seront reclassés", "IAS 1.90, 91(b)", None)
    add("Autres éléments du résultat global de l'exercice, après impôt", "IAS 1.81A(b)", None, SOUS)
    add("Total du résultat global pour l'exercice", "IAS 1.81A(c)", r_net, TOTAL)
    add("TOTAL DU RÉSULTAT GLOBAL ATTRIBUABLE AUX :", "", None, TITRE)
    add("Participations ne donnant pas le contrôle", "IAS 1.81B(b)(i)", nci)
    add("Propriétaires de la société mère", "IAS 1.81B(b)(ii)", r_net - nci)
    return {"lignes": L}


COLONNES_CP = ["", "Capital social", "Prime d'émission", "Autres composantes des CP", "Résultats non distribués",
               "Total propriétaires de la mère", "Participations ne donnant pas le contrôle", "Total des capitaux propres"]


def variations_cp(sit, r_net, dividendes=0.0):
    """Tableau des variations des capitaux propres. Le solde d'ouverture est DÉDUIT : clôture − résultat + dividendes (aucune augmentation de capital,
    ni autre mouvement n'est supposé). Les dividendes sont saisis par l'utilisateur (0 par défaut)."""
    k = sit["composantes"]
    cap, pri, aut, nci = k["capital"], k["primes"], k["autres"], k["nci"]
    re_fin = k["reserves_et_resultat"]
    re_ouv = re_fin - r_net + dividendes

    def ligne(lib, c, p, a, r, n):
        vals = [c, p, a, r]
        prop = None if all(x is None for x in vals) else _somme(*vals)
        tot = None if (prop is None and n is None) else _somme(prop, n)
        return [lib, c, p, a, r, prop, n, tot]
    div = -dividendes if dividendes else None
    return [ligne("Solde au début de l'exercice (déduit)", cap, pri, aut, re_ouv, nci),
            ligne("Dividendes versés", None, None, None, div, None),
            ligne("Résultat net pour l'exercice", None, None, None, r_net, None),
            ligne("Autres éléments du résultat global (non renseignés)", None, None, None, None, None),
            ligne("Solde à la clôture", cap, pri, aut, re_fin, nci)]


def flux(n, n1, dividendes_deduits=None):
    """Tableau des flux de trésorerie, méthode indirecte, déduit de DEUX situations (exercice N et exercice N-1) de la même société.
    L'écart avec la variation de trésorerie des deux bilans est contrôlé. Les dotations sont réintégrées en exploitation puis déduites de
    l'investissement (acquisitions nettes = variation de l'actif immobilisé + dotations)."""
    a, b = n["situation"]["composantes"], n1["situation"]["composantes"]
    r_net = n["resultat"]["resultat_net"]
    dot = -_v(n["conso"]["cpc"], "Dotations d'exploitation")
    d = lambda cle: a[cle] - b[cle]
    delta_stocks, delta_cl, delta_ac = d("stocks"), d("clients"), d("autres_creances")
    delta_fo, delta_ap, delta_pr = d("fournisseurs"), d("autres_passifs"), d("provisions")
    expl = r_net + dot - delta_stocks - delta_cl - delta_ac + delta_fo + delta_ap + delta_pr
    acq = -(d("immobilise") + dot)
    placements = -d("vmp")
    inv = acq + placements
    autres_cp = d("cp") - r_net                    # dividendes, augmentation de capital et autres mouvements : déduits
    fin = d("emprunts") + autres_cp
    variation = expl + inv + fin
    tres_n, tres_n1 = a["tresorerie"] - a["tresorerie_passif"], b["tresorerie"] - b["tresorerie_passif"]
    L = []
    add = lambda poste, ref, mt, typ=LIGNE: L.append((poste, ref, mt, typ))
    add("FLUX DE TRÉSORERIE LIÉS AUX ACTIVITÉS D'EXPLOITATION", "IAS 7.18(b)", None, TITRE)
    add("Résultat net pour l'exercice", "IAS 7.18(b)", r_net)
    add("Amortissements et dépréciation d'actifs non financiers", "IAS 7.20(b)", dot)
    add("Variation des stocks", "IAS 7.20(a)", -delta_stocks)
    add("Variation des clients et autres débiteurs", "IAS 7.20(a)", -delta_cl)
    add("Variation des autres actifs courants", "IAS 7.20(a)", -delta_ac)
    add("Variation des fournisseurs et autres créditeurs", "IAS 7.20(a)", delta_fo)
    add("Variation des autres passifs", "IAS 7.20(a)", delta_ap)
    add("Variation des provisions", "IAS 7.20(a)", delta_pr)
    add("Flux de trésorerie nets liés aux activités d'exploitation", "IAS 7.10", expl, SOUS)
    add("FLUX DE TRÉSORERIE LIÉS AUX ACTIVITÉS D'INVESTISSEMENT", "IAS 7.16", None, TITRE)
    add("Acquisitions nettes d'immobilisations (déduites)", "IAS 7.16(a)", acq)
    add("Variation des autres actifs financiers courants", "IAS 7.16(c)", placements)
    add("Flux de trésorerie nets liés aux activités d'investissement", "IAS 7.10", inv, SOUS)
    add("FLUX DE TRÉSORERIE LIÉS AUX ACTIVITÉS DE FINANCEMENT", "IAS 7.17", None, TITRE)
    add("Variation des emprunts et dettes financières", "IAS 7.17(c)", d("emprunts"))
    add("Dividendes versés et autres variations des capitaux propres (déduits)", "IAS 7.17(a), 7.17(e)", autres_cp)
    add("Flux de trésorerie nets liés aux activités de financement", "IAS 7.10", fin, SOUS)
    add("Variation nette de la trésorerie", "IAS 7.45", variation, TOTAL)
    add("Trésorerie nette à l'ouverture (exercice précédent)", "IAS 7.45", tres_n1)
    add("Trésorerie nette à la clôture", "IAS 7.45", tres_n1 + variation, TOTAL)
    return {"lignes": L, "ecart": variation - (tres_n - tres_n1), "variation": variation, "tresorerie_cloture_bilan": tres_n}


def construire(conso, nb_actions=0, dividendes=0.0, conso_n1=None):
    """Les cinq états à partir du résultat de `etats_consolides` (et, si disponible, de celui de l'exercice précédent)."""
    dispo = conso.get("dispo") or {"actif", "passif", "cpc"}
    res = {"situation": None, "resultat": None, "resultat_global": None, "variations_cp": None, "flux": None, "raison_flux": ""}
    if {"actif", "passif"} <= dispo:
        res["situation"] = situation(conso)
    if "cpc" in dispo:
        res["resultat"] = resultat_net(conso, nb_actions)
        res["resultat_global"] = resultat_global(conso, res["resultat"]["resultat_net"], res["resultat"]["nci"])
    if res["situation"] and res["resultat"]:
        res["variations_cp"] = variations_cp(res["situation"], res["resultat"]["resultat_net"], dividendes)
        if conso_n1 is not None and {"actif", "passif", "cpc"} <= (conso_n1.get("dispo") or set()):
            n1 = {"situation": situation(conso_n1), "resultat": resultat_net(conso_n1), "conso": conso_n1}
            res["flux"] = flux({"situation": res["situation"], "resultat": res["resultat"], "conso": conso}, n1)
        else:
            res["raison_flux"] = ("Le tableau des flux de trésorerie se déduit de DEUX bilans (exercice N et exercice N-1). Importez un jeu d'états de "
                                  "synthèse PDF (bilan et CPC avec la colonne de l'exercice précédent), ou une balance de l'exercice précédent.")
    elif not res["situation"]:
        res["raison_flux"] = "Importez le bilan (actif et passif) et le CPC pour établir le tableau des flux de trésorerie."
    return res


def en_dataframe(lignes):
    """Lignes (poste, référence, montant, type) -> DataFrame d'affichage (Poste, Référence, Milliers de MAD) + liste des types."""
    df = pd.DataFrame([(p, r, fmt(m) if typ != TITRE else "") for p, r, m, typ in lignes], columns=["Poste", "Référence", "Milliers de MAD"])
    return df, [typ for _p, _r, _m, typ in lignes]


def variations_en_dataframe(rows):
    return pd.DataFrame([[r[0]] + [fmt(x) for x in r[1:]] for r in rows], columns=COLONNES_CP)

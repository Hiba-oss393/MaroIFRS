"""MaroIFRS - diagnostic d'une balance dont le total débit diffère du total crédit.

Il ne corrige rien : il formule des pistes classées (compte égal à l'écart, signe inversé, doublon, rapport 1 000, classes absentes)
pour que l'utilisateur sache où chercher. Aucun montant n'est modifié.
"""
import math


def diagnostiquer(df, tolerance=1.0):
    """df : colonnes compte, libelle, debit, credit. Retourne une liste de phrases (vide si la balance est équilibrée)."""
    deb, cre = float(df["debit"].sum()), float(df["credit"].sum())
    ecart = deb - cre
    if abs(ecart) <= tolerance:
        return []
    cote = "débit" if ecart > 0 else "crédit"
    a = abs(ecart)
    pistes = [f"Écart de {a:,.2f} : le total {cote} est trop grand (ou le total {'crédit' if cote == 'débit' else 'débit'} trop petit)."]
    lib = (lambda r: str(r.get("libelle", ""))[:45]) if "libelle" in df.columns else (lambda r: "")
    lignes = df.to_dict("records")
    # 1. un compte dont le montant est égal à l'écart : ligne en trop dans un camp, ou ligne manquante dans l'autre
    for r in lignes:
        for sens in ("debit", "credit"):
            v = float(r.get(sens) or 0)
            if v and abs(v - a) <= tolerance:
                pistes.append(f"Le compte {r['compte']} ({lib(r)}) a un {sens} égal à l'écart : ligne manquante dans l'autre colonne, ou montant à inscrire de l'autre côté.")
    # 2. un compte dont le double est égal à l'écart : montant inscrit dans la mauvaise colonne
    for r in lignes:
        for sens in ("debit", "credit"):
            v = float(r.get(sens) or 0)
            if v and abs(2 * v - a) <= tolerance:
                pistes.append(f"Le compte {r['compte']} ({lib(r)}) : {sens} de {v:,.2f}, dont le double égale l'écart. Montant peut-être inscrit dans la mauvaise colonne (débit / crédit).")
    # 3. comptes doublés
    vus = {}
    for r in lignes:
        vus.setdefault(str(r["compte"]), []).append(r)
    for c, rs in vus.items():
        if len(rs) > 1:
            pistes.append(f"Le compte {c} apparaît {len(rs)} fois : doublon possible.")
    # 4. rapport en puissance de 10 (unité différente selon les documents)
    if deb > 0 and cre > 0:
        rap = max(deb, cre) / min(deb, cre)
        p = math.log10(rap)
        if rap > 5 and abs(p - round(p)) < 0.05:
            pistes.append(f"Les deux totaux sont dans un rapport de {rap:,.0f} : deux documents sont probablement dans des unités différentes (dirhams / milliers / millions).")
    # 5. classes absentes
    classes = {str(r["compte"])[:1] for r in lignes}
    noms = {"1": "financement permanent (capitaux propres, dettes)", "2": "actif immobilisé", "3": "actif circulant", "4": "passif circulant",
            "5": "trésorerie", "6": "charges", "7": "produits"}
    manq = [f"{k} ({v})" for k, v in noms.items() if k not in classes]
    if manq:
        pistes.append("Classes de comptes absentes : " + ", ".join(manq) + ". Un document (bilan passif, CPC…) manque peut-être.")
    # 6. comptes avec débit ET crédit, ou montants négatifs
    neg = [str(r["compte"]) for r in lignes if float(r.get("debit") or 0) < 0 or float(r.get("credit") or 0) < 0]
    if neg:
        pistes.append("Montants négatifs lus sur les comptes : " + ", ".join(neg[:8]) + ". Souvent un signe « - » ou des parenthèses mal lus.")
    pistes.append("Vérifiez d'abord les pistes ci-dessus, corrigez dans le tableau modifiable, puis la balance se recontrôle automatiquement.")
    return pistes

"""MaroIFRS - protection des libellés dans les fichiers Excel générés.

PROBLEME CORRIGE : openpyxl enregistre comme FORMULE toute chaîne qui commence par « = ». Les libellés du tableau de passage fiscal
(« = Résultat comptable avant impôt », « = Résultat fiscal brut », « = Résultat fiscal net (base imposable) ») étaient donc écrits comme
des formules ; Excel les évaluait et affichait #NOM?. La même chose se produirait pour tout libellé importé qui commence par « = ».

CORRECTIF : proteger_textes(classeur) repasse en TEXTE toute cellule dont le contenu est une chaîne enregistrée comme formule, juste avant
l'enregistrement. Les montants (nombres) et les formules voulues ne sont pas touchés : les rapports de MaroIFRS ne contiennent aucune formule
(les seules formules de l'application sont dans le modèle de balance, qui n'appelle pas cette fonction).
Aucun calcul n'est modifié ; seule la façon d'écrire le libellé dans le fichier change.
"""
from openpyxl.utils import get_column_letter  # noqa: F401  (import de contrôle : openpyxl est déjà une dépendance de l'application)


def _en_texte(cellule):
    cellule.data_type = "s"
    try:
        cellule._style.quotePrefix = 1       # Excel conserve le texte même si l'utilisateur modifie la cellule (apostrophe invisible)
    except Exception:
        pass


def proteger_textes(classeur):
    """Convertit en texte toute chaîne enregistrée comme formule. Retourne le nombre de cellules corrigées."""
    n = 0
    for feuille in classeur.worksheets:
        for ligne in feuille.iter_rows():
            for c in ligne:
                if c.data_type == "f" and isinstance(c.value, str):
                    _en_texte(c)
                    n += 1
    return n


def dataframe_vers_excel(df, cible, **kwargs):
    """DataFrame.to_excel (moteur openpyxl) avec libellés protégés. `cible` : chemin ou fichier en mémoire."""
    import pandas as pd
    with pd.ExcelWriter(cible, engine="openpyxl") as ecrivain:
        df.to_excel(ecrivain, **kwargs)
        proteger_textes(ecrivain.book)

"""Ajoute les états financiers IFRS (comptes convertis du CGNC vers les IFRS) aux rapports PDF et Excel.

Les cinq états sont ceux affichés dans la page Conversion (module etats_ifrs) : même source, mêmes montants, aucun recalcul.
Ce module ne modifie pas le rapport de conformité : il produit les pages / feuilles supplémentaires puis les assemble à la suite
du PDF et du classeur existants. Si l'assemblage échoue, le rapport d'origine est rendu tel quel (jamais de fichier cassé).
"""
import io

import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.properties import PageSetupProperties
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import cm
from reportlab.platypus import PageBreak, Paragraph, Spacer

import charte_pdf as cp
import etats_ifrs as E

TITRES = [("situation", "Etat consolide de la situation financiere"), ("resultat", "Etat consolide du resultat net"),
          ("resultat_global", "Etat consolide du resultat global"), ("variations_cp", "Etat consolide des variations des capitaux propres"),
          ("flux", "Tableau consolide des flux de tresorerie")]
LIBELLES = {"situation": "État de la situation financière", "resultat": "État du résultat net", "resultat_global": "État du résultat global",
            "variations_cp": "Tableau des variations des capitaux propres", "flux": "Tableau des flux de trésorerie"}
NOTES = {"situation": "Après retraitements IFRS chiffrés par MaroIFRS. « – » : rubrique non chiffrable à partir des comptes CGNC.",
         "resultat": "Classement par nature. Les éléments non courants du CGNC sont reclassés dans les autres produits et charges (IAS 1.87).",
         "resultat_global": "Les autres éléments du résultat global ne se déduisent pas d'une balance CGNC : non renseignés (« – »). Le résultat global est alors égal au résultat net.",
         "variations_cp": "Le solde d'ouverture est déduit (clôture - résultat + dividendes). Aucune augmentation de capital ni autre mouvement n'est supposé.",
         "flux": "Méthode indirecte déduite des bilans N et N-1 ; dividendes et autres mouvements de capitaux propres déduits ; acquisitions d'immobilisations estimées."}


def _disponibles(res):
    return [cle for cle, _t in TITRES if res.get(cle)]


def _lignes(res, cle):
    """(poste, référence, montant, type) pour les états à trois colonnes."""
    return res[cle]["lignes"] if cle != "variations_cp" else None


def pdf_annexe(res, fichier=""):
    """Pages supplémentaires du rapport PDF (A4 paysage, même charte que le rapport)."""
    buf = io.BytesIO()
    pagesize = landscape(A4)
    doc = cp.DocumentMaro(buf, pagesize=pagesize, leftMargin=1.4 * cm, rightMargin=1.4 * cm, topMargin=2.0 * cm, bottomMargin=1.6 * cm,
                          title="MaroIFRS : états financiers IFRS", author="MaroIFRS")
    st = cp.styles(9)
    W = pagesize[0] - 2.8 * cm
    el = []
    premier = True
    for cle, _t in TITRES:
        if not premier:
            el.append(PageBreak())
        premier = False
        el += cp.titre_section("Annexe - " + LIBELLES[cle] + " (comptes convertis en IFRS)", st)
        el.append(Paragraph(cp.net("En milliers de dirhams. " + NOTES[cle]), st["petit"]))
        el.append(Spacer(1, 4))
        if not res.get(cle):
            raison = res.get("raison_flux") if cle == "flux" else "Document nécessaire non importé (bilan ou CPC)."
            el.append(Paragraph(cp.net("Non établi. " + (raison or "")), st["p"]))
            continue
        if cle == "variations_cp":
            df = E.variations_en_dataframe(res[cle])
            el.append(cp.tableau_pdf(list(df.columns), df.values.tolist(), [W * .24] + [W * .76 / 7] * 7, taille=7.2, droite=tuple(range(1, 8)),
                                     lignes_gras={0, len(df) - 1}))
            continue
        lignes = res[cle]["lignes"]
        gras = {i for i, (_p, _r, _m, ty) in enumerate(lignes) if ty != E.LIGNE}
        rows = [[p, r, (E.fmt(m) if ty != E.TITRE else "")] for p, r, m, ty in lignes]
        el.append(cp.tableau_pdf(["Poste", "Référence", "Milliers de MAD"], rows, [W * .64, W * .2, W * .16], droite=(2,), lignes_gras=gras))
    doc.multiBuild(el, canvasmaker=cp.fabrique_canvas("Etats financiers IFRS (annexe)", fichier, avec_garde=False))
    return buf.getvalue()


def _fusionner(pdf_principal, pdf_annexe_octets):
    """Assemble deux PDF. pypdfium2 (livré avec pdfplumber) d'abord, pypdf ensuite : au moins une des deux bibliothèques est toujours présente."""
    erreurs = []
    try:
        import pypdfium2 as pdfium
        a = pdfium.PdfDocument(pdf_principal)
        b = pdfium.PdfDocument(pdf_annexe_octets)
        debut = len(a)
        a.import_pages(b)
        sortie = io.BytesIO()
        a.save(sortie)
        return sortie.getvalue(), debut
    except Exception as e:
        erreurs.append("pypdfium2 : " + str(e))
    try:
        from pypdf import PdfReader, PdfWriter
        w = PdfWriter()
        for p in PdfReader(io.BytesIO(pdf_principal)).pages:
            w.add_page(p)
        debut = len(w.pages)
        for p in PdfReader(io.BytesIO(pdf_annexe_octets)).pages:
            w.add_page(p)
        w.add_outline_item("Annexe - États financiers IFRS (comptes convertis)", debut)
        sortie = io.BytesIO()
        w.write(sortie)
        return sortie.getvalue(), debut
    except Exception as e:
        erreurs.append("pypdf : " + str(e))
    raise RuntimeError("assemblage du PDF impossible (" + " ; ".join(erreurs) + ")")


def ajouter_au_pdf(pdf_principal, res, fichier="", strict=False):
    """Rapport PDF + pages des états IFRS. strict=False : en cas d'échec, le rapport d'origine est rendu inchangé ; strict=True : l'erreur est levée (l'application l'affiche)."""
    try:
        sortie, _debut = _fusionner(pdf_principal, pdf_annexe(res, fichier))
        return sortie
    except Exception:
        if strict:
            raise
        return pdf_principal


def _feuille(wb, titre, entetes, lignes, types, note, position):
    ws = wb.create_sheet(titre[:31], position)
    ws.sheet_view.showGridLines = False
    ws.sheet_properties.tabColor = "D6A85C"
    fin = Side(style="thin", color="D9E1E2")
    cadre = Border(left=fin, right=fin, top=fin, bottom=fin)
    ws.cell(row=1, column=1, value=note).font = Font(name="Calibri", size=10, italic=True, color="52666B")
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=max(3, len(entetes)))
    ws.cell(row=1, column=1).alignment = Alignment(wrap_text=True, vertical="top")
    ws.row_dimensions[1].height = 34
    for j, e in enumerate(entetes, 1):
        c = ws.cell(row=3, column=j, value=e)
        c.font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="0F4C5C")
        c.border = cadre
        c.alignment = Alignment(wrap_text=True, vertical="center", horizontal="left" if j <= (2 if len(entetes) == 3 else 1) else "right")
    nb_texte = 2 if len(entetes) == 3 else 1                  # colonnes de texte (libellé, référence) : le reste est numérique
    for i, lg in enumerate(lignes):
        ty = types[i]
        for j, v in enumerate(lg, 1):
            if j > nb_texte and ty == E.TITRE:
                v = ""
            elif j > nb_texte and v is None:
                v = E.TIRET
            c = ws.cell(row=4 + i, column=j, value=v)
            c.border = cadre
            if j > nb_texte:
                c.alignment = Alignment(horizontal="right")
                if isinstance(v, (int, float)):
                    c.number_format = '#,##0;(#,##0);"–"'
            gras = ty in (E.SOUS, E.TOTAL, E.TITRE)
            c.font = Font(name="Calibri", size=11, bold=gras, color="0F4C5C" if ty == E.TITRE else "12262B")
            if ty == E.TOTAL:
                c.fill = PatternFill("solid", fgColor="C9DDE1")
            elif ty == E.SOUS:
                c.fill = PatternFill("solid", fgColor="DDEBED")
            elif ty == E.TITRE:
                c.fill = PatternFill("solid", fgColor="F1F4F5")
    ws.column_dimensions["A"].width = 78 if len(entetes) == 3 else 46
    for col in "BCDEFGH"[:len(entetes) - 1]:
        ws.column_dimensions[col].width = 22 if len(entetes) == 3 else 17
    ws.freeze_panes = "A4"
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, 0
    ws.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
    ws.oddFooter.center.text = "MaroIFRS · Page &P sur &N"
    return ws


def ajouter_a_excel(xlsx, res, strict=False):
    """Classeur du rapport + une feuille par état IFRS, placées juste après la synthèse. En cas d'échec : le classeur d'origine."""
    try:
        wb = load_workbook(io.BytesIO(xlsx))
        position = 1
        noms = {"situation": "IFRS Situation", "resultat": "IFRS Résultat net", "resultat_global": "IFRS Résultat global",
                "variations_cp": "IFRS Variations CP", "flux": "IFRS Flux trésorerie"}
        for cle, _t in TITRES:
            if cle == "variations_cp" and res.get(cle):
                lignes = [r for r in res[cle]]
                _feuille(wb, noms[cle], E.COLONNES_CP, lignes, [E.LIGNE] * (len(lignes) - 1) + [E.TOTAL],
                         "Comptes convertis en IFRS, en milliers de dirhams. " + NOTES[cle], position)
            elif res.get(cle):
                lg = res[cle]["lignes"]
                _feuille(wb, noms[cle], ["Poste", "Référence", "Milliers de MAD"], [[p, r, (None if ty == E.TITRE else m)] for p, r, m, ty in lg],
                         [ty for _p, _r, _m, ty in lg], "Comptes convertis en IFRS, en milliers de dirhams. " + NOTES[cle], position)
            else:
                raison = res.get("raison_flux") if cle == "flux" else "Document nécessaire non importé (bilan ou CPC)."
                _feuille(wb, noms[cle], ["Poste", "Référence", "Milliers de MAD"], [[LIBELLES[cle], "", None]], [E.TITRE],
                         "Non établi. " + (raison or ""), position)
            position += 1
        sortie = io.BytesIO()
        wb.save(sortie)
        return sortie.getvalue()
    except Exception:
        if strict:
            raise
        return xlsx

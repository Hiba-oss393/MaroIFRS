"""MaroIFRS - habillage visuel (identité, feuille de style, logo, illustration, photographies, carrousel, bandeau défilant, définition des pages).

Ce module ne contient AUCUNE logique comptable et n'importe pas Streamlit : il ne fournit que des textes (CSS, SVG) et des constantes.
app.py l'utilise pour afficher la navigation et le style ; modifier ce fichier ne change aucun calcul, aucun résultat, aucun export.

Charte (palette B) : PÉTROLE #0F4C5C (identité), PÉTROLE FONCÉ #0A2A33 (en-têtes, textes forts), SABLE #D6A85C (accents, actions), fond #F5F3EE, cartes blanches.
  Le vert (#2E7D32) et le rouge (#B94A48) ne servent que pour les statuts conforme / anomalie.
"""

import base64
import json
from html import escape
from pathlib import Path

# ------------------------------ pages ------------------------------
# identifiant : (libellé, icône Material). L'identifiant sert de clé de conteneur (page_<id>) et de valeur de st.session_state["page"].
PAGES = {
    "accueil": ("Accueil", ":material/home:"),
    "transformation": ("Conversion", ":material/upload_file:"),
    "resultats": ("Résultats", ":material/fact_check:"),
    "dashboard": ("Tableau de bord", ":material/dashboard:"),
    "normes": ("Normes IAS/IFRS", ":material/menu_book:"),
    "fiscal": ("Contrôle fiscal", ":material/receipt_long:"),
    "calc": ("Calculateurs", ":material/calculate:"),
    "conso": ("Consolidation", ":material/account_tree:"),
    "historique": ("Historique", ":material/history:"),
    "apropos": ("À propos", ":material/info:"),
    "contact": ("Contact", ":material/mail:"),
    "client": ("Espace client", ":material/business_center:"),
    "admin": ("Espace admin", ":material/admin_panel_settings:"),
}
PAGES_ESPACES = ["client", "admin"]                                              # espaces réservés (connexion)
PAGES_BARRE = ["accueil", "transformation", "resultats", "dashboard"]          # rangée horizontale toujours visible
PAGES_MENU = ["normes", "fiscal", "calc", "conso", "historique", "apropos", "contact"]   # menu ☰
GROUPES_MENU = [("Principal", ["accueil", "transformation", "resultats", "dashboard"]),
                ("Référentiels et outils", ["normes", "fiscal", "calc", "conso"]),
                ("Espaces", ["client", "admin"]),
                ("Suivi", ["historique"]),
                ("Informations", ["apropos", "contact"])]
PAGE_PAR_DEFAUT = "accueil"
NAV_FRAGMENT_SEUL = True     # True : changer de page ne relance que la barre de navigation (rapide). False : repli, exécution complète à chaque changement.
STREAMLIT_MIN = (1, 40)     # st.container(key=...), st.fragment, icônes Material des boutons


def css_pages(actif):
    """Masque tous les conteneurs de page sauf la page active.
    Les pages restent calculées à chaque exécution (comme les anciens onglets) : fichiers importés, résultats et historique ne sont jamais perdus
    en changeant de page ; seul l'affichage change."""
    regles = []
    for p in PAGES:
        if p != actif:
            regles.append('[data-testid="stLayoutWrapper"]:has(> .st-key-page_%s){display:none !important;}' % p)
            regles.append('.st-key-page_%s{display:none !important;}' % p)
    return "<style>/*maro-page:%s*/" % actif + "\n".join(regles) + "</style>"


# ------------------------------ logo et illustration ------------------------------
def logo_svg(taille=40):
    """Symbole : trois barres croissantes (graphique financier) dans un anneau (normes internationales), point orange = résultat."""
    return ('<svg viewBox="0 0 48 48" width="%d" height="%d" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="MaroIFRS">'
            '<rect x="1.5" y="1.5" width="45" height="45" rx="13" fill="#0F4C5C"/>'
            '<circle cx="24" cy="24" r="16.5" fill="none" stroke="#FFFFFF" stroke-opacity=".55" stroke-width="1.6"/>'
            '<rect x="12.5" y="26" width="6" height="10" rx="2" fill="#FFFFFF"/>'
            '<rect x="21" y="20" width="6" height="16" rx="2" fill="#FFFFFF"/>'
            '<rect x="29.5" y="13" width="6" height="23" rx="2" fill="#FFFFFF"/>'
            '<circle cx="32.5" cy="9.2" r="3.6" fill="#D6A85C"/></svg>') % (taille, taille)


def _symbole(x, y, taille):
    """Symbole seul, placé dans le cadre (x, y, taille x taille). Anneau, barres croissantes, point orange."""
    return ('<svg x="%s" y="%s" width="%s" height="%s" viewBox="0 0 48 48">'
            '<rect x="1.5" y="1.5" width="45" height="45" rx="13" fill="#0F4C5C"/>'
            '<circle cx="24" cy="24" r="16.5" fill="none" stroke="#FFFFFF" stroke-opacity=".55" stroke-width="1.6"/>'
            '<rect x="12.5" y="26" width="6" height="10" rx="2" fill="#FFFFFF"/>'
            '<rect x="21" y="20" width="6" height="16" rx="2" fill="#FFFFFF"/>'
            '<rect x="29.5" y="13" width="6" height="23" rx="2" fill="#FFFFFF"/>'
            '<circle cx="32.5" cy="9.2" r="3.6" fill="#D6A85C"/></svg>') % (x, y, taille, taille)


# Géométrie du logo complet (unités du viewBox). Le symbole occupe 40 x 40 et son centre vertical est à y = 22.
# Le nom est centré sur ce même axe : hauteur des capitales = 0,72 x corps ; sans slogan, ligne de base = 22 + hauteur/2 ;
# avec slogan, le bloc nom + slogan (écart de 4) est centré sur y = 22.
_CORPS_NOM, _CORPS_SLOGAN, _CAPS = 23.0, 10.5, 0.72
_X_TEXTE = 52                                                         # 40 de symbole + 12 d'espace
_LIGNE_NOM_SEUL = 22 + _CAPS * _CORPS_NOM / 2                          # 30,28
_BLOC = _CAPS * _CORPS_NOM + 4 + _CAPS * _CORPS_SLOGAN                 # 28,12
_LIGNE_NOM_DUO = 22 - _BLOC / 2 + _CAPS * _CORPS_NOM                   # 24,50
_LIGNE_SLOGAN = _LIGNE_NOM_DUO + 4 + _CAPS * _CORPS_SLOGAN             # 36,06
POLICE_LOGO = "Inter,Plus Jakarta Sans,Segoe UI,Arial,sans-serif"


def logo_complet_svg(hauteur=44, slogan=True, classe=""):
    """Logo MaroIFRS complet (symbole + nom, avec ou sans slogan) dans un seul SVG : symbole et texte partagent le même axe horizontal."""
    largeur = 214 if slogan else 140
    ligne_nom = _LIGNE_NOM_DUO if slogan else _LIGNE_NOM_SEUL
    txt = ('<text x="%d" y="%.2f" font-family="%s" font-size="%s" font-weight="800" letter-spacing="-0.4" fill="#12262B">Maro<tspan fill="#9A6F1F">IFRS</tspan></text>'
           % (_X_TEXTE, ligne_nom, POLICE_LOGO, _CORPS_NOM))
    if slogan:
        txt += ('<text x="%d" y="%.2f" font-family="%s" font-size="%s" font-weight="500" fill="#52666B">Conversion CGNC · IAS · IFRS</text>'
                % (_X_TEXTE, _LIGNE_SLOGAN, POLICE_LOGO, _CORPS_SLOGAN))
    return ('<svg class="%s" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d 44" width="%.1f" height="%d" role="img" aria-label="MaroIFRS%s">%s%s</svg>'
            % (classe, largeur, hauteur * largeur / 44, hauteur, " : conversion CGNC, IAS, IFRS" if slogan else "", _symbole(0, 2, 40), txt))


def boutons_flottants(actif="", tr=lambda t: t):
    """Boutons colorés fixés au bord droit de l'écran : accès direct aux espaces client et admin (liens data-maro-go, traités par le script d'interface)."""
    icones = {
        "client": '<path d="M4 8h16v11H4zM9 8V6a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2M4 13h16"/>',
        "admin": '<path d="M12 3l7 3v5c0 4.5-3 8-7 10-4-2-7-5.5-7-10V6z"/><path d="M9 12l2 2 4-4"/>',
    }
    liens = []
    for p, cls in (("client", "c"), ("admin", "a")):
        lib = tr(PAGES[p][0])
        liens.append('<a href="#" class="%s%s" data-maro-go="%s" aria-label="%s" title="%s"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
                     'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">%s</svg><span>%s</span></a>'
                     % (cls, " on" if p == actif else "", p, escape(lib), escape(lib), icones[p], escape(lib)))
    return '<div class="flt">%s</div>' % "".join(liens)


def logo_barre():
    """Logo de la barre du haut : version complète (avec slogan) ou compacte (symbole + nom) selon la largeur de l'écran (voir CSS)."""
    return logo_complet_svg(44, True, "lg-full") + logo_complet_svg(40, False, "lg-compact")


HERO_SVG = (
    '<svg class="hero-svg" viewBox="0 0 520 340" width="100%" xmlns="http://www.w3.org/2000/svg" role="img" '
    'aria-label="Illustration : graphiques financiers et conversion CGNC vers IFRS">'
    # carte 1 : histogramme
    '<rect x="8" y="14" width="250" height="176" rx="18" fill="#FFFFFF" stroke="#B7D3D8"/>'
    '<rect x="28" y="34" width="70" height="8" rx="4" fill="#CFE3E6"/>'
    '<rect x="28" y="50" width="44" height="6" rx="3" fill="#DDEBED"/>'
    '<g class="hb"><rect x="34" y="124" width="22" height="42" rx="5" fill="#5E9AA6"/><rect x="66" y="108" width="22" height="58" rx="5" fill="#2F7385"/>'
    '<rect x="98" y="116" width="22" height="50" rx="5" fill="#5E9AA6"/><rect x="130" y="92" width="22" height="74" rx="5" fill="#0F4C5C"/>'
    '<rect x="162" y="80" width="22" height="86" rx="5" fill="#0F4C5C"/><rect x="194" y="62" width="22" height="104" rx="5" fill="#D6A85C"/></g>'
    '<line x1="28" y1="168" x2="238" y2="168" stroke="#E4E8E8"/>'
    # carte 2 : courbe
    '<rect x="276" y="0" width="236" height="124" rx="18" fill="#FFFFFF" stroke="#B7D3D8"/>'
    '<rect x="296" y="20" width="60" height="8" rx="4" fill="#CFE3E6"/>'
    '<g stroke="#DDEBED"><line x1="296" y1="56" x2="492" y2="56"/><line x1="296" y1="80" x2="492" y2="80"/><line x1="296" y1="104" x2="492" y2="104"/></g>'
    '<polyline class="hl" points="298,100 328,86 358,92 392,66 426,72 470,38" fill="none" stroke="#0C3E4B" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/>'
    '<circle cx="470" cy="38" r="6" fill="#D6A85C"/><circle cx="470" cy="38" r="11" fill="#D6A85C" fill-opacity=".18"/>'
    # carte 3 : jauge de conformité
    '<rect x="276" y="140" width="236" height="104" rx="18" fill="#FFFFFF" stroke="#B7D3D8"/>'
    '<circle cx="334" cy="192" r="30" fill="none" stroke="#CFE3E6" stroke-width="12"/>'
    '<circle class="hd" cx="334" cy="192" r="30" fill="none" stroke="#0C3E4B" stroke-width="12" stroke-linecap="round" stroke-dasharray="140 189" transform="rotate(-90 334 192)"/>'
    '<path d="M322 192 l8 8 l15 -16" fill="none" stroke="#0C3E4B" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>'
    '<rect x="384" y="168" width="104" height="9" rx="4.5" fill="#CFE3E6"/><rect x="384" y="188" width="82" height="9" rx="4.5" fill="#DDEBED"/>'
    '<rect x="384" y="208" width="94" height="9" rx="4.5" fill="#DDEBED"/>'
    # carte 4 : liste de contrôles
    '<rect x="8" y="206" width="250" height="124" rx="18" fill="#FFFFFF" stroke="#B7D3D8"/>'
    '<g fill="#CFE3E6"><circle cx="38" cy="236" r="10"/><circle cx="38" cy="264" r="10"/><circle cx="38" cy="292" r="10"/></g>'
    '<g fill="none" stroke="#0C3E4B" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M33 236 l3.4 3.4 l6 -6.6"/><path d="M33 264 l3.4 3.4 l6 -6.6"/></g>'
    '<circle cx="38" cy="292" r="4.5" fill="#D6A85C"/>'
    '<rect x="60" y="231" width="120" height="9" rx="4.5" fill="#CFE3E6"/><rect x="60" y="259" width="96" height="9" rx="4.5" fill="#CFE3E6"/>'
    '<rect x="60" y="287" width="108" height="9" rx="4.5" fill="#F3E6CC"/>'
    '<rect x="196" y="228" width="46" height="16" rx="8" fill="#E6F0F2"/><rect x="196" y="256" width="46" height="16" rx="8" fill="#E6F0F2"/>'
    '<rect x="196" y="284" width="46" height="16" rx="8" fill="#F3E6CC"/>'
    # carte 5 : conversion CGNC -> IFRS
    '<rect x="276" y="260" width="236" height="70" rx="18" fill="#FFFFFF" stroke="#B7D3D8"/>'
    '<circle cx="324" cy="295" r="17" fill="#CFE3E6" stroke="#0F4C5C" stroke-width="2"/>'
    '<text x="324" y="299" text-anchor="middle" font-size="10" font-weight="700" fill="#12262B" font-family="Inter,Plus Jakarta Sans,Segoe UI,Arial,sans-serif">CGNC</text>'
    '<path d="M350 295 H398" stroke="#0F4C5C" stroke-width="3" stroke-linecap="round"/><path d="M390 287 l9 8 l-9 8" fill="none" stroke="#0F4C5C" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>'
    '<circle cx="436" cy="295" r="17" fill="#F3E6CC" stroke="#D6A85C" stroke-width="2"/>'
    '<text x="436" y="299" text-anchor="middle" font-size="10" font-weight="700" fill="#12262B" font-family="Inter,Plus Jakarta Sans,Segoe UI,Arial,sans-serif">IFRS</text>'
    '</svg>')


# ------------------------------ feuille de style ------------------------------
CSS = """<style>
/*FONT_INTER*/
/* ============ IDENTITÉ MAROIFRS : pétrole · sable · blanc cassé · le vert et le rouge ne servent qu'aux statuts ============ */
:root {
  --pi: #0F4C5C; --pi-d: #0C3E4B; --pi-t: #0A2A33; --pi-l: #CFE3E6; --pi-xl: #E6F0F2; --pi-dd: #0A2A33;
  --ok: #2E7D32; --ok-l: #DCEBCF; --ok-xl: #E8F5E9;
  --or: #D6A85C; --or-h: #C0924A; --or-t: #9A6F1F; --or-l: #F3E6CC; --or-xl: #FAF3E4;
  --ink: #12262B; --muted: #52666B; --faint: #86979B; --line: #D9E1E2; --line-d: #BFCDD0;
  --bg: #F5F3EE; --blanc: #FFFFFF; --rouge: #B94A48; --sable: #D6A85C;
  --ombre: 0 1px 2px rgba(18,38,43,.05), 0 4px 14px rgba(18,38,43,.05);
  --ombre-h: 0 2px 4px rgba(18,38,43,.06), 0 12px 28px rgba(18,38,43,.10);
  --sans: 'Inter','Plus Jakarta Sans','Segoe UI',system-ui,-apple-system,'Helvetica Neue',Arial,sans-serif;
  --serif: var(--sans);
}
html, body, .stApp, .stApp p, .stApp label, .stApp li, .stApp button, .stApp input, .stApp textarea {font-family: var(--sans);}
.stApp {background: var(--bg); color: var(--ink);}
.stApp [data-testid="stMarkdownContainer"] p, .stApp li {color: var(--ink);}
#MainMenu, footer, header {visibility: hidden;}
[data-testid="stHeader"], [data-testid="stAppHeader"], [data-testid="stToolbar"], [data-testid="stDecoration"] {display: none !important; height: 0 !important;}
/* blocs qui ne portent que du style : aucun espace réservé */
[data-testid="stElementContainer"]:has(> [data-testid="stMarkdown"] style), [data-testid="stElementContainer"]:has(> [data-testid="stMarkdownContainer"] style) {display: none !important;}
[data-testid="stSidebar"], [data-testid="collapsedControl"], [data-testid="stSidebarCollapsedControl"], [data-testid="stExpandSidebarButton"] {display: none !important;}
[data-testid="stApp"], [data-testid="stAppViewContainer"], [data-testid="stMain"], [data-testid="stMainBlockContainer"], .block-container, [data-testid="stVerticalBlock"],
[data-testid="stTabs"], [data-testid="stTabPanel"], [data-baseweb="tab-panel"], div[role="tabpanel"] {outline: none !important; box-shadow: none; border: 0;}
::selection {background: var(--pi); color: #FFFFFF;}
.block-container {padding: 0 0 2rem 0 !important; max-width: 100% !important;}
/* plein écran : la barre et le pied vont d'un bord à l'autre ; les contenus gardent un retrait fin et proportionnel à la largeur de l'écran */
:root {--marge: clamp(.9rem, 2.4vw, 3rem);}
[data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"]:not(:has(.st-key-barre)) {padding-left: var(--marge); padding-right: var(--marge);}
[data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] > [data-testid="stElementContainer"] {padding-left: var(--marge); padding-right: var(--marge);}
[data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] {gap: .6rem;}
.stApp [data-testid="stMarkdownContainer"] h4 {font-family: var(--sans) !important; color: var(--ink) !important; font-weight: 700 !important; font-size: 1.25rem !important; letter-spacing: -.01em; margin: 1.5rem 0 .4rem 0; padding-left: .7rem; border-left: 4px solid var(--or); line-height: 1.25;}
:focus-visible {outline: 2px solid var(--or) !important; outline-offset: 2px;}

/* ============ Animations : légères et rapides (≤ 0,35 s), uniquement opacité / déplacement (calculées par la carte graphique) ============
   - fondu + léger glissement horizontal à l'affichage d'une page ; cartes, indicateurs et tableaux apparaissent en cascade (décalage ≤ 0,2 s) ;
   - survol : les cartes se soulèvent, les boutons se soulèvent aussi et se compriment au clic ;
   - désactivées si le système demande de réduire les animations. */
@keyframes fadeIn {from {opacity: 0;} to {opacity: 1;}}
@keyframes riseIn {from {opacity: 0; transform: translateX(-18px);} to {opacity: 1; transform: none;}}
@keyframes riseInR {from {opacity: 0; transform: translateX(18px);} to {opacity: 1; transform: none;}}
@keyframes notifIn {from {opacity: 0; transform: translateX(-22px);} to {opacity: 1; transform: none;}}
@keyframes slideRight {from {opacity: 0; transform: translateX(-14px);} to {opacity: 1; transform: none;}}
@keyframes growX {from {transform: scaleX(0);} to {transform: scaleX(1);}}
@keyframes growY {from {transform: scaleY(0);} to {transform: scaleY(1);}}
@keyframes drawLine {from {stroke-dashoffset: 400;} to {stroke-dashoffset: 0;}}
@keyframes pulseDot {0%, 100% {transform: scale(1);} 50% {transform: scale(1.18);}}
.step, .nc, .panel, .kpi, .stat, .bd, .note, [class*="st-key-fc_"], .st-key-contact_carte {animation: riseIn .4s ease-out both;}
.tw {animation: fadeIn .4s ease-out both;}
[data-testid="stColumn"]:nth-child(even) :is(.step, .nc, .panel, .kpi, .stat), [class*="st-key-fc_"]:nth-child(even) {animation-name: riseInR;}
[data-testid="stColumn"]:nth-child(2) :is(.step, .nc, .panel, .kpi, .stat), [class*="st-key-fc_"]:nth-child(2) {animation-delay: .05s;}
[data-testid="stColumn"]:nth-child(3) :is(.step, .nc, .panel, .kpi, .stat) {animation-delay: .10s;}
[data-testid="stColumn"]:nth-child(4) :is(.step, .nc, .panel, .kpi, .stat) {animation-delay: .15s;}
[data-testid="stColumn"]:nth-child(5) :is(.step, .nc, .panel, .kpi, .stat) {animation-delay: .20s;}
.stats .stat:nth-child(2) {animation-delay: .05s;} .stats .stat:nth-child(3) {animation-delay: .10s;} .stats .stat:nth-child(4) {animation-delay: .15s;}
.bar i {transform-origin: left center; animation: growX .5s ease-out both;}
.hero-svg .hb rect {transform-box: fill-box; transform-origin: bottom; animation: growY .55s ease-out both;}
.hero-svg .hb rect:nth-child(2) {animation-delay: .05s;} .hero-svg .hb rect:nth-child(3) {animation-delay: .10s;} .hero-svg .hb rect:nth-child(4) {animation-delay: .15s;}
.hero-svg .hb rect:nth-child(5) {animation-delay: .20s;} .hero-svg .hb rect:nth-child(6) {animation-delay: .25s;}
.hero-svg .hl {stroke-dasharray: 400; animation: drawLine .9s ease-out both;}
.chip::before, .tags span::before {animation: pulseDot 2.4s ease-in-out infinite;}
@media (prefers-reduced-motion: reduce) {*, *::before, *::after {animation: none !important; transition: none !important;}}

/* ============ Barre de navigation (toujours visible) ============ */
/* Le conteneur collant doit être celui qui est directement dans la page : posé sur un conteneur interne (hauteur de la barre), « sticky » ne s'appliquait jamais. */
[data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"]:has(.st-key-barre) {position: sticky; top: 0; z-index: 90; transition: top .25s ease-out;}
html.maro-sc [data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"]:has(.st-key-barre) {top: 0;}
[data-testid="stLayoutWrapper"]:has(> .st-key-barre) {position: relative; background: #FFFFFF; border: 0; border-bottom: 1px solid var(--line); border-top: 4px solid var(--pi); border-radius: 0; padding: .4rem var(--marge); box-shadow: 0 1px 2px rgba(18,38,43,.05), 0 6px 16px rgba(18,38,43,.08);
  transition: padding .25s ease-out, border-radius .25s ease-out, box-shadow .25s ease-out;}
/* au défilement (classe maro-sc posée par le script) : barre collée en haut, plus basse, ombre plus nette */
html.maro-sc [data-testid="stLayoutWrapper"]:has(> .st-key-barre) {padding: .15rem var(--marge); border-radius: 0; box-shadow: 0 2px 4px rgba(18,38,43,.08), 0 10px 26px rgba(18,38,43,.16);}
html.maro-sc .st-key-barre .stButton button {height: 2.1rem;}
html.maro-sc .brand {height: 2.2rem;} html.maro-sc .brand svg {height: 34px; width: auto;}
html.maro-sc .st-key-langue_ui [data-baseweb="select"] > div {min-height: 2.1rem !important;}
.brand svg {transition: height .25s ease-out;}
.st-key-barre {position: relative;}
/* indicateur animé sous l'onglet actif (positionné par le script ; sans script, le trait fixe ci-dessous reste affiché) */
#maro-ind {position: absolute; left: 0; top: 0; height: 3px; width: 0; border-radius: 3px; background: var(--or); pointer-events: none; z-index: 3; opacity: 0; transition: transform .38s cubic-bezier(.16,1,.3,1), width .38s cubic-bezier(.16,1,.3,1), opacity .15s ease-out;}
#maro-ind.on {opacity: 1;}
html.rv-on .st-key-barre .stButton button::after {display: none !important;}
.st-key-barre {padding: 0;}
.st-key-barre [data-testid="stHorizontalBlock"] {flex-wrap: nowrap !important; gap: .35rem !important; align-items: center;}
.st-key-barre [data-testid="stColumn"] {flex: 0 0 auto !important; width: auto !important; min-width: 0 !important;}
.st-key-barre [data-testid="stColumn"]:last-child {margin-left: auto;}
.st-key-barre [data-testid="stMarkdownContainer"], .st-key-barre [data-testid="stMarkdownContainer"] p, .st-key-barre [data-testid="stElementContainer"] {margin: 0 !important; padding-bottom: 0;}
.brand {display: flex; align-items: center; height: 2.75rem; padding: 0 .9rem 0 .4rem; white-space: nowrap; line-height: 0;}
.brand svg {display: block; overflow: visible; flex: none;}
.brand .lg-compact {display: none;}
.chip {display: inline-flex; align-items: center; gap: .45rem; white-space: nowrap; background: var(--pi-xl); border: 1px solid var(--pi-l); color: var(--ink); padding: .32rem .85rem; border-radius: 999px; font-size: .78rem; font-weight: 600; line-height: 1.2;}
.chip::before {content: ""; width: 7px; height: 7px; border-radius: 50%; background: var(--or);}
/* boutons de navigation */
.st-key-barre .stButton button, .st-key-tiroir .stButton button {box-shadow: none !important; animation: none !important;}
.st-key-barre .stButton button {height: 2.5rem; min-height: 0; padding: 0 1rem; border-radius: 12px; border: 1px solid transparent; background: transparent; position: relative; transition: background-color .15s ease-out, border-color .15s ease-out, height .25s ease-out;}
.st-key-barre .stButton button p {font-weight: 600; font-size: .92rem; color: var(--muted); white-space: nowrap;}
.st-key-barre .stButton button [data-testid="stIconMaterial"] {color: var(--muted); font-size: 1.3rem;}
.st-key-barre .stButton button:hover {background: var(--pi-l); border-color: var(--pi-l);}
.st-key-barre .stButton button:hover p, .st-key-barre .stButton button:hover [data-testid="stIconMaterial"] {color: var(--ink);}
.st-key-barre .stButton button[kind="primary"], .st-key-barre .stButton [data-testid="stBaseButton-primary"] {background: var(--pi); border-color: var(--pi);}
.st-key-barre .stButton button[kind="primary"]:hover, .st-key-barre .stButton [data-testid="stBaseButton-primary"]:hover {background: var(--pi); border-color: var(--pi-d);}
.st-key-barre .stButton button:disabled {opacity: .45; cursor: not-allowed;}
.st-key-barre .stButton button[kind="primary"] p, .st-key-barre .stButton [data-testid="stBaseButton-primary"] p, .st-key-barre .stButton button[kind="primary"] [data-testid="stIconMaterial"], .st-key-barre .stButton button[kind="primary"]:hover p, .st-key-barre .stButton button[kind="primary"]:hover [data-testid="stIconMaterial"] {color: #FFFFFF !important;}
.st-key-barre .stButton button[kind="primary"]::after, .st-key-barre .stButton [data-testid="stBaseButton-primary"]::after {content: ""; position: absolute; left: 22%; right: 22%; bottom: 3px; height: 3px; border-radius: 3px; background: var(--or);}
.st-key-nav_burger .stButton button {border: 1px solid var(--pi); background: #FFFFFF; padding: 0 .95rem 0 .75rem;}
.st-key-nav_burger .stButton button:hover {background: var(--pi-xl); border-color: var(--pi-d);}
.st-key-nav_burger .stButton button p {color: var(--ink);}
.st-key-nav_burger .stButton button [data-testid="stIconMaterial"] {color: var(--ink);}

/* ============ Menu ☰ (tiroir) ============ */
.st-key-nav_scrim {position: fixed !important; inset: 0; z-index: 998; width: 100% !important; height: 100% !important; animation: fadeIn .15s ease-out both;}
.st-key-nav_scrim > div, .st-key-nav_scrim [data-testid="stButton"] {width: 100%; height: 100%;}
.st-key-tiroir [data-testid="stElementContainer"], .st-key-tiroir .stButton {width: 100% !important;}
.st-key-nav_scrim .stButton button {position: absolute; inset: 0; width: 100%; height: 100%; border: 0; border-radius: 0; background: rgba(18,38,43,.30) !important; cursor: default; opacity: 1;}
.st-key-nav_scrim .stButton button p {color: transparent !important; font-size: 0;}
[data-testid="stLayoutWrapper"]:has(> .st-key-tiroir) {position: fixed; top: 0; left: 0; bottom: 0; z-index: 1000; width: min(330px, 88vw);}
.st-key-tiroir {position: absolute; inset: 0; background: #FFFFFF; padding: 1.1rem 1rem 1.4rem 1rem; box-shadow: 8px 0 40px rgba(18,38,43,.18); overflow-y: auto; gap: .3rem !important; animation: slideRight .18s ease-out both;}
.tiroir-t {display: flex; align-items: center; height: 2.6rem; line-height: 0; padding: 0 .4rem; border-bottom: 1px solid var(--line); margin-bottom: .5rem;}
.tiroir-t svg {display: block; overflow: visible;}
.tiroir-g {font-size: .76rem; font-weight: 700; color: var(--faint); letter-spacing: .03em; line-height: 1.3; padding: 1rem .6rem .35rem .6rem;}
.st-key-tiroir .stButton button {width: 100%; justify-content: flex-start; height: 2.7rem; min-height: 0; padding: 0 .8rem; border-radius: 12px; border: 1px solid transparent; background: transparent; position: relative; transition: background-color .12s ease-out;}
.st-key-tiroir .stButton button > div, .st-key-tiroir .stButton button span[data-has-shortcut] {justify-content: flex-start !important; width: 100%;}
.st-key-tiroir .stButton button p {font-weight: 600; font-size: .95rem; color: var(--ink); text-align: left;}
.st-key-tiroir .stButton button [data-testid="stIconMaterial"] {color: var(--pi-t); font-size: 1.35rem;}
.st-key-tiroir .stButton button:hover {background: var(--pi-l);}
.st-key-tiroir .stButton button[kind="primary"], .st-key-tiroir .stButton [data-testid="stBaseButton-primary"] {background: var(--pi);}
.st-key-tiroir .stButton button[kind="primary"] [data-testid="stIconMaterial"], .st-key-tiroir .stButton button[kind="primary"] p {color: #FFFFFF !important;}
.st-key-tiroir .stButton button[kind="primary"]::before, .st-key-tiroir .stButton [data-testid="stBaseButton-primary"]::before {content: ""; position: absolute; left: 0; top: 22%; bottom: 22%; width: 4px; border-radius: 4px; background: var(--or);}
.st-key-nav_fermer .stButton button {width: auto !important; margin-left: auto; height: 2.3rem; padding: 0 .7rem; background: #FFFFFF; border: 1px solid var(--line-d);}
.st-key-nav_fermer .stButton button p {font-size: .85rem;}
@media (max-width: 1100px) {.chip {display: none;} .brand .lg-full {display: none;} .brand .lg-compact {display: block;}}
@media (max-width: 760px) {.st-key-barre [data-testid="stHorizontalBlock"] {overflow-x: auto; scrollbar-width: none;} .brand {padding: 0 .3rem;} .st-key-barre .stButton button {padding: 0 .6rem;} .st-key-barre .stButton button p {font-size: .82rem;}
  .st-key-barre [data-testid="stColumn"]:nth-child(n+3) button [data-testid="stIconMaterial"] {display: none;} .block-container {padding: .4rem .8rem 2rem .8rem !important;}
  [data-testid="stLayoutWrapper"]:has(> .st-key-barre) {padding: .3rem .7rem;}}

/* ============ Page d'accueil ============ */
.st-key-hero {position: relative; overflow: hidden; background: var(--pi-d); border: 0; box-shadow: 0 10px 30px rgba(15,76,92,.28); border-radius: 26px; padding: 2.2rem 2.6rem; margin: 1rem 0 1.2rem 0;}
.st-key-hero::before {content: none;}
.st-key-hero > * {position: relative; z-index: 1;}
.pill {display: inline-flex; align-items: center; gap: .5rem; background: #FFFFFF; border: 1px solid #FFFFFF; color: var(--ink); border-radius: 999px; padding: .32rem .9rem; font-size: .8rem; font-weight: 600;}
.pill svg {color: var(--pi-t);}
.hero-t {font-size: clamp(2rem, 3.4vw, 3.15rem); line-height: 1.08; font-weight: 800; letter-spacing: -.03em; color: #FFFFFF; margin: 1.1rem 0 .9rem 0;}
.st-key-hero .hero-p, .hero-p {color: #FFFFFF !important; font-weight: 500; font-size: 1.04rem; line-height: 1.65; max-width: 640px; margin: 0 0 1.3rem 0;}
.tags {margin-top: 1.1rem;}
.tags span {display: inline-flex; align-items: center; gap: .4rem; margin: 0 .5rem .5rem 0; padding: .3rem .8rem; border-radius: 999px; font-weight: 600; font-size: .8rem; background: rgba(255,255,255,.18); border: 1px solid rgba(255,255,255,.55); color: #FFFFFF; transition: background-color .12s ease-out;}
.tags span::before {content: ""; width: 6px; height: 6px; border-radius: 50%; background: var(--or);}
.tags span:hover {background: rgba(255,255,255,.30);}
.tags span::before {background: #E9C98C;}
.hero-r {background: transparent;}
.stats {display: grid; grid-template-columns: repeat(auto-fit,minmax(190px,1fr)); gap: .9rem; margin: 0 0 1.6rem 0;}
.stat {position: relative; background: #FFFFFF; border: 1px solid var(--line); border-radius: 16px; padding: 1rem 1.2rem; box-shadow: var(--ombre); transition: transform .15s ease-out, box-shadow .15s ease-out;}
.stat::before {content: ""; position: absolute; left: 1.2rem; top: 0; width: 34px; height: 3px; border-radius: 0 0 3px 3px; background: var(--or);}
.stat b {display: block; font-size: 1.9rem; font-weight: 800; letter-spacing: -.02em; color: var(--ink); line-height: 1.15; margin-top: .3rem;}
.stat span {color: var(--muted); font-size: .84rem;}
.eyebrow {color: var(--pi-t); font-size: .8rem; font-weight: 700; letter-spacing: .02em; margin-top: 1rem; display: flex; align-items: center; gap: .5rem;}
.eyebrow::before {content: ""; display: inline-block; width: 18px; height: 3px; border-radius: 3px; background: var(--or);}
.h2 {color: var(--ink); font-size: clamp(1.45rem, 2.2vw, 1.95rem); font-weight: 800; letter-spacing: -.025em; line-height: 1.15; margin: .25rem 0 1.1rem 0;}

/* cartes : étapes, fonctionnalités, panneaux */
.step, .nc, .panel, .kpi, .fc {transition: transform .18s ease-out, box-shadow .18s ease-out, border-color .18s ease-out;}
.step:hover, .nc:hover, .kpi:hover, .stat:hover, .panel:hover {transform: translateY(-4px); box-shadow: var(--ombre-h); border-color: var(--pi);}
.kpi:hover {border-color: var(--or);}
.step h3, .nc h3, .fc h3, .panel h3 {transition: color .2s ease-out;}
.step:hover h3, .nc:hover h3, [class*="st-key-fc_"]:hover .fc h3, .panel:hover h3 {color: var(--pi-t);}
.step {position: relative; background: #FFFFFF; border: 1px solid var(--line); border-radius: 18px; padding: 1.3rem 1.3rem 1.2rem 1.3rem; min-height: 190px; box-shadow: var(--ombre);}
[data-testid="stColumn"]:not(:last-child) .step:has(.n:not(:empty))::after {content: ""; position: absolute; top: 2.55rem; right: -1.15rem; width: 1.15rem; border-top: 2px dashed var(--pi); z-index: 0;}
.step .n {position: absolute; top: 1.1rem; right: 1.2rem; font-weight: 800; font-size: 1.05rem; color: var(--or-t); background: var(--or-xl); border-radius: 999px; min-width: 2rem; height: 2rem; display: flex; align-items: center; justify-content: center;}
.step .n:empty {display: none;}
.tile {width: 46px; height: 46px; border-radius: 14px; background: var(--pi); color: #FFFFFF; display: flex; align-items: center; justify-content: center; margin-bottom: 1rem; transition: transform .15s ease-out, background-color .15s ease-out;}
.step:hover .tile, .fc:hover .tile, .kpi:hover .kico {transform: scale(1.08); background: var(--or); color: var(--pi-t);}
.step h3, .nc h3, .fc h3 {font-weight: 700; color: var(--ink); font-size: 1.1rem; letter-spacing: -.01em; margin: 0 0 .35rem 0; padding: 0;}
.step p, .nc p, .fc p {color: var(--muted); font-size: .88rem; line-height: 1.55; margin: 0;}
[class*="st-key-fc_"] {background: #FFFFFF; border: 1px solid var(--line); border-radius: 18px; padding: 1.25rem 1.25rem .6rem 1.25rem; box-shadow: var(--ombre); transition: transform .18s ease-out, box-shadow .18s ease-out, border-color .18s ease-out; gap: .2rem !important;}
[class*="st-key-fc_"]:hover {transform: translateY(-4px); box-shadow: var(--ombre-h); border-color: var(--or);}
[class*="st-key-fc_"] .fc {min-height: 176px;}
[class*="st-key-fc_"] .fc p {margin-bottom: .6rem;}
[class*="st-key-fc_"] .stButton button {background: transparent !important; border: 0 !important; box-shadow: none !important; padding: .1rem 0 !important; min-height: 0; height: 2rem; animation: none !important; justify-content: flex-start;}
[class*="st-key-fc_"] .stButton button p {color: var(--pi-t) !important; font-weight: 700; font-size: .88rem;}
[class*="st-key-fc_"] .stButton button [data-testid="stIconMaterial"] {color: var(--or) !important; transition: transform .12s ease-out;}
[class*="st-key-fc_"] .stButton button:hover {transform: none;}
[class*="st-key-fc_"] .stButton button:hover p {color: var(--or-t) !important;}
[class*="st-key-fc_"] .stButton button:hover [data-testid="stIconMaterial"] {transform: translateX(4px);}
.nc {background: #FFFFFF; border: 1px solid var(--line); border-radius: 18px; overflow: hidden; box-shadow: var(--ombre); min-height: 260px;}
.nc .top {height: 104px; position: relative; display: flex; align-items: center; justify-content: center; color: rgba(15,76,92,.30);}
.nc .top .b {position: absolute; top: .85rem; left: .85rem; background: #FFFFFF; color: var(--ink); border-radius: 999px; padding: .26rem .75rem; font-weight: 700; font-size: .84rem; display: inline-flex; gap: .4rem; align-items: center; box-shadow: 0 1px 4px rgba(18,38,43,.10);}
.nc .top .b svg {color: var(--pi-t);}
.nc .top .a {position: absolute; top: .85rem; right: .85rem; border-radius: 999px; padding: .2rem .65rem; font-weight: 700; font-size: .72rem;}
.a.on {background: var(--pi-d); color: #FFFFFF;}
.a.off {background: #FFFFFF; color: var(--muted); border: 1px solid var(--line);}
.nc .body {padding: 1rem 1.2rem 1.2rem 1.2rem;}
.panel {background: #FFFFFF; border: 1px solid var(--line); border-radius: 20px; padding: 1.6rem 1.8rem; min-height: 120px; box-shadow: var(--ombre);}
.panel.g {background: var(--pi-xl); border-color: var(--pi-l);}
.panel h3 {color: var(--ink); font-weight: 800; letter-spacing: -.02em; font-size: 1.25rem; margin: .4rem 0 1rem 0; padding: 0;}
.panel.g h3 {font-size: 1.1rem;}
.panel p {color: var(--muted);}
.li {display: flex; gap: .7rem; align-items: flex-start; color: var(--ink); font-size: .93rem; margin-bottom: .7rem; line-height: 1.5;}
.li svg {flex: none; margin-top: 2px;}
.ok svg {color: var(--ok);}
.no svg {color: var(--or);}
.kpi {display: flex; gap: .9rem; align-items: center; background: #FFFFFF; border: 1px solid var(--line); border-radius: 16px; padding: .95rem 1.15rem; box-shadow: var(--ombre); position: relative; overflow: hidden;}
.kpi::before {content: ""; position: absolute; left: 0; top: 24%; bottom: 24%; width: 3px; border-radius: 0 3px 3px 0; background: var(--or);}
.kpi .kico {width: 44px; height: 44px; flex: none; border-radius: 13px; background: var(--pi); color: #FFFFFF; display: flex; align-items: center; justify-content: center; transition: transform .15s ease-out, background-color .15s ease-out;}
.kpi span {display: block; color: var(--muted); font-size: .78rem; font-weight: 600; line-height: 1.3;}
.kpi b {display: block; color: var(--ink); font-size: 1.5rem; font-weight: 800; letter-spacing: -.02em; line-height: 1.2; font-variant-numeric: tabular-nums; margin: .05rem 0;}
.kpi em {display: inline-flex; align-items: center; gap: .35rem; font-style: normal; font-size: .72rem; font-weight: 700; line-height: 1.2; color: var(--muted);}
.kpi em::before {content: ""; width: 7px; height: 7px; border-radius: 50%; background: var(--line-d);}
.kpi[data-st="ok"] em {color: var(--ok);} .kpi[data-st="ok"] em::before {background: var(--ok);}
.kpi[data-st="warn"] em {color: var(--or-t);} .kpi[data-st="warn"] em::before {background: var(--or);}
.kpi[data-st="bad"] em {color: #8C2F2D;} .kpi[data-st="bad"] em::before {background: var(--rouge);}
.kpi[data-st="ok"]::before {background: var(--ok);} .kpi[data-st="bad"]::before {background: var(--rouge);}
.btn {display: inline-block; background: var(--or); color: #0A2A33 !important; padding: .7rem 1.4rem; border-radius: 12px; text-decoration: none; font-weight: 700; transition: background-color .12s ease-out;}
.btn:hover {background: var(--or-h); transform: translateY(-1px); box-shadow: 0 8px 20px rgba(214,168,92,.30);}
.pied {position: relative; background: #FFFFFF; border: 1px solid var(--line); border-top: 4px solid var(--pi); border-radius: 18px; padding: 1.3rem 1.6rem 1rem 1.6rem; margin: 2.4rem 0 .8rem 0; box-shadow: var(--ombre); color: var(--muted); font-size: .84rem;}
.pied-g {display: grid; grid-template-columns: minmax(220px, 1.5fr) repeat(3, minmax(130px, 1fr)); gap: 1.4rem 2rem; align-items: start;}
.pied-g svg {display: block; overflow: visible;}
.pied-g p {margin: .55rem 0 0 0; line-height: 1.55; color: var(--muted); font-size: .82rem;}
.pied h5 {margin: 0 0 .55rem 0; padding: 0; font-size: .74rem; font-weight: 800; letter-spacing: .04em; text-transform: uppercase; color: var(--ink);}
.pied h5::after {content: ""; display: block; width: 22px; height: 3px; border-radius: 3px; background: var(--or); margin-top: .35rem;}
.pied a {display: block; width: fit-content; color: var(--muted) !important; text-decoration: none; padding: .16rem 0; font-weight: 600; font-size: .84rem; transition: color .15s ease-out, transform .15s ease-out;}
.pied a:hover {color: var(--or-t) !important; transform: translateX(3px);}
.pied .ref {display: inline-block; margin: 0 .35rem .35rem 0; padding: .18rem .65rem; border-radius: 999px; background: var(--pi-xl); border: 1px solid var(--pi-l); color: var(--ink); font-weight: 700; font-size: .76rem;}
.pied-b {margin-top: 1.1rem; padding-top: .8rem; border-top: 1px solid var(--line); color: var(--faint); font-size: .78rem; line-height: 1.5;}
@media (max-width: 900px) {.pied-g {grid-template-columns: 1fr 1fr;}}
@media (max-width: 560px) {.pied-g {grid-template-columns: 1fr;} .pied {padding: 1.1rem 1.1rem .9rem 1.1rem;}}

.st-key-contact_carte {background: #FFFFFF; border: 1px solid var(--line); border-radius: 20px; padding: 1.6rem 1.8rem 1.8rem 1.8rem; box-shadow: var(--ombre); gap: .4rem !important;}
.ct-h {font-weight: 800; letter-spacing: -.02em; font-size: 1.3rem; color: var(--ink); margin: 0 0 .4rem 0; padding: 0;}
.ct-l {margin: 1rem 0 .1rem 0; font-size: .8rem; color: var(--faint); font-weight: 700;}
.ct-a {font-size: 1.3rem; font-weight: 800; letter-spacing: -.01em; margin: 0 0 .8rem 0;}
/* bandeau d'en-tête de page (compact) */
.bd {position: relative; overflow: hidden; display: flex; align-items: center; justify-content: space-between; gap: 1.5rem; background: #FFFFFF; border: 1px solid var(--line); border-radius: 20px; border-top: 5px solid var(--pi); padding: 1.2rem 1.7rem; margin: 1rem 0 1.2rem 0; box-shadow: var(--ombre);}
.bd::before {content: ""; position: absolute; left: 0; top: 20%; bottom: 20%; width: 4px; border-radius: 0 4px 4px 0; background: var(--or);}
.bd.inv {flex-direction: row;}
.bd-t {flex: 1 1 380px;}
.bd-h {font-size: clamp(1.55rem, 2.6vw, 2.15rem); font-weight: 800; letter-spacing: -.03em; line-height: 1.12; color: var(--ink); margin: .25rem 0 .45rem 0;}
.bd-s {color: var(--muted); font-size: 1rem; line-height: 1.55; max-width: 680px;}
.bd-m {flex: none; line-height: 0; background: var(--pi); border-radius: 18px; padding: .6rem;}
.bd-m svg {width: 104px; height: 94px;}
@media (max-width: 760px) {.bd-m {display: none;}}

/* ============ Tableaux HTML ============ */
.tw {background: #FFFFFF; border: 1px solid var(--line); border-radius: 16px; overflow: hidden; box-shadow: var(--ombre); margin: .4rem 0 .8rem 0;}
.tw-scroll {max-height: 640px; overflow: auto;}
.tw table {width: 100%; border-collapse: collapse; table-layout: auto;}
.tw thead th {position: sticky; top: 0; z-index: 2; background: var(--pi-t); color: #FFFFFF; text-align: left; font-size: .78rem; font-weight: 700; letter-spacing: .02em; padding: .75rem 1rem; white-space: nowrap; border-bottom: 3px solid var(--or);}
.tw thead th.num, .tw td.num {text-align: right;}
.tw td.num {white-space: nowrap; font-variant-numeric: tabular-nums;}
.tw tbody td {padding: .68rem 1rem; font-size: .9rem; line-height: 1.5; color: var(--ink); vertical-align: top; border-bottom: 1px solid #E9EDED; white-space: normal; overflow-wrap: break-word;}
.tw tbody tr {transition: background-color .1s ease-out;}
.tw tbody tr:nth-child(even) {background: #F1F6F7;}
.tw tbody tr:hover {background: var(--pi-xl); box-shadow: inset 3px 0 0 var(--or);}
.tw td.c1 {font-weight: 700; color: var(--ink); white-space: nowrap;}
.tw td.nw {white-space: nowrap;}
.tw .pill2 {display: inline-block; padding: .14rem .7rem; border-radius: 999px; font-size: .78rem; font-weight: 700; background: var(--pi-l); color: var(--ink); white-space: nowrap;}
.tw .pill2.x {background: #EEF2F2; color: var(--muted);}
.tw-scroll::-webkit-scrollbar {width: 9px; height: 9px;}
.tw-scroll::-webkit-scrollbar-thumb {background: var(--line-d); border-radius: 99px;}
.tw-scroll::-webkit-scrollbar-thumb:hover {background: var(--pi-d);}

/* ============ Éléments de lecture ============ */
.pipe {display: flex; flex-wrap: wrap; align-items: center; gap: 0; margin: .4rem 0 1rem 0;}
.pipe span {position: relative; background: var(--pi-l); color: var(--ink); border-radius: 999px; padding: .32rem .95rem; font-size: .82rem; font-weight: 600; margin: .2rem 0;}
.pipe span:not(:last-child) {margin-right: 1.6rem;}
.pipe span:not(:last-child)::after {content: ""; position: absolute; left: 100%; top: 50%; width: 1.6rem; height: 2px; background: var(--pi); transform-origin: left center; animation: growX .6s cubic-bezier(.16,1,.3,1) both;}
.pipe span:nth-child(2)::after {animation-delay: .12s;} .pipe span:nth-child(3)::after {animation-delay: .24s;}
.pipe.pend span {background: #FFFFFF; border: 1px solid var(--line-d); color: var(--muted);}
.pipe.pend span:not(:last-child)::after {background: var(--line-d);}
.pipe.pend span:first-child {border-color: var(--or); color: var(--or-t);}
.score {font-weight: 800; letter-spacing: -.03em; font-size: 3.6rem; color: var(--ink); line-height: 1;}
.score span {font-size: 1.5rem; color: var(--faint); margin-left: .2rem;}
.bar {height: 10px; background: var(--pi-l); border-radius: 999px; overflow: hidden; margin: .8rem 0;}
.bar i {display: block; height: 100%; border-radius: 999px;}
.donut {display: flex; flex-wrap: wrap; align-items: center; gap: 1.2rem;}
.legs {flex: 1 1 140px;}
.leg {display: flex; align-items: center; gap: .55rem; font-size: .9rem; color: var(--ink); padding: .22rem 0;}
.leg b {margin-left: auto; color: var(--ink);}
.dot {width: 9px; height: 9px; border-radius: 50%; display: inline-block;}
.def {font-size: .83rem; color: var(--muted); margin: .3rem 0;}
.badge {display: inline-block; padding: .15rem .75rem; border-radius: 999px; font-weight: 700; font-size: .8rem;}
.bv {background: var(--ok-l); color: #1B5E20;}
.bo {background: var(--or-l); color: #6B4B12;}
.br {background: #F3DAD9; color: #8C2F2D;}
.titre2 {font-weight: 800; letter-spacing: -.02em; font-size: 1.3rem; color: var(--ink); margin: 1.6rem 0 .6rem 0; padding-left: .7rem; border-left: 4px solid var(--or); line-height: 1.2;}
.hh {font-size: .76rem; letter-spacing: .03em; color: var(--faint); font-weight: 700;}
.note {background: var(--or-xl); border: 1px solid #E6CF9F; color: #6B4B12; border-radius: 12px; padding: .7rem 1rem; font-size: .85rem; margin: .6rem 0;}

/* ============ Boutons, champs, alertes ============ */
:where(.stButton) button, :where(.stDownloadButton) button, :where(.stLinkButton) a, a[data-testid^="stBaseLinkButton"] {border-radius: 12px; font-weight: 600; transition: background-color .12s ease-out, border-color .12s ease-out, box-shadow .12s ease-out, transform .12s ease-out;}
:where(.stButton) button p, :where(.stDownloadButton) button p, :where(.stLinkButton) a p {font-weight: 600;}
:where(.stButton) button[kind="secondary"], :where(.stButton) [data-testid="stBaseButton-secondary"], :where(.stDownloadButton) button, a[data-testid="stBaseLinkButton-secondary"] {background: #FFFFFF; color: var(--ink); border: 1px solid var(--line-d);}
:where(.stButton) button[kind="secondary"]:hover, :where(.stButton) [data-testid="stBaseButton-secondary"]:hover, :where(.stDownloadButton) button:hover, a[data-testid="stBaseLinkButton-secondary"]:hover {background: var(--pi-xl); border-color: var(--pi-d); color: var(--ink); transform: translateY(-1px); box-shadow: 0 6px 16px rgba(18,38,43,.08);}
:where(.stDownloadButton) button {background: var(--pi-xl); border-color: var(--pi-d);}
:where(.stButton) button p, :where(.stDownloadButton) button p, a[data-testid^="stBaseLinkButton"] p {color: var(--ink);}
:where(.stButton) button[kind="primary"], :where(.stButton) [data-testid="stBaseButton-primary"], a[data-testid="stBaseLinkButton-primary"] {background: var(--or); border: 1px solid var(--or); color: #0A2A33;}
:where(.stButton) button[kind="primary"] p, :where(.stButton) [data-testid="stBaseButton-primary"] p, a[data-testid="stBaseLinkButton-primary"] p, :where(.stButton) button[kind="primary"] [data-testid="stIconMaterial"] {color: #0A2A33 !important;}
:where(.stButton) button[kind="primary"]:hover, :where(.stButton) [data-testid="stBaseButton-primary"]:hover, a[data-testid="stBaseLinkButton-primary"]:hover {background: var(--or-h); border-color: var(--or-h); transform: translateY(-1px); box-shadow: 0 8px 20px rgba(214,168,92,.30);}
:where(.stButton) button:active, :where(.stDownloadButton) button:active {transform: scale(.98); box-shadow: none !important;}
:where(.stButton) button:disabled, :where(.stDownloadButton) button:disabled {background: #E7ECEC !important; border-color: var(--line) !important; color: #9AA8AB !important; cursor: not-allowed; transform: none !important; box-shadow: none !important;}
:where(.stButton) button:disabled p, :where(.stDownloadButton) button:disabled p {color: #9AA8AB !important;}
[data-testid="stFileUploaderDropzone"] {background: #FFFFFF; border: 1.5px dashed var(--pi-d); border-radius: 16px; transition: background-color .12s ease-out, border-color .12s ease-out;}
[data-testid="stFileUploaderDropzone"]:hover {background: var(--pi-xl); border-color: var(--or);}
[data-baseweb="input"], [data-baseweb="textarea"], [data-baseweb="select"] > div, [data-testid="stTextInput"] input, [data-testid="stNumberInput"] input {background: #FFFFFF !important; border-radius: 12px !important; border-color: var(--line-d) !important; color: var(--ink);}
[data-testid="stTextInput"] input:focus, [data-testid="stNumberInput"] input:focus {box-shadow: 0 0 0 3px rgba(15,76,92,.45) !important; border-color: var(--pi-d) !important;}
[data-testid="stAlert"] {border-radius: 14px; background: #FFFFFF !important; border: 1px solid var(--line); border-left: 5px solid var(--pi-d); box-shadow: var(--ombre); animation: notifIn .4s cubic-bezier(.16,1,.3,1) both;}
[data-testid="stAlert"] > div, [data-testid="stAlertContainer"] {background: transparent !important; color: var(--ink) !important;}
[data-testid="stAlert"] p {color: var(--ink);}
[data-testid="stAlert"]:has([data-testid="stAlertContentInfo"]) {background: #F1F6F7 !important; border-left-color: var(--pi);}
[data-testid="stAlert"]:has([data-testid="stAlertContentWarning"]) {background: var(--or-xl) !important; border-color: #E6CF9F; border-left-color: var(--or);}
[data-testid="stAlert"]:has([data-testid="stAlertContentError"]) {background: #FBEEED !important; border-color: #EBC4C2; border-left-color: var(--rouge);}
[data-testid="stAlert"]:has([data-testid="stAlertContentSuccess"]) {background: var(--ok-xl) !important; border-color: var(--ok-l); border-left-color: var(--ok);}
[data-testid="stExpander"] {border: 1px solid var(--line) !important; border-radius: 14px !important; background: #FFFFFF; box-shadow: var(--ombre);}
[data-testid="stExpander"] summary {font-weight: 600; color: var(--ink);}
[data-testid="stExpander"] summary:hover {color: var(--or-t);}
[data-testid="stDataFrame"] {border-radius: 14px; overflow: hidden; border: 1px solid var(--line);}
[data-testid="stSpinner"] {position: fixed !important; top: 74px; left: 50%; transform: translateX(-50%); z-index: 9999; background: #FFFFFF; color: var(--ink); border: 1px solid var(--line); border-left: 4px solid var(--or); border-radius: 999px; padding: .45rem 1.1rem; box-shadow: var(--ombre-h); width: auto !important; max-width: 90vw;}
[data-testid="stSpinner"] * {color: var(--ink) !important;}
[data-testid="stStatusWidget"] {background: #FFFFFF; border-radius: 999px; padding: .2rem .8rem; box-shadow: var(--ombre);}
[data-stale="true"], .stApp [data-stale="true"] {opacity: 1 !important; filter: none !important; transition: none !important;}
input[type="checkbox"], input[type="radio"] {accent-color: var(--or);}

/* ============ Normes sélectionnées (liste « Normes à appliquer » et filtres) : petites cartes claires ============ */
[data-testid="stMultiSelect"] [data-baseweb="select"] > div {padding: .25rem .35rem; min-height: 3rem;}
span[data-baseweb="tag"], [data-testid="stMultiSelect"] [data-tag] {background: var(--pi-xl) !important; color: var(--ink) !important; border: 1px solid var(--pi-l) !important; border-radius: 10px !important;
  padding: .28rem .6rem .28rem .55rem !important; margin: .18rem .22rem !important; font-weight: 600; font-size: .85rem; gap: .35rem; display: inline-flex; align-items: center; box-shadow: none !important;
  transition: background-color .12s ease-out, border-color .12s ease-out, box-shadow .12s ease-out;}
span[data-baseweb="tag"]::before, [data-testid="stMultiSelect"] [data-tag]::before {content: ""; flex: none; width: 6px; height: 6px; border-radius: 50%; background: var(--or);}
span[data-baseweb="tag"]:hover, [data-testid="stMultiSelect"] [data-tag]:hover {background: #FFFFFF !important; border-color: var(--pi) !important; box-shadow: 0 4px 12px rgba(18,38,43,.10) !important;}
span[data-baseweb="tag"] *, [data-testid="stMultiSelect"] [data-tag] span {color: var(--ink) !important;}
span[data-baseweb="tag"] svg, [data-testid="stMultiSelect"] [data-tag] svg {color: var(--faint) !important; fill: var(--faint) !important;}
span[data-baseweb="tag"] svg:hover, [data-testid="stMultiSelect"] [data-tag] button:hover svg {color: var(--or-t) !important; fill: var(--or-t) !important;}
[data-testid="stMultiSelect"] [data-tag] button {background: transparent !important; border: 0 !important; box-shadow: none !important; padding: 0 !important; min-height: 0 !important;}

/* ============ Sous-onglets internes (référentiels, calculateurs, consolidation, états) ============ */
[role="tablist"], [data-baseweb="tab-list"] {gap: .3rem; background: transparent; border-bottom: 1px solid var(--line) !important; padding: 0 0 .35rem 0; margin: .6rem 0 .8rem 0; flex-wrap: wrap; box-shadow: none;}
[role="tab"], [data-baseweb="tab"] {border-radius: 10px; padding: .45rem 1rem; height: auto; background: transparent; position: relative; transition: background-color .12s ease-out;}
[role="tab"]:hover, [data-baseweb="tab"]:hover {background: var(--pi-xl);}
[role="tab"] p, [data-baseweb="tab"] p {font-weight: 600; color: var(--muted) !important; font-size: .93rem;}
[role="tab"][aria-selected="true"], [data-baseweb="tab"][aria-selected="true"] {background: var(--pi-l);}
[role="tab"][aria-selected="true"] p, [data-baseweb="tab"][aria-selected="true"] p {color: var(--ink) !important;}
[role="tab"][aria-selected="true"]::after, [data-baseweb="tab"][aria-selected="true"]::after {content: ""; position: absolute; left: 18%; right: 18%; bottom: 2px; height: 3px; border-radius: 3px; background: var(--or);}
.react-aria-SelectionIndicator, [data-baseweb="tab-highlight"], [data-baseweb="tab-border"] {display: none !important;}
/* ============ Photographies : bandeaux de page ============ */
.bd-ph {flex: none; width: clamp(220px, 28vw, 340px); height: 132px; border-radius: 16px; overflow: hidden; line-height: 0; box-shadow: var(--ombre-h); border: 3px solid #FFFFFF; outline: 1px solid var(--line);}
.bd-ph img {display: block; width: 100%; height: 100%; object-fit: cover; object-position: center; transition: transform .5s ease-out;}
.bd:hover .bd-ph img {transform: scale(1.04);}
@media (max-width: 760px) {.bd {flex-wrap: wrap;} .bd-ph {width: 100%; height: 120px;}}

/* ============ Carrousel d'accueil (composant isolé : aucun rechargement de la page) ============ */
/* Composants HTML de hauteur 0 (script d'interface) : sortis du flux, sinon chacun ajoute un intervalle de 1 rem au-dessus du contenu. */
.st-key-rvhote, [data-testid="stLayoutWrapper"]:has(> .st-key-rvhote) {position: absolute !important; width: 0 !important; height: 0 !important; margin: 0 !important; padding: 0 !important; overflow: hidden !important; border: 0 !important;}
.st-key-carrousel {margin: -.2rem 0 -.4rem 0;}
.st-key-carrousel iframe {display: block; width: 100%; border: 0; border-radius: 24px; box-shadow: 0 10px 30px rgba(18,38,43,.18);}

/* ============ Bandeau défilant d'indicateurs ============ */
.tk {display: flex; align-items: stretch; background: #FFFFFF; border: 1px solid var(--line); border-radius: 16px; overflow: hidden; box-shadow: var(--ombre); margin: .2rem 0 .35rem 0;}
.tk-tag {flex: none; display: flex; flex-direction: column; justify-content: center; gap: .1rem; padding: .5rem 1rem; background: var(--pi-t); color: #FFFFFF; font-weight: 800; font-size: .78rem; line-height: 1.25; border-right: 4px solid var(--or); max-width: 190px;}
.tk-tag small {font-weight: 500; font-size: .68rem; opacity: .95;}
.tk-view {position: relative; flex: 1 1 auto; min-width: 0; overflow: hidden; -webkit-mask-image: linear-gradient(90deg, transparent 0, #000 28px, #000 calc(100% - 28px), transparent 100%); mask-image: linear-gradient(90deg, transparent 0, #000 28px, #000 calc(100% - 28px), transparent 100%);}
.tk-track {display: flex; width: max-content; animation: tkScroll 80s linear infinite; will-change: transform;}
.tk-view:hover .tk-track {animation-play-state: paused;}
@keyframes tkScroll {from {transform: translateX(0);} to {transform: translateX(-50%);}}
.ti {display: flex; align-items: center; gap: .6rem; padding: .5rem 1.25rem; border-right: 1px solid var(--line); white-space: nowrap;}
.ti-l {color: var(--muted); font-size: .74rem; font-weight: 600;}
.ti-v {color: var(--ink); font-weight: 800; font-size: .96rem; font-variant-numeric: tabular-nums;}
.ti-d {font-size: .78rem; font-weight: 700; font-variant-numeric: tabular-nums;}
.ti-d.up {color: var(--ok);} .ti-d.dn {color: #8C2F2D;} .ti-d.eq {color: var(--muted);}
.ti svg {display: block; width: 64px; height: 24px; overflow: visible;}
.ti .demo {font-size: .6rem; font-weight: 800; letter-spacing: .04em; background: var(--or-xl); color: var(--or-t); border: 1px dashed #E6CF9F; border-radius: 6px; padding: .05rem .35rem;}
.tk-note {color: var(--faint); font-size: .74rem; margin: 0 0 1.1rem .2rem;}
@media (max-width: 760px) {.tk-tag small {display: none;} .tk-tag {max-width: 110px; padding: .4rem .6rem;}}
@media (prefers-reduced-motion: reduce) {.tk-view {overflow-x: auto;} .tk-track {animation: none !important;}}

/* ============ Sélecteur de langue (en-tête) ============ */
.st-key-langue_ui {min-width: 9.6rem;}
.st-key-langue_ui [data-baseweb="select"] > div {min-height: 2.5rem !important; border-radius: 12px !important; background: #FFFFFF !important; border: 1px solid var(--pi) !important; font-weight: 600;}
.st-key-langue_ui [data-baseweb="select"] > div:hover {border-color: var(--pi-d) !important; background: var(--pi-xl) !important;}
.st-key-langue_ui [data-testid="stSelectbox"] label {display: none;}
.st-key-barre [data-testid="stColumn"]:nth-last-child(2) {margin-left: auto;}
.st-key-barre [data-testid="stColumn"]:last-child {margin-left: 0;}

/* ============ Correctif du menu ☰ : espacement vertical du premier bouton de chaque groupe ============
   Cause : le titre de groupe (.tiroir-g) était collé au premier bouton, et le bouton agrandi (survol, focus, clic) recouvrait le texte du titre ;
   le premier bouton du menu, au contact du haut du tiroir défilant (overflow-y: auto), pouvait aussi être rogné.
   Correctif : plus de marge sous chaque titre, marge haute du tiroir, titre toujours au-dessus des boutons ; l'animation d'agrandissement est conservée. */
.st-key-tiroir {padding-top: 1.35rem !important; gap: .45rem !important; overflow-x: hidden;}
.st-key-tiroir [data-testid="stElementContainer"] {overflow: visible;}
.st-key-tiroir [data-testid="stElementContainer"]:has(.tiroir-g) {position: relative; z-index: 3; margin-bottom: .2rem;}
.st-key-tiroir [data-testid="stElementContainer"]:has(.tiroir-g) + [data-testid="stElementContainer"] {margin-top: .55rem;}
.st-key-tiroir [data-testid="stElementContainer"]:has(.stButton) {position: relative; z-index: 1;}
.st-key-tiroir .stButton {padding: 2px 0;}
.st-key-tiroir .stButton button {transform-origin: center center;}
.tiroir-g {padding: 1rem .6rem .55rem .6rem !important; margin: 0 !important; position: relative; z-index: 3;}
.st-key-tiroir [data-testid="stHorizontalBlock"] {margin-bottom: .35rem;}
@media (max-height: 640px) {.st-key-tiroir {padding-top: .9rem !important;} .tiroir-g {padding-top: .7rem !important;}}
/* ============ Sélecteur de langue : emplacement réservé, jamais rogné ============ */
.st-key-barre [data-testid="stColumn"]:last-child {flex: 0 0 9.6rem !important; width: 9.6rem !important; min-width: 9.6rem !important; margin-left: 0;}
.st-key-langue_ui, .st-key-langue_ui [data-testid="stSelectbox"] {min-width: 100%; width: 100%;}
.st-key-langue_ui [data-baseweb="select"] > div {padding-left: .35rem; box-shadow: none !important;}
@media (max-width: 1500px) {.chip {display: none;}}
@media (max-width: 1280px) {.st-key-barre .stButton button {padding: 0 .65rem;} .st-key-barre .stButton button p {font-size: .86rem;} .brand .lg-full {display: none;} .brand .lg-compact {display: block;}}
@media (max-width: 760px) {.st-key-barre [data-testid="stColumn"]:last-child {flex-basis: 8.4rem !important; width: 8.4rem !important; min-width: 8.4rem !important;}}

/* ============ Bandeau défilant des services MaroIFRS (remplace les indices) ============ */
.sv-i {display: flex; align-items: center; gap: .7rem; flex: none; padding: .62rem 1.5rem .62rem 1.1rem; border-right: 1px solid var(--line); white-space: nowrap;}
.sv-ic {flex: none; display: grid; place-items: center; width: 36px; height: 36px; border-radius: 10px; background: var(--pi-xl); color: var(--pi-t); transition: background-color .2s ease-out, color .2s ease-out;}
.sv-i:hover .sv-ic {background: var(--or); color: var(--pi-t);}
.sv-t {display: block; font-weight: 700; font-size: .86rem; color: var(--ink); line-height: 1.25;}
.sv-d {display: block; font-size: .74rem; color: var(--muted); line-height: 1.3;}
.tk-track.sv {animation-duration: 70s;}

/* ============ Transitions entre pages et apparitions au défilement (niveau « site institutionnel ») ============
   Les éléments ne sont masqués que si le script (reveal_html) a démarré : s'il échoue, tout reste visible. Seules l'opacité et la transformation sont animées
   (calculées par la carte graphique, aucun recalcul de mise en page). Courbe « expo-out » : départ vif, arrivée douce. */
@keyframes pageIn {from {opacity: 0; transform: translateX(var(--pgx, 26px));} to {opacity: 1; transform: none;}}
html[data-maro-dir="back"] {--pgx: -26px;}
[class*="st-key-page_"] {animation: pageIn .45s cubic-bezier(.16,1,.3,1) both;}
@keyframes popIn {0% {opacity: 0; transform: scale(.72);} 100% {opacity: 1; transform: none;}}
html.rv-on .rv-t {transition: opacity .55s cubic-bezier(.16,1,.3,1), transform .55s cubic-bezier(.16,1,.3,1); transition-delay: var(--rvd, 0ms); will-change: opacity, transform;}
html.rv-on .rv-t:not(.rv-in) {opacity: 0; transform: translateX(-28px);}                       /* titres, textes, blocs : depuis la gauche */
html.rv-on .rv-t.rv-r:not(.rv-in) {transform: translateX(28px);}                                /* cartes et blocs alternés : depuis la droite */
html.rv-on .rv-t:not(.rv-in):is(.tw, .tk, [data-testid="stDataFrame"], [data-testid="stVegaLiteChart"], [data-testid="stArrowVegaLiteChart"], [data-testid="stPlotlyChart"]) {transform: none;}   /* tableaux et graphiques : fondu léger */
html.rv-on .rv-t.rv-in {opacity: 1; transform: none;}
html.rv-on .rv-t:is(.stat, .step, .nc, .panel, .kpi, .fc, .tw, .bd, .note) {animation: none;}
html.rv-on .rv-t.bn:not(.rv-in) {opacity: 1; transform: none;}
/* après l'apparition : transitions courtes (survol réactif) */
html.rv-on .rv-t.rv-done {transition: transform .22s ease-out, box-shadow .22s ease-out, border-color .22s ease-out, opacity .22s ease-out; transition-delay: 0ms; will-change: auto;}
html.rv-on .rv-t.rv-in:is(.stat, .step, .nc, .fc, .kpi, .panel):hover {transform: translateY(-4px); box-shadow: 0 14px 30px rgba(18,38,43,.13);}
/* titres de section : filet orange qui se trace */
html.rv-on .rv-t.h2::after {content: ""; display: block; height: 4px; width: 0; border-radius: 4px; background: var(--or); margin-top: .55rem; transition: width .7s cubic-bezier(.16,1,.3,1) .3s;}
html.rv-on .rv-t.h2.rv-in::after {width: 56px;}
/* icônes des cartes : petit effet « pop » à l'apparition, rotation légère au survol */
html.rv-on .rv-in:is(.nc, .step, .fc, .stat) :is(.ico, .kico, .sv-ico, svg) {animation: popIn .7s cubic-bezier(.34,1.56,.64,1) .3s both;}
html.rv-on .rv-done:is(.nc, .step, .fc, .stat, .kpi):hover :is(.ico, .kico, .tile, svg) {transform: scale(1.08); transition: transform .2s ease-out;}
.stApp .stButton button {transition: transform .15s ease-out, box-shadow .15s ease-out, background-color .15s ease-out, border-color .15s ease-out;}
.stApp [data-testid="stMain"] .stButton button:hover {transform: translateY(-2px);}
.stApp [data-testid="stMain"] .stButton button[kind="primary"]:hover {box-shadow: 0 8px 20px rgba(214,168,92,.28) !important;}
@media (prefers-reduced-motion: reduce) {html.rv-on .rv-t, html.rv-on .rv-t:not(.rv-in) {opacity: 1 !important; transform: none !important; transition: none !important;}}

/* ============ Personnalité des pages : même charte, accent et traitement propres au rôle de la page ============
   Conversion = action (orange) · Résultats = synthèse (vert) · Tableau de bord = indicateurs · Contrôle fiscal = alertes · Consolidation = structure. */
.st-key-page_transformation {--pg: var(--or);} .st-key-page_fiscal {--pg: var(--or);} .st-key-page_resultats {--pg: var(--pi-d);} .st-key-page_dashboard {--pg: var(--pi);} .st-key-page_conso {--pg: var(--pi-t);}
[class*="st-key-page_"] .bd {border-top-color: var(--pg, var(--pi));}
.st-key-page_dashboard .kpi {padding: 1.1rem 1.25rem; border-radius: 18px; align-items: flex-start;}
.st-key-page_dashboard .kpi b {font-size: 1.32rem; white-space: nowrap;}
.st-key-page_dashboard [data-testid="stVegaLiteChart"], .st-key-page_dashboard [data-testid="stArrowVegaLiteChart"] {background: #FFFFFF; border: 1px solid var(--line); border-radius: 16px; padding: .8rem .9rem; box-shadow: var(--ombre);}
.st-key-page_resultats .tw thead th {background: var(--pi-dd);}
.st-key-page_fiscal [data-testid="stAlert"] {border-left-width: 6px;}
.st-key-page_conso [data-testid="stTabs"] [role="tablist"] {border-bottom-color: var(--pi-l);}
.st-key-page_conso .tw thead th {background: var(--pi-d);}
/* débordement horizontal : un bloc qui arrive de la droite ne crée jamais de défilement horizontal */
[data-testid="stMainBlockContainer"] {overflow-x: clip;}

/* ============ Navigation au clavier : boutons relais invisibles, bascule immédiate, indicateur de position, barre de progression ============ */
.st-key-kbnav {position: fixed !important; left: -10000px !important; top: 0 !important; width: 1px !important; height: 1px !important; overflow: hidden !important; opacity: 0; pointer-events: none;}
[data-testid="stLayoutWrapper"]:has(> .st-key-kbnav) {position: absolute !important; height: 0 !important; width: 0 !important; overflow: hidden !important; margin: 0 !important; padding: 0 !important;}
#maro-toast {position: fixed; top: 4.6rem; left: 50%; z-index: 1000; transform: translate(-50%, -10px); opacity: 0; pointer-events: none; display: flex; align-items: center; gap: .7rem; background: var(--pi-t); color: #FFFFFF; border-left: 4px solid var(--or); border-radius: 12px; padding: .5rem 1rem; font-weight: 700; font-size: .9rem; box-shadow: 0 10px 28px rgba(18,38,43,.28); transition: opacity .18s ease-out, transform .18s ease-out;}
#maro-toast.on {opacity: 1; transform: translate(-50%, 0);}
#maro-toast small {font-weight: 600; opacity: .9; font-size: .74rem;}
#maro-prog {position: fixed; top: 0; left: 0; right: 0; height: 3px; z-index: 1001; background: var(--or); transform: scaleX(0); transform-origin: left center; pointer-events: none;}
@media (prefers-reduced-motion: reduce) {#maro-toast {transition: none;}}
.st-key-barre[data-maro-pend] .stButton button[kind="primary"] {background: transparent; border-color: transparent;}
.st-key-barre[data-maro-pend] .stButton button[kind="primary"]::after {display: none;}
.st-key-barre[data-maro-pend] .stButton button[kind="primary"] p, .st-key-barre[data-maro-pend] .stButton button[kind="primary"] [data-testid="stIconMaterial"] {color: var(--muted) !important;}
.st-key-barre[data-maro-pend="accueil"] .st-key-nav_accueil button {background: var(--pi) !important; border-color: var(--pi) !important;}
.st-key-barre[data-maro-pend="accueil"] .st-key-nav_accueil button p, .st-key-barre[data-maro-pend="accueil"] .st-key-nav_accueil button [data-testid="stIconMaterial"] {color: #FFFFFF !important;}
.st-key-barre[data-maro-pend="accueil"] .st-key-nav_accueil button::after {content: ""; position: absolute; left: 22%; right: 22%; bottom: 3px; height: 3px; border-radius: 3px; background: var(--or);}
.st-key-barre[data-maro-pend="transformation"] .st-key-nav_transformation button {background: var(--pi) !important; border-color: var(--pi) !important;}
.st-key-barre[data-maro-pend="transformation"] .st-key-nav_transformation button p, .st-key-barre[data-maro-pend="transformation"] .st-key-nav_transformation button [data-testid="stIconMaterial"] {color: #FFFFFF !important;}
.st-key-barre[data-maro-pend="transformation"] .st-key-nav_transformation button::after {content: ""; position: absolute; left: 22%; right: 22%; bottom: 3px; height: 3px; border-radius: 3px; background: var(--or);}
.st-key-barre[data-maro-pend="resultats"] .st-key-nav_resultats button {background: var(--pi) !important; border-color: var(--pi) !important;}
.st-key-barre[data-maro-pend="resultats"] .st-key-nav_resultats button p, .st-key-barre[data-maro-pend="resultats"] .st-key-nav_resultats button [data-testid="stIconMaterial"] {color: #FFFFFF !important;}
.st-key-barre[data-maro-pend="resultats"] .st-key-nav_resultats button::after {content: ""; position: absolute; left: 22%; right: 22%; bottom: 3px; height: 3px; border-radius: 3px; background: var(--or);}
.st-key-barre[data-maro-pend="dashboard"] .st-key-nav_dashboard button {background: var(--pi) !important; border-color: var(--pi) !important;}
.st-key-barre[data-maro-pend="dashboard"] .st-key-nav_dashboard button p, .st-key-barre[data-maro-pend="dashboard"] .st-key-nav_dashboard button [data-testid="stIconMaterial"] {color: #FFFFFF !important;}
.st-key-barre[data-maro-pend="dashboard"] .st-key-nav_dashboard button::after {content: ""; position: absolute; left: 22%; right: 22%; bottom: 3px; height: 3px; border-radius: 3px; background: var(--or);}

/* ====== bannières photo des pages : 3 dispositions (image à droite « r », au centre « c », à gauche « l ») ====== */
.bn {position: relative; overflow: hidden; display: flex; align-items: center; min-height: 236px; border-radius: 22px; margin: 1rem 0 1.4rem 0; color: #FFFFFF;
  background: #0A2A33; box-shadow: 0 2px 4px rgba(18,38,43,.08), 0 16px 34px rgba(10,42,51,.22);}
.bn::before {content: ""; position: absolute; z-index: 3; left: 0; top: 24%; bottom: 24%; width: 5px; border-radius: 0 5px 5px 0; background: var(--or);}
.bn-img {position: absolute; top: 0; bottom: 0; width: 60%; overflow: hidden; line-height: 0;}
.bn-img img {display: block; width: 100%; height: 100%; object-fit: cover; transition: transform .9s ease-out;}
.bn:hover .bn-img img {transform: scale(1.045);}
.bn-r .bn-img {right: 0;} .bn-l .bn-img {left: 0;}
.bn-r .bn-img::after {content: ""; position: absolute; inset: 0; background: linear-gradient(90deg, #0A2A33 0%, rgba(10,42,51,.9) 14%, rgba(10,42,51,.6) 38%, rgba(10,42,51,.2) 70%, rgba(10,42,51,0) 100%);}
.bn-l .bn-img::after {content: ""; position: absolute; inset: 0; background: linear-gradient(270deg, #0A2A33 0%, rgba(10,42,51,.9) 14%, rgba(10,42,51,.6) 38%, rgba(10,42,51,.2) 70%, rgba(10,42,51,0) 100%);}
.bn-c .bn-img {inset: 0; width: 100%;}
.bn-c .bn-img::after {content: ""; position: absolute; inset: 0; background: linear-gradient(180deg, rgba(10,42,51,.55) 0%, rgba(10,42,51,.78) 100%);}
.bn-txt {position: relative; z-index: 2; width: 52%; padding: 2.1rem 2.6rem;}
.bn-l .bn-txt {margin-left: auto;}
.bn-c .bn-txt {width: 100%; max-width: 860px; margin: 0 auto; text-align: center;}
.bn .eyebrow {color: var(--or) !important; margin-top: 0; text-transform: uppercase; letter-spacing: .12em; font-size: .74rem;}
.bn-c .eyebrow {justify-content: center;}
.bn-h {color: #FFFFFF !important; font-size: clamp(1.6rem, 2.7vw, 2.3rem); font-weight: 800; letter-spacing: -.03em; line-height: 1.12; margin: .45rem 0 .6rem 0; text-shadow: 0 2px 14px rgba(0,0,0,.28);}
.bn-s {color: rgba(255,255,255,.88) !important; font-size: 1.02rem; line-height: 1.55; max-width: 560px;}
.bn-c .bn-s {margin: 0 auto;}
/* apparition réversible : le texte et la photo arrivent chacun de leur côté en descendant, repartent en remontant */
html.rv-on .bn .bn-txt, html.rv-on .bn .bn-img {transition: opacity .8s cubic-bezier(.16,1,.3,1), transform .9s cubic-bezier(.16,1,.3,1);}
html.rv-on .bn:not(.bn-in) .bn-txt {opacity: 0; transform: translateX(-70px);}
html.rv-on .bn:not(.bn-in) .bn-img {opacity: 0;}
html.rv-on .bn-r:not(.bn-in) .bn-img {transform: translateX(90px);}
html.rv-on .bn-l:not(.bn-in) .bn-img {transform: translateX(-90px);}
html.rv-on .bn-l:not(.bn-in) .bn-txt {transform: translateX(70px);}
html.rv-on .bn-c:not(.bn-in) .bn-img {transform: scale(1.08);}
html.rv-on .bn-c:not(.bn-in) .bn-txt {transform: translateY(26px);}
html.rv-on .bn-in .bn-txt, html.rv-on .bn-in .bn-img {opacity: 1; transform: none;}
@media (prefers-reduced-motion: reduce) {html.rv-on .bn .bn-txt, html.rv-on .bn .bn-img, html.rv-on .bn:not(.bn-in) .bn-txt, html.rv-on .bn:not(.bn-in) .bn-img {opacity: 1 !important; transform: none !important; transition: none !important;}}
@media (max-width: 760px) {
  .bn {flex-direction: column; align-items: stretch; min-height: 0;}
  .bn-img, .bn-c .bn-img {position: relative; inset: auto; width: 100%; height: 150px;}
  .bn-txt, .bn-c .bn-txt {width: 100%; padding: 1.2rem 1.3rem 1.5rem 1.3rem; text-align: left;}
  .bn-c .eyebrow {justify-content: flex-start;}
  .bn-r .bn-img::after, .bn-l .bn-img::after, .bn-c .bn-img::after {background: linear-gradient(180deg, rgba(10,42,51,0) 40%, #0A2A33 100%);}
}

/* ====== vidéo d'ambiance de l'accueil : jouée une fois, puis fondu vers la photo fixe ====== */
.st-key-hero {background: var(--pi-dd) center/cover no-repeat url("app/static/accueil_poster.jpg");}
.hero-vid {position: absolute !important; inset: 0; width: 100%; height: 100%; object-fit: cover; z-index: 0 !important; opacity: 1; transition: opacity .9s ease; pointer-events: none;}
.hero-vid.fin {opacity: 0;}
@media (prefers-reduced-motion: reduce) {.hero-vid {display: none;}}

.st-key-hero .stButton button, .st-key-hero .stButton button p {white-space: nowrap !important; overflow: visible !important; text-overflow: clip !important;}

/* accueil : la vidéo reste visible (aucun voile de couleur) ; seul le titre porte une ombre douce pour rester lisible */
.st-key-hero {min-height: 430px; display: flex; flex-direction: column; justify-content: center;}
.st-key-hero .hero-t {text-shadow: 0 2px 4px rgba(0,0,0,.55), 0 4px 26px rgba(0,0,0,.55); max-width: 760px;}
.st-key-hero .stButton button {box-shadow: 0 4px 16px rgba(0,0,0,.35);}
.st-key-carrousel {margin: -.2rem calc(10px - var(--marge)) -.4rem calc(10px - var(--marge)) !important;}

/* le carrousel et la vidéo occupent l'écran visible (sous la barre du haut) quand on arrive dessus ; accroche douce au défilement */
.st-key-carrousel iframe {height: calc(100vh - 104px) !important; min-height: 360px;}
.st-key-hero {min-height: calc(100vh - 104px) !important;}
.st-key-carrousel, .st-key-hero {scroll-margin-top: 84px;}
[data-testid="stMain"] {scroll-snap-type: none !important;}
@media (max-width: 760px) {[data-testid="stMain"] {scroll-snap-type: none;}}

/* carrousel et vidéo : même largeur (petit espace de 10 px de chaque côté), même hauteur d'écran, mêmes bords */
.st-key-carrousel, .st-key-hero {width: calc(100% + 2 * var(--marge) - 20px) !important; max-width: none !important; margin: 0 0 0 calc(10px - var(--marge)) !important; box-sizing: border-box;}
.st-key-carrousel {height: calc(100vh - 100px) !important; min-height: 360px; overflow: hidden; margin-bottom: 0 !important;}
.st-key-carrousel :is([data-testid="stElementContainer"], [data-testid="stIFrame"], iframe, div:has(> iframe)) {height: 100% !important;}
.st-key-carrousel iframe {border-radius: 24px;}
.st-key-hero {height: calc(100vh - 100px) !important; min-height: 360px !important; border-radius: 24px;}
.st-key-carrousel, .st-key-hero {scroll-margin-top: 90px;}
.st-key-carrousel + * {margin-top: .5rem;}

/* bande défilante : collée aux bords gauche et droit de l'écran, avec un petit espace au-dessus (carrousel) et en dessous (vidéo) */
.tk {width: calc(100% + 2 * var(--marge)) !important; max-width: none !important; margin: 12px calc(-1 * var(--marge)) 12px !important; border-radius: 0 !important; border-left: 0 !important; border-right: 0 !important;}

/* bandeau défilant : pleine largeur de l'écran, sans espace à gauche ni à droite, avec son propre espace entre le carrousel et la vidéo */
.st-key-carrousel {position: relative !important; height: calc(100vh - 100px) !important; min-height: 360px; overflow: hidden; border-radius: 24px; margin-bottom: 0 !important;}
.st-key-carrousel iframe {position: absolute !important; inset: 0; width: 100% !important; height: 100% !important;}
.tk {margin: .6rem calc(-1 * var(--marge)) .6rem calc(-1 * var(--marge)) !important; border-radius: 0 !important; border-left: 0 !important; border-right: 0 !important; width: auto;}

/* équipe (page À propos) */
.eq {display: grid; grid-template-columns: repeat(auto-fit, minmax(230px, 280px)); gap: 1.2rem; margin: .4rem 0 1.2rem 0;}
.eq-c {display: flex; flex-direction: column; align-items: center; text-align: center; background: #FFFFFF; border: 1px solid var(--line); border-top: 5px solid var(--or); border-radius: 20px; padding: 1.6rem 1.2rem; box-shadow: var(--ombre);}
.eq-p {width: 112px; height: 112px; border-radius: 50%; overflow: hidden; display: flex; align-items: center; justify-content: center; background: linear-gradient(135deg, #0A2A33, #0F4C5C); color: #FFFFFF; font-size: 2.1rem; font-weight: 800; border: 4px solid var(--sable); box-shadow: 0 6px 18px rgba(10,42,51,.25); margin-bottom: 1rem;}
.eq-p img {width: 100%; height: 100%; object-fit: cover; display: block;}
.eq-c b {font-size: 1.12rem; color: var(--ink);}
.eq-c em {font-style: normal; color: var(--pi-t); font-weight: 700; margin-top: .25rem;}
.eq-c small {color: var(--faint); margin-top: .3rem;}

/* ===== en-tête : barre d'onglets défilante entre le logo et la langue ===== */
.st-key-barre [data-testid="stColumn"]:has(.st-key-onglets) {flex: 1 1 0 !important; min-width: 0 !important; width: auto !important; margin-left: 0 !important;}
.st-key-onglets {overflow: hidden !important; position: relative; padding: 0 !important; margin: 0 !important;
  -webkit-mask-image: linear-gradient(90deg, transparent 0, #000 22px, #000 calc(100% - 22px), transparent 100%); mask-image: linear-gradient(90deg, transparent 0, #000 22px, #000 calc(100% - 22px), transparent 100%);}
.st-key-carrousel {height: calc(100vh - 56px) !important; min-height: 420px !important;}
.st-key-carrousel iframe {height: 100% !important;}
.st-key-onglets_piste {display: flex !important; flex-direction: row !important; flex-wrap: nowrap !important; align-items: center; gap: 0 !important; width: max-content !important; animation: tkScroll 14s linear infinite; will-change: transform;}
.st-key-onglets:hover .st-key-onglets_piste {animation-play-state: paused;}
.st-key-onglets_piste > * {flex: 0 0 auto !important; width: auto !important; min-width: 0 !important; margin-right: .3rem !important;}
.st-key-onglets_piste [data-testid="stElementContainer"] {width: auto !important;}
.st-key-barre .st-key-onglets .stButton button {white-space: nowrap;}
@media (prefers-reduced-motion: reduce) {.st-key-onglets {overflow-x: auto !important;} .st-key-onglets_piste {animation: none !important;}}
html.rv-on .st-key-barre .st-key-onglets .stButton button[kind="primary"]::after, html.rv-on .st-key-barre .st-key-onglets .stButton [data-testid="stBaseButton-primary"]::after {display: block !important;}
#maro-ind {display: none !important;}
/* ===== barre d'onglets défilante : défilement piloté par le script (vitesse constante, position conservée entre les rechargements) ===== */
html.maro-def .st-key-onglets_piste {animation: none !important; will-change: transform; backface-visibility: hidden;}
.st-key-onglets_piste {transform: translate3d(0,0,0);}

/* ===== boutons flottants colorés à droite (espaces client et admin) ===== */
.st-key-flottants {position: fixed !important; right: 0; top: 38%; z-index: 998; width: auto !important; margin: 0 !important; padding: 0 !important; gap: 0 !important;}
[data-testid="stLayoutWrapper"]:has(> .st-key-flottants) {position: absolute !important; width: 0 !important; height: 0 !important; margin: 0 !important; padding: 0 !important;}
.st-key-flottants [data-testid="stElementContainer"] {width: auto !important; margin: 0 !important;}
.flt {display: flex; flex-direction: column; align-items: flex-end; gap: 0;}
.flt a, .flt a:visited {position: relative; display: flex; align-items: center; justify-content: flex-start; flex-direction: row-reverse; width: 56px; height: 64px; overflow: hidden; text-decoration: none !important; color: #FFFFFF !important;
  box-shadow: -4px 4px 14px rgba(18,38,43,.22); transition: width .28s cubic-bezier(.16,1,.3,1), filter .15s ease-out;}
.flt a:first-child {border-top-left-radius: 12px;} .flt a:last-child {border-bottom-left-radius: 12px;}
.flt a.c {background: #D6A85C; color: #0A2A33 !important;} .flt a.a {background: #0F4C5C;}
.flt a.on {filter: brightness(1.08); box-shadow: -4px 4px 14px rgba(18,38,43,.22), inset 4px 0 0 #FFFFFF;}
.flt a svg {flex: none; width: 56px; height: 28px; padding: 0; display: block;}
.flt a span {flex: 1 1 auto; white-space: nowrap; font-weight: 700; font-size: .84rem; padding: 0 .2rem 0 1rem; opacity: 0; transition: opacity .2s ease-out;}
.flt a:hover, .flt a:focus-visible {width: 178px;} .flt a:hover span, .flt a:focus-visible span {opacity: 1;}
.flt a:focus-visible {outline: 2px solid #FFFFFF; outline-offset: -4px;}
@media (max-width: 760px) {.flt a {width: 44px; height: 52px;} .flt a svg {width: 44px; height: 24px;} .flt a:hover, .flt a:focus-visible {width: 160px;}}
@media (prefers-reduced-motion: reduce) {.flt a, .flt a span {transition: none;}}
@media print {.st-key-flottants {display: none !important;}}

/* ===== le message « Press Enter to submit form » (et « Press Ctrl+Enter ») ne s'affiche nulle part ===== */
[data-testid="InputInstructions"], [data-testid="stTextInput"] [data-testid="InputInstructions"], [data-testid="stTextArea"] [data-testid="InputInstructions"], [data-testid="stForm"] [data-testid="InputInstructions"], [data-testid="stNumberInput"] [data-testid="InputInstructions"] {display: none !important; visibility: hidden !important;}

/* ===== téléphones et petites tablettes : même élégance que sur ordinateur ===== */
@media (max-width: 760px) {
  :root {--marge: .85rem;}
  html, body, .stApp {overflow-x: hidden !important;}
  /* en-tête : menu ☰ (icône seule) · logo · langue ; la liste défilante des onglets est remplacée par le menu */
  .st-key-barre [data-testid="stHorizontalBlock"] {flex-wrap: nowrap !important; overflow: visible !important; gap: .45rem !important; align-items: center !important;}
  .st-key-barre [data-testid="stColumn"] {min-width: 0 !important;}
  .st-key-barre [data-testid="stColumn"]:has(.st-key-onglets) {display: none !important;}
  .st-key-barre [data-testid="stColumn"]:first-child {flex: 0 0 auto !important; width: auto !important;}
  .st-key-barre [data-testid="stColumn"]:nth-child(2) {flex: 1 1 auto !important; width: auto !important;}
  .st-key-barre [data-testid="stColumn"]:last-child {flex: 0 0 7.4rem !important; width: 7.4rem !important; min-width: 7.4rem !important; margin-left: auto !important;}
  .st-key-nav_burger button {padding: 0 .65rem !important; min-width: 2.6rem;}
  .st-key-nav_burger button p {display: none !important;}
  .brand {padding: 0 .2rem !important;}
  .brand .lg-full {display: none !important;} .brand .lg-compact {display: block !important;}
  .st-key-langue_ui [data-baseweb="select"] > div {min-height: 2.4rem !important; font-size: .86rem;}
  /* tiroir du menu : presque toute la largeur */
  .st-key-tiroir {width: min(88vw, 340px) !important; max-width: 88vw !important;}
  /* contenu */
  [data-testid="stMainBlockContainer"] {padding-top: .6rem !important;}
  .hero-t {font-size: clamp(1.7rem, 8vw, 2.2rem) !important;}
  .hero-p {font-size: .98rem !important;}
  .st-key-hero {padding: 1.6rem var(--marge) !important; min-height: 0 !important; height: auto !important;}
  .st-key-hero .stButton button, .st-key-hero .stButton button p {white-space: normal !important;}
  .stats {grid-template-columns: 1fr 1fr; gap: .7rem;}
  .eq {grid-template-columns: 1fr 1fr; gap: .8rem;} .eq-prof {grid-template-columns: minmax(0, 260px);}
  .tw {overflow-x: auto; -webkit-overflow-scrolling: touch;}
  .tw table {min-width: 520px;}
  .bn {border-radius: 16px; margin: .6rem 0 1rem 0;}
  h1 {font-size: 1.55rem !important;} h2 {font-size: 1.3rem !important;} h3 {font-size: 1.12rem !important;}
  [data-testid="stTabs"] [role="tablist"] {overflow-x: auto; scrollbar-width: none;}
  [data-testid="stTabs"] button[role="tab"] {padding-left: .7rem; padding-right: .7rem; white-space: nowrap;}
  [data-testid="stDataFrame"], [data-testid="stVegaLiteChart"], [data-testid="stArrowVegaLiteChart"] {max-width: 100%;}
  input, textarea, [data-baseweb="select"] input {font-size: 16px !important;}          /* évite le zoom automatique sur iPhone */
  .stButton button, [data-testid="stDownloadButton"] button, [data-testid="stFormSubmitButton"] button {min-height: 2.8rem;}
  .st-key-hero .stButton button {min-height: 3rem;}
  /* boutons flottants et assistant : plus compacts, ne cachent pas le contenu */
  .st-key-flottants {top: auto; bottom: 6.2rem;}
  .flt a {width: 42px; height: 48px;} .flt a svg {width: 42px; height: 22px;}
  .flt a:hover, .flt a:focus-visible {width: 42px;} .flt a span {display: none;}
  .pied {margin-bottom: 0 !important;}
}
@media (max-width: 400px) {
  .stats {grid-template-columns: 1fr;} .eq {grid-template-columns: 1fr;}
  .st-key-barre [data-testid="stColumn"]:last-child {flex-basis: 6.6rem !important; width: 6.6rem !important; min-width: 6.6rem !important;}
}

.st-key-barre .st-key-onglets .stButton button {transition: background-color .15s ease-out, border-color .15s ease-out;}

/* ===== vidéo d'accueil : en bas de la page, bord à bord, plus haute ===== */
.st-key-hero {width: calc(100% + 2 * var(--marge)) !important; max-width: none !important; margin: 1.2rem calc(-1 * var(--marge)) 0 calc(-1 * var(--marge)) !important; border-radius: 0 !important; height: max(100vh, 700px) !important; min-height: 700px !important; box-shadow: none !important; padding: 2.2rem var(--marge) !important;}
.st-key-hero .hero-vid {border-radius: 0;}
[data-testid="stLayoutWrapper"]:has(> .st-key-page_accueil) {margin-bottom: -1.6rem;}

/* ===== espaces client et admin ===== */
[class*="st-key-espace_carte"] {background: #FFFFFF; border: 1px solid var(--line); border-top: 5px solid var(--or); border-radius: 20px; padding: 1.4rem 1.6rem; box-shadow: var(--ombre);}
.esp-note {background: var(--pi-xl); border: 1px solid var(--pi-l); border-left: 5px solid var(--or); border-radius: 12px; padding: .7rem 1rem; color: var(--ink); font-size: .9rem; margin: .4rem 0 1rem 0;}

/* logo cliquable : retour à l'accueil */
.brand-a {display: block; line-height: 0; text-decoration: none !important; cursor: pointer; color: inherit !important;}
/* plus d'indicateur « page 2 / 11 » lors du changement d'onglet (visuellement masqué) */
#maro-toast {position: absolute !important; width: 1px !important; height: 1px !important; overflow: hidden !important; clip: rect(0 0 0 0) !important; opacity: 0 !important; pointer-events: none !important;}
/* plus de ligne dorée au-dessus des cartes (la ligne dorée à gauche est conservée) */
.eq-c, [class*="st-key-espace_carte"], .bd, [class*="st-key-page_"] .bd {border-top: 1px solid var(--line) !important;}
.stat::before {display: none !important;}
/* pied de page collé à gauche, à droite et en bas */
.pied {border-radius: 0 !important; border-left: 0 !important; border-right: 0 !important; border-bottom: 0 !important; box-shadow: none !important; margin: 2.4rem calc(-1 * var(--marge)) 0 calc(-1 * var(--marge)) !important; padding-left: var(--marge) !important; padding-right: var(--marge) !important;}
.block-container, [data-testid="stMainBlockContainer"] {padding-bottom: 0 !important;}

/* professeur encadrant : carte centrée, nom au-dessus de la photo, fonction en dessous */
.eq-prof {grid-template-columns: minmax(250px, 340px); justify-content: center;}
/* sélecteur de langue : pastille élégante avec globe, sans flèche lourde */
.st-key-langue_ui {min-width: 9.2rem;}
.st-key-langue_ui [data-baseweb="select"] > div {min-height: 2.4rem !important; border-radius: 999px !important; background: linear-gradient(180deg, #FFFFFF, var(--pi-xl)) !important; border: 1px solid var(--line) !important; box-shadow: 0 1px 2px rgba(10,42,51,.08) !important; font-weight: 600; font-size: .88rem; padding-left: .55rem !important; transition: border-color .15s ease-out, box-shadow .15s ease-out;}
.st-key-langue_ui [data-baseweb="select"] > div:hover, .st-key-langue_ui [data-baseweb="select"] > div:focus-within {border-color: var(--or) !important; box-shadow: 0 0 0 3px rgba(201,162,39,.18) !important; background: #FFFFFF !important;}
.st-key-langue_ui [data-baseweb="select"] svg {color: var(--pi) !important; width: 16px !important; height: 16px !important;}
.st-key-langue_ui [data-baseweb="select"] input {caret-color: transparent !important;}
[data-baseweb="popover"] [role="listbox"] {border-radius: 14px !important; overflow: hidden; border: 1px solid var(--line) !important; box-shadow: 0 10px 28px rgba(10,42,51,.16) !important;}
[data-baseweb="popover"] [role="option"] {font-weight: 600; padding: .6rem 1rem !important;}
[data-baseweb="popover"] [role="option"][aria-selected="true"] {background: var(--pi-xl) !important; color: var(--pi-d) !important; box-shadow: inset 3px 0 0 var(--or);}

/* cadre de focus des zones défilantes (navigation au clavier) : retiré partout sauf sur les champs et boutons */
:where(html, body, div, section, main, article, aside, iframe):not([role]):not([contenteditable]):focus, :where(html, body, div, section, main, article, aside, iframe):not([role]):not([contenteditable]):focus-visible,
[data-testid="stMain"]:focus, [data-testid="stMain"]:focus-visible, .stApp:focus-within {outline: none !important;}
/* en-tête : légèrement translucide (sans flou : trop coûteux à l'affichage) en haut de page, plus opaque (et liseré sable) dès que l'on descend */
[data-testid="stLayoutWrapper"]:has(> .st-key-barre) {background: rgba(255,255,255,.90) !important;
  transition: padding .25s ease-out, border-radius .25s ease-out, box-shadow .25s ease-out, background-color .3s ease-out, border-color .3s ease-out;}
html.maro-sc [data-testid="stLayoutWrapper"]:has(> .st-key-barre) {background: rgba(255,255,255,.97) !important; border-bottom-color: var(--or);}

/* cadre fin autour de la zone défilante quand on descend avec le clavier : retiré (le focus visible des boutons et des champs reste intact) */
[data-testid="stMain"]:focus, [data-testid="stMain"]:focus-visible, [data-testid="stMain"] [tabindex="-1"]:focus, [data-testid="stMain"] [tabindex="-1"]:focus-visible,
[data-testid="stAppViewContainer"]:focus, [data-testid="stAppViewContainer"]:focus-visible, section.main:focus, section.main:focus-visible,
[data-testid="stMainBlockContainer"]:focus, [data-testid="stMainBlockContainer"]:focus-visible, .stApp:focus, .stApp:focus-visible,
[data-testid="stVerticalBlock"]:focus, [data-testid="stVerticalBlock"]:focus-visible, [data-testid="stLayoutWrapper"]:focus, [data-testid="stLayoutWrapper"]:focus-visible {outline: none !important; box-shadow: none !important;}

/* boutons bleus (formulaires, téléchargements) : texte blanc */
[data-testid="stFormSubmitButton"] button[kind^="primary"], [data-testid="stDownloadButton"] button[kind="primary"], [data-testid="stBaseButton-primaryFormSubmit"], button[data-testid="stBaseButton-primaryFormSubmit"] {background: var(--pi) !important; border: 1px solid var(--pi) !important; color: #FFFFFF !important;}
[data-testid="stFormSubmitButton"] button[kind^="primary"]:hover, [data-testid="stDownloadButton"] button[kind="primary"]:hover, [data-testid="stBaseButton-primaryFormSubmit"]:hover {background: var(--pi-d) !important; border-color: var(--pi-d) !important;}
[data-testid="stFormSubmitButton"] button[kind^="primary"] p, [data-testid="stFormSubmitButton"] button[kind^="primary"] span, [data-testid="stFormSubmitButton"] button[kind^="primary"] [data-testid="stIconMaterial"],
[data-testid="stDownloadButton"] button[kind="primary"] p, [data-testid="stDownloadButton"] button[kind="primary"] [data-testid="stIconMaterial"], [data-testid="stBaseButton-primaryFormSubmit"] p, [data-testid="stBaseButton-primaryFormSubmit"] [data-testid="stIconMaterial"] {color: #FFFFFF !important;}
.esp-c {text-align: center; margin-bottom: .5rem !important;}
.esp-h {font-weight: 800; color: var(--ink); font-size: 1.15rem; margin: 0 0 .2rem 0;}
.st-key-barre[data-maro-pend="normes"] .st-key-nav_normes button {background: var(--pi) !important; border-color: var(--pi) !important;}
.st-key-barre[data-maro-pend="normes"] .st-key-nav_normes button p, .st-key-barre[data-maro-pend="normes"] .st-key-nav_normes button [data-testid="stIconMaterial"] {color: #FFFFFF !important;}
.st-key-barre[data-maro-pend="normes"] .st-key-nav_normes button::after {content: ""; position: absolute; left: 22%; right: 22%; bottom: 3px; height: 3px; border-radius: 3px; background: var(--or);}
.st-key-barre[data-maro-pend="fiscal"] .st-key-nav_fiscal button {background: var(--pi) !important; border-color: var(--pi) !important;}
.st-key-barre[data-maro-pend="fiscal"] .st-key-nav_fiscal button p, .st-key-barre[data-maro-pend="fiscal"] .st-key-nav_fiscal button [data-testid="stIconMaterial"] {color: #FFFFFF !important;}
.st-key-barre[data-maro-pend="fiscal"] .st-key-nav_fiscal button::after {content: ""; position: absolute; left: 22%; right: 22%; bottom: 3px; height: 3px; border-radius: 3px; background: var(--or);}
.st-key-barre[data-maro-pend="calc"] .st-key-nav_calc button {background: var(--pi) !important; border-color: var(--pi) !important;}
.st-key-barre[data-maro-pend="calc"] .st-key-nav_calc button p, .st-key-barre[data-maro-pend="calc"] .st-key-nav_calc button [data-testid="stIconMaterial"] {color: #FFFFFF !important;}
.st-key-barre[data-maro-pend="calc"] .st-key-nav_calc button::after {content: ""; position: absolute; left: 22%; right: 22%; bottom: 3px; height: 3px; border-radius: 3px; background: var(--or);}
.st-key-barre[data-maro-pend="conso"] .st-key-nav_conso button {background: var(--pi) !important; border-color: var(--pi) !important;}
.st-key-barre[data-maro-pend="conso"] .st-key-nav_conso button p, .st-key-barre[data-maro-pend="conso"] .st-key-nav_conso button [data-testid="stIconMaterial"] {color: #FFFFFF !important;}
.st-key-barre[data-maro-pend="conso"] .st-key-nav_conso button::after {content: ""; position: absolute; left: 22%; right: 22%; bottom: 3px; height: 3px; border-radius: 3px; background: var(--or);}
.st-key-barre[data-maro-pend="historique"] .st-key-nav_historique button {background: var(--pi) !important; border-color: var(--pi) !important;}
.st-key-barre[data-maro-pend="historique"] .st-key-nav_historique button p, .st-key-barre[data-maro-pend="historique"] .st-key-nav_historique button [data-testid="stIconMaterial"] {color: #FFFFFF !important;}
.st-key-barre[data-maro-pend="historique"] .st-key-nav_historique button::after {content: ""; position: absolute; left: 22%; right: 22%; bottom: 3px; height: 3px; border-radius: 3px; background: var(--or);}
.st-key-barre[data-maro-pend="apropos"] .st-key-nav_apropos button {background: var(--pi) !important; border-color: var(--pi) !important;}
.st-key-barre[data-maro-pend="apropos"] .st-key-nav_apropos button p, .st-key-barre[data-maro-pend="apropos"] .st-key-nav_apropos button [data-testid="stIconMaterial"] {color: #FFFFFF !important;}
.st-key-barre[data-maro-pend="apropos"] .st-key-nav_apropos button::after {content: ""; position: absolute; left: 22%; right: 22%; bottom: 3px; height: 3px; border-radius: 3px; background: var(--or);}
.st-key-barre[data-maro-pend="contact"] .st-key-nav_contact button {background: var(--pi) !important; border-color: var(--pi) !important;}
.st-key-barre[data-maro-pend="contact"] .st-key-nav_contact button p, .st-key-barre[data-maro-pend="contact"] .st-key-nav_contact button [data-testid="stIconMaterial"] {color: #FFFFFF !important;}
.st-key-barre[data-maro-pend="contact"] .st-key-nav_contact button::after {content: ""; position: absolute; left: 22%; right: 22%; bottom: 3px; height: 3px; border-radius: 3px; background: var(--or);}
.st-key-barre[data-maro-pend="client"] .st-key-nav_client button {background: var(--pi) !important; border-color: var(--pi) !important;}
.st-key-barre[data-maro-pend="client"] .st-key-nav_client button p, .st-key-barre[data-maro-pend="client"] .st-key-nav_client button [data-testid="stIconMaterial"] {color: #FFFFFF !important;}
.st-key-barre[data-maro-pend="client"] .st-key-nav_client button::after {content: ""; position: absolute; left: 22%; right: 22%; bottom: 3px; height: 3px; border-radius: 3px; background: var(--or);}
.st-key-barre[data-maro-pend="admin"] .st-key-nav_admin button {background: var(--pi) !important; border-color: var(--pi) !important;}
.st-key-barre[data-maro-pend="admin"] .st-key-nav_admin button p, .st-key-barre[data-maro-pend="admin"] .st-key-nav_admin button [data-testid="stIconMaterial"] {color: #FFFFFF !important;}
.st-key-barre[data-maro-pend="admin"] .st-key-nav_admin button::after {content: ""; position: absolute; left: 22%; right: 22%; bottom: 3px; height: 3px; border-radius: 3px; background: var(--or);}
</style>"""

_RACINE_APP = Path(__file__).resolve().parent
_IGNORES = ("tests", "__pycache__", ".git", "node_modules")


def trouver_fichier(nom, dossier_prevu=None):
    """Chemin d'un fichier : d'abord dans son dossier prévu (assets/...), sinon n'importe où sous le dossier de l'application.
    Cela évite qu'une photo déposée au mauvais endroit sur GitHub disparaisse de la page."""
    if dossier_prevu is not None and (dossier_prevu / nom).is_file():
        return dossier_prevu / nom
    try:
        for f in _RACINE_APP.rglob(nom):
            if f.is_file() and not any(part in _IGNORES for part in f.relative_to(_RACINE_APP).parts):
                return f
    except OSError:
        pass
    return None


def _police_inter():
    """@font-face de la police Inter (sous-ensemble latin, poids 400 à 800) intégrée à la page : aucune connexion Internet nécessaire."""
    f = trouver_fichier("Inter-latin.woff", Path(__file__).resolve().parent / "assets" / "fonts")
    try:
        b64 = base64.b64encode(f.read_bytes()).decode("ascii")
    except (OSError, AttributeError):
        return ""
    return ("@font-face {font-family: 'Inter'; font-style: normal; font-weight: 400 800; font-display: swap; "
            "src: url(data:font/woff;base64,%s) format('woff');}" % b64)


CSS = CSS.replace("/*FONT_INTER*/", _police_inter(), 1)


# ============================== photographies, carrousel d'accueil, bandeau défilant ==============================
# Ces fonctions ne produisent que du texte (HTML). Elles n'importent pas Streamlit et ne lisent aucune donnée comptable.
DOSSIER_IMAGES = Path(__file__).resolve().parent / "assets" / "images"
_URI_IMAGES = {}


# page -> photographie du bandeau de page (clé de bandeau() dans app.py)
PHOTOS_PAGES = {
    "trans": ("transformation", "image_04_transformation"),
    "res": ("resultats", "image_05_resultats"),
    "dash": ("dashboard", "image_06_dashboard"),
    "conso": ("conso", "image_07_consolidation"),
    "fisc": ("fiscal", "image_08_controle_fiscal"),
}
PHOTO_TEXTE_ALT = {
    "trans": "Poste de travail : transformation des états financiers",
    "res": "Poste de travail : résultats et rapport d'audit",
    "dash": "Écran affichant un tableau de bord financier",
    "conso": "Réunion d'analyse : consolidation de groupe",
    "fisc": "Bureau : contrôle fiscal et dossiers d'audit",
}


def image_uri(nom, vignette=False):
    """URI de données d'une photographie de assets/images/ (lue une seule fois par processus). Texte vide si le fichier est absent : la page s'affiche sans photo."""
    cle = (nom, bool(vignette))
    if cle not in _URI_IMAGES:
        fichier = trouver_fichier(nom + ("_vignette" if vignette else "") + ".jpg", DOSSIER_IMAGES)
        try:
            _URI_IMAGES[cle] = "data:image/jpeg;base64," + base64.b64encode(fichier.read_bytes()).decode("ascii")
        except (OSError, AttributeError):
            _URI_IMAGES[cle] = ""
    return _URI_IMAGES[cle]


def photo_bandeau(cle, page_active=None, tr=lambda s: s):
    """Photographie du bandeau d'une page (page_active : si fourni, la photo n'est rendue que pour cette page).
    NB : la navigation ne relance que la barre du haut ; les photos de toutes les pages doivent donc être présentes dans la page (page_active=None).
    Retourne \"\" si la page n'a pas de photographie ou si le fichier est absent : app.py affiche alors le motif d'origine."""
    if cle not in PHOTOS_PAGES:
        return ""
    page, nom = PHOTOS_PAGES[cle]
    if page_active is not None and page_active != page:
        return ""
    uri = image_uri(nom, vignette=True)
    if not uri:
        return ""
    return '<div class="bd-ph"><img src="%s" alt="%s" loading="lazy" decoding="async"></div>' % (uri, escape(tr(PHOTO_TEXTE_ALT.get(cle, ""))))



# page -> (photographie de bannière, disposition de l'image : r droite / c centre / l gauche, cadrage)
BANNIERES = {
    "norm": ("bn_norm", "r", "center 38%", "Classeurs de documents comptables"),
    "trans": ("bn_trans", "l", "center 45%", "Poste de travail : transformation des états financiers"),
    "fisc": ("bn_fisc", "c", "center 40%", "Bureau : contrôle fiscal et dossiers d'audit"),
    "calc": ("bn_calc", "r", "center 45%", "Calculatrice et états financiers"),
    "res": ("bn_res", "c", "center 55%", "Poste de travail : résultats et rapport d'audit"),
    "conso": ("bn_conso", "l", "center 50%", "Réunion d'analyse : consolidation de groupe"),
    "dash": ("bn_dash", "r", "center 45%", "Écran affichant un tableau de bord financier"),
    "hist": ("bn_hist", "l", "center 45%", "Fichier d'archives : historique des transformations"),
    "apropos": ("bn_apropos", "c", "center 40%", "Immeuble de bureaux"),
    "contact": ("bn_contact", "r", "center 33%", "Téléphone de bureau : nous contacter"),
}


def banniere_photo(cle, surtitre, titre, texte, tr=lambda s: s):
    """Bandeau d'en-tête d'une page, avec photographie (3 dispositions). Texte vide si la photographie est absente : app.py garde alors le bandeau d'origine."""
    if cle not in BANNIERES:
        return ""
    nom, dispo, cadre, alt = BANNIERES[cle]
    uri = image_uri(nom)
    if not uri:
        return ""
    return ('<div class="bn bn-%s"><div class="bn-img"><img src="%s" alt="%s" style="object-position:%s" decoding="async"></div>'
            '<div class="bn-txt"><div class="eyebrow">%s</div><div class="bn-h">%s</div><div class="bn-s">%s</div></div></div>'
            % (dispo, uri, escape(tr(alt)), cadre, surtitre, titre, texte))

# ---- carrousel ----
# image, position du texte (left | bottom | right), bouton d'action (clé du bouton Streamlit existant), textes français (traduits par tr)
CARROUSEL_DIAPOS = [
    {"image": "image_01_accueil", "pos": "left", "cible": "hero_importer", "objet": "center 40%",
     "kicker": "CGNC → IAS / IFRS", "titre": "Du plan comptable marocain aux normes internationales",
     "texte": "Importez votre balance ou vos états de synthèse : MaroIFRS les contrôle au regard du CGNC, puis applique les règles IAS/IFRS.",
     "bouton": "Importer mes documents", "alt": "Quartier d'affaires au coucher du soleil"},
    {"image": "image_02_marche_financier", "pos": "bottom", "cible": "hero_normes", "objet": "center 30%",
     "kicker": "Référentiel", "titre": "Les normes IAS/IFRS et le CGNC à portée de main",
     "texte": "Consultez les normes, les interprétations IFRIC / SIC et le plan comptable CGNC, avec leurs règles de contrôle.",
     "bouton": "Explorer les normes", "alt": "Salle de marché avec écrans boursiers"},
    {"image": "image_03_reunion_financiere", "pos": "right", "cible": "ouvrir_conso", "objet": "center 35%",
     "kicker": "Groupe", "titre": "De la société mère à la consolidation du groupe",
     "texte": "Périmètre, éliminations intragroupe, intérêts ne donnant pas le contrôle et comparaison avec les comptes publiés.",
     "bouton": "Ouvrir la consolidation", "alt": "Réunion financière en salle vitrée"},
]
CARROUSEL_DELAI_MS = 6500          # changement automatique toutes les 6,5 s (consigne : 5 à 7 s)
CARROUSEL_HAUTEUR = 470            # hauteur du composant, en pixels

_CARROUSEL_CSS = """
*{box-sizing:border-box;margin:0;padding:0}
html,body{height:100%;background:#0A2A33;font-family:'Plus Jakarta Sans','Segoe UI',system-ui,-apple-system,Arial,sans-serif;overflow:hidden}
.car{position:relative;width:100%;height:100%;overflow:hidden;background:#0A2A33}
.slide{position:absolute;inset:0;opacity:0;visibility:hidden;transition:opacity 1.1s ease,visibility 0s linear 1.1s}
.slide.on{opacity:1;visibility:visible;z-index:1;transition:opacity 1.1s ease,visibility 0s}
.slide img{display:block;width:100%;height:100%;object-fit:cover;transform:scale(1.05);transition:transform 8s ease-out}
.slide.on img{transform:scale(1)}
.scrim{position:absolute;inset:0;pointer-events:none}
.p-left .scrim{background:linear-gradient(90deg,rgba(14,26,19,.86) 0%,rgba(14,26,19,.62) 36%,rgba(14,26,19,.12) 70%,rgba(14,26,19,0) 100%)}
.p-right .scrim{background:linear-gradient(270deg,rgba(14,26,19,.88) 0%,rgba(14,26,19,.64) 38%,rgba(14,26,19,.12) 72%,rgba(14,26,19,0) 100%)}
.p-bottom .scrim{background:linear-gradient(0deg,rgba(14,26,19,.90) 0%,rgba(14,26,19,.66) 38%,rgba(14,26,19,.10) 74%,rgba(14,26,19,0) 100%)}
.txt{position:absolute;max-width:min(560px,84%);color:#FFFFFF}
.p-left .txt{left:clamp(22px,5vw,66px);top:50%;transform:translateY(-50%)}
.p-right .txt{right:clamp(22px,5vw,66px);top:50%;transform:translateY(-50%)}
.p-bottom .txt{left:clamp(22px,5vw,66px);bottom:clamp(52px,11vh,76px);max-width:min(640px,86%)}
.kick{display:inline-flex;align-items:center;gap:.45rem;background:#FFFFFF;color:#12262B;border-radius:999px;padding:.3rem .85rem;font-size:.78rem;font-weight:700}
.kick:before{content:"";width:7px;height:7px;border-radius:50%;background:#D6A85C}
h2{font-size:clamp(1.45rem,3.1vw,2.45rem);font-weight:800;line-height:1.1;letter-spacing:-.025em;margin:.9rem 0 .7rem 0;text-shadow:0 2px 14px rgba(0,0,0,.35)}
p{font-size:clamp(.88rem,1.45vw,1.04rem);line-height:1.6;font-weight:500;color:#FFFFFF;text-shadow:0 1px 8px rgba(0,0,0,.35)}
.cta{display:inline-flex;align-items:center;gap:.5rem;margin-top:1.1rem;background:#D6A85C;color:#0A2A33;border:0;border-radius:12px;padding:.78rem 1.4rem;font:700 .95rem 'Plus Jakarta Sans','Segoe UI',Arial,sans-serif;cursor:pointer;transition:background-color .15s ease-out,transform .15s ease-out,box-shadow .15s ease-out}
.cta:hover{background:#C0924A;transform:translateY(-1px);box-shadow:0 8px 20px rgba(214,168,92,.35)}
.cta:active{transform:scale(.98)}
.cta:focus-visible,.arr:focus-visible,.dots button:focus-visible{outline:2px solid #FFFFFF;outline-offset:3px}
.slide.on .txt>*{animation:up .7s ease-out both}
.slide.on .txt>:nth-child(2){animation-delay:.12s}.slide.on .txt>:nth-child(3){animation-delay:.22s}.slide.on .txt>:nth-child(4){animation-delay:.32s}
@keyframes up{from{opacity:0;transform:translateY(12px)}to{opacity:1;transform:none}}
.arr{position:absolute;top:50%;transform:translateY(-50%);z-index:5;width:42px;height:42px;border-radius:50%;border:1px solid rgba(255,255,255,.7);background:rgba(20,34,26,.45);color:#FFFFFF;font-size:1.25rem;line-height:1;cursor:pointer;transition:background-color .15s ease-out}
.arr:hover{background:rgba(214,168,92,.9);border-color:#D6A85C}
.arr.pv{left:12px}.arr.nx{right:12px}
.dots{position:absolute;left:0;right:0;bottom:16px;z-index:5;display:flex;justify-content:center;gap:9px}
.dots button{width:10px;height:10px;border-radius:999px;border:0;background:rgba(255,255,255,.6);cursor:pointer;padding:0;transition:width .25s ease-out,background-color .25s ease-out}
.dots button.on{width:28px;background:#D6A85C}
.bar{position:absolute;left:0;bottom:0;height:4px;width:100%;z-index:5;background:rgba(255,255,255,.18)}
.bar i{display:block;height:100%;width:0;background:#0F4C5C}
.bar i.run{animation:fill var(--d) linear forwards}
@keyframes fill{from{width:0}to{width:100%}}
@media (max-width:620px){
 .p-left .txt,.p-right .txt,.p-bottom .txt{left:16px;right:16px;top:auto;bottom:46px;transform:none;max-width:none}
 .p-left .scrim,.p-right .scrim,.p-bottom .scrim{background:linear-gradient(0deg,rgba(14,26,19,.92) 0%,rgba(14,26,19,.7) 48%,rgba(14,26,19,.05) 100%)}
 p{display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}
 .arr{display:none}.cta{padding:.62rem 1.1rem;margin-top:.8rem}
}
@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
"""

_CARROUSEL_JS = """
(function(){
 var D=%(delai)d, slides=[].slice.call(document.querySelectorAll('.slide')), dots=[].slice.call(document.querySelectorAll('.dots button')), bar=document.querySelector('.bar i'), i=0, t=null, pause=false;
 function show(n){
  i=(n+slides.length)%%slides.length;
  slides.forEach(function(s,k){s.classList.toggle('on',k===i);s.setAttribute('aria-hidden',k===i?'false':'true');var b=s.querySelector('.cta');if(b)b.tabIndex=(k===i?0:-1);});
  dots.forEach(function(d,k){d.classList.toggle('on',k===i);d.setAttribute('aria-current',k===i?'true':'false');});
  bar.classList.remove('run');void bar.offsetWidth;if(!pause)bar.classList.add('run');
  restart();
 }
 function restart(){clearTimeout(t);if(!pause&&!document.hidden)t=setTimeout(function(){show(i+1);},D);}
 function go(k){try{var d=window.parent.document,b=d.querySelector('.st-key-'+k+' button');if(b){b.click();return true;}}catch(e){}return false;}
 document.querySelector('.pv').addEventListener('click',function(){show(i-1);});
 document.querySelector('.nx').addEventListener('click',function(){show(i+1);});
 dots.forEach(function(d,k){d.addEventListener('click',function(){show(k);});});
 [].forEach.call(document.querySelectorAll('.cta'),function(b){b.addEventListener('click',function(){go(b.getAttribute('data-cible'));});});
 var car=document.querySelector('.car');
 car.addEventListener('mouseenter',function(){pause=true;clearTimeout(t);bar.classList.remove('run');});
 car.addEventListener('mouseleave',function(){pause=false;show(i);});
 document.addEventListener('visibilitychange',function(){if(document.hidden){clearTimeout(t);}else{show(i);}});
 document.addEventListener('keydown',function(e){if(e.key==='ArrowLeft')show(i-1);if(e.key==='ArrowRight')show(i+1);});
 show(0);
})();
"""


def carrousel_html(tr=lambda s: s, delai_ms=CARROUSEL_DELAI_MS, lang="fr"):
    """Document HTML autonome du carrousel (3 photographies fournies, fondu, flèches, points, bouton d'action par diapositive).
    Tourne dans un composant isolé : le défilement ne relance jamais l'application. Le bouton d'action déclenche le bouton Streamlit existant de la même page."""
    diapos, points = [], []
    for k, d in enumerate(CARROUSEL_DIAPOS):
        uri = image_uri(d["image"])
        img = '<img src="%s" alt="%s" decoding="async"%s>' % (uri, escape(tr(d["alt"])), "" if k == 0 else ' loading="lazy"') if uri else ""
        diapos.append(
            '<section class="slide p-%s%s" aria-roledescription="slide" aria-label="%d / %d">%s<div class="scrim"></div>'
            '<div class="txt"><span class="kick">%s</span><h2>%s</h2><p>%s</p><button class="cta" type="button" data-cible="%s">%s &#8594;</button></div></section>'
            % (d["pos"], " on" if k == 0 else "", k + 1, len(CARROUSEL_DIAPOS), img, escape(tr(d["kicker"])), escape(tr(d["titre"])), escape(tr(d["texte"])),
               d["cible"], escape(tr(d["bouton"]))))
        points.append('<button type="button" aria-label="%s %d"></button>' % (escape(tr("Photographie")), k + 1))
    return ('<!DOCTYPE html><html lang="%s"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><style>%s</style></head><body>'
            '<div class="car" role="region" aria-roledescription="carousel" aria-label="%s" style="--d:%dms">%s'
            '<button class="arr pv" type="button" aria-label="%s">&#8249;</button><button class="arr nx" type="button" aria-label="%s">&#8250;</button>'
            '<div class="dots">%s</div><div class="bar"><i></i></div></div><script>%s</script></body></html>'
            % (lang, _CARROUSEL_CSS, escape(tr("Présentation de MaroIFRS")), delai_ms, "".join(diapos), escape(tr("Photographie précédente")),
               escape(tr("Photographie suivante")), "".join(points), _CARROUSEL_JS % {"delai": delai_ms}))


# ---- bandeau défilant d'indicateurs ----
def _nombre(v, decimales=1, lang="fr", signe=False):
    """Formate un nombre à la française (espace insécable, virgule) ou à l'anglaise (virgule, point)."""
    txt = ("{:+,.%df}" if signe else "{:,.%df}") % decimales
    txt = txt.format(v)
    if lang == "fr":
        txt = txt.replace(",", "\u202f").replace(".", ",")
    return txt


def _spark(serie, couleur):
    """Petit graphique d'évolution (SVG) ; rien si moins de deux points."""
    if not serie or len(serie) < 2:
        return ""
    lo, hi = min(serie), max(serie)
    pas = (hi - lo) or 1.0
    pts = " ".join("%.1f,%.1f" % (2 + 60.0 * k / (len(serie) - 1), 22 - 20.0 * (v - lo) / pas) for k, v in enumerate(serie))
    fin_x, fin_y = pts.split(" ")[-1].split(",")
    return ('<svg viewBox="0 0 64 24" aria-hidden="true"><polyline points="%s" fill="none" stroke="%s" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>'
            '<circle cx="%s" cy="%s" r="2.2" fill="%s"/></svg>' % (pts, couleur, fin_x, fin_y, couleur))


def ticker_html(indicateurs, tr=lambda s: s, lang="fr"):
    """Bandeau horizontal d'indicateurs, défilement continu en CSS pur (aucun script, aucun rechargement).
    indicateurs : liste de dictionnaires {libelle, valeur (texte), variation (nombre en % ou None), serie (liste de nombres ou None), demo (bool)}.
    Les indicateurs « demo » sont des valeurs FICTIVES et portent la pastille DÉMO ; les autres sont des données de MaroIFRS."""
    def un(ind):
        var = ind.get("variation")
        if var is None:
            delta = ""
        else:
            cls, fleche = ("up", "\u25b2") if var > 0 else (("dn", "\u25bc") if var < 0 else ("eq", "\u25ac"))
            delta = '<span class="ti-d %s">%s %s %s</span>' % (cls, fleche, _nombre(var, 2, lang, signe=True), ind.get("unite", "%"))
            couleur = {"up": "#0A2A33", "dn": "#D6A85C", "eq": "#86979B"}[cls]
        graphique = _spark(ind.get("serie"), couleur if var is not None else "#0F4C5C")
        pastille = '<span class="demo" title="%s">%s</span>' % (escape(tr("Valeur fictive de démonstration")), escape(tr("DÉMO"))) if ind.get("demo") else ""
        return ('<div class="ti"><span class="ti-l">%s</span><span class="ti-v">%s</span>%s%s%s</div>'
                % (escape(tr(ind["libelle"])), escape(str(ind["valeur"])), delta, graphique, pastille))
    corps = "".join(un(i) for i in indicateurs)
    return ('<div class="tk" role="region" aria-label="%s"><div class="tk-tag">%s<small>%s</small></div>'
            '<div class="tk-view"><div class="tk-track">%s%s</div></div></div>'
            % (escape(tr("Indicateurs")), escape(tr("Indicateurs")), escape(tr("MaroIFRS et exemples fictifs")), corps, corps.replace('class="ti"', 'class="ti" aria-hidden="true"')))


def indicateurs_demo(lang="fr"):
    """Quatre indicateurs FICTIFS de démonstration (aucun lien avec un marché réel), signalés par la pastille DÉMO."""
    series = [
        ("Indice démo A", 1248.60, 0.84, [1196, 1203, 1199, 1214, 1221, 1217, 1232, 1241, 1248.6], 2),
        ("Indice démo B", 9071.25, -0.32, [9150, 9142, 9120, 9133, 9098, 9104, 9085, 9078, 9071.25], 2),
        ("Taux démo C", 3.25, 0.05, [3.10, 3.12, 3.15, 3.15, 3.18, 3.20, 3.22, 3.20, 3.25], 2),
        ("Cours démo D", 184.70, 1.17, [176, 177.5, 176.9, 179, 180.4, 181, 182.9, 182.5, 184.7], 2),
    ]
    return [{"libelle": n, "valeur": _nombre(v, d, lang) + (" %" if n.startswith("Taux") else ""), "variation": var, "serie": ser, "demo": True} for n, v, var, ser, d in series]



# ---- bandeau défilant des services MaroIFRS (remplace les indices démo à l'accueil ; ticker_html et indicateurs_demo restent disponibles) ----
_SV_ICONES = {
    "transf": '<path d="M7 7h11l-3-3M17 17H6l3 3"/><path d="M18 7v4M6 17v-4"/>',
    "conf": '<path d="M12 3l7 3v5c0 4.5-3 8-7 10-4-2-7-5.5-7-10V6z"/><path d="M9 12l2 2 4-4"/>',
    "cgnc": '<path d="M4 5h6a3 3 0 0 1 3 3v11a2 2 0 0 0-2-2H4z"/><path d="M20 5h-4a3 3 0 0 0-3 3"/><path d="M20 5v12h-5"/>',
    "analyse": '<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>',
    "fiscal": '<path d="M6 3h12v18l-3-2-3 2-3-2-3 2z"/><path d="M9 8h6M9 12h6"/>',
    "conso": '<path d="M12 3l9 5-9 5-9-5z"/><path d="M3 13l9 5 9-5"/>',
    "rapport": '<path d="M7 3h7l5 5v13H7z"/><path d="M14 3v5h5M10 13h6M10 17h6"/>',
    "compar": '<path d="M7 4v16M17 4v16"/><path d="M3 8l4-4 4 4M13 16l4 4 4-4"/>',
}
SERVICES_BANDEAU = [   # uniquement des fonctions réellement présentes dans MaroIFRS
    ("transf", "Transformation IAS/IFRS", "Adaptation des comptes aux normes internationales"),
    ("conf", "Conformité comptable", "Vérification et analyse des écarts"),
    ("cgnc", "Référentiel CGNC", "Contrôles et cohérence des comptes marocains"),
    ("analyse", "Analyse financière", "Exploitation et interprétation des données comptables"),
    ("fiscal", "Contrôle fiscal", "Vérifications et suivi des paramètres fiscaux"),
    ("conso", "Consolidation", "Traitement et analyse des données de groupe"),
    ("rapport", "Rapports professionnels", "Génération de rapports détaillés PDF et Excel"),
    ("compar", "Comparaison des exercices", "Analyse des évolutions et des différences entre périodes"),
]


def services_html(tr=lambda s: s, lang="fr"):
    """Bandeau horizontal défilant (CSS pur) des fonctions de MaroIFRS : icône, intitulé, courte description. Texte seulement, aucune donnée comptable."""
    def un(cle, titre, desc):
        return ('<div class="sv-i"><span class="sv-ic"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
                'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">%s</svg></span><span><b class="sv-t">%s</b><span class="sv-d">%s</span></span></div>'
                % (_SV_ICONES[cle], escape(tr(titre)), escape(tr(desc))))
    corps = "".join(un(*e) for e in SERVICES_BANDEAU)
    return ('<div class="tk" role="region" aria-label="%s"><div class="tk-tag">%s<small>%s</small></div><div class="tk-view"><div class="tk-track sv">%s%s</div></div></div>'
            % (escape(tr("Fonctionnalités de MaroIFRS")), escape(tr("Solutions")), escape(tr("Du CGNC aux normes IAS/IFRS")), corps,
               corps.replace('class="sv-i"', 'class="sv-i" aria-hidden="true"')))


def footer_html(contact="maroifrs@gmail.com"):
    """Pied de page institutionnel, discret : logo, présentation, pages principales, référentiels, contact. Texte et liens seulement (aucune donnée comptable).
    Les liens vers les pages portent data-maro-go : le script d'interface les traite comme les boutons de la barre (bascule immédiate puis synchronisation Streamlit).
    Aucun numéro de version n'est affiché : l'application n'en définit pas."""
    def lien(p, libelle=None):
        return '<a href="#" data-maro-go="%s">%s</a>' % (p, escape(libelle or PAGES[p][0]))
    return ('<div class="pied" role="contentinfo"><div class="pied-g">'
            '<div>%s<p>Plateforme d\'aide à la conversion des états financiers du CGNC vers les normes IAS/IFRS : contrôles, résultat fiscal, consolidation et rapports PDF / Excel.</p></div>'
            '<div><h5>Pages</h5>%s</div>'
            '<div><h5>Référentiels</h5><span class="ref">CGNC</span><span class="ref">IAS / IFRS</span><span class="ref">IFRIC / SIC</span>%s</div>'
            '<div><h5>Contact</h5><a href="https://mail.google.com/mail/?view=cm&amp;fs=1&amp;tf=1&amp;to=%s&amp;su=MaroIFRS" target="_blank" rel="noopener">%s</a>%s</div></div>'
            '<div class="pied-b">MaroIFRS – Outil d\'aide à la conversion CGNC → IAS/IFRS, à valider par un expert-comptable.</div></div>'
            % (logo_complet_svg(36, False), "".join(lien(p) for p in PAGES_BARRE), lien("normes"), escape(contact), escape(contact), lien("contact", "Page Contact")))


# ---- apparition progressive au défilement (script isolé : agit sur la page parente, ne touche aucune donnée) ----
REVEAL_SELECTEURS = (".hero-t, .hero-p, .st-key-hero .stButton, .pill, .tags, .eyebrow, .h2, .bd, .stat, .step, .nc, .fc, .kpi, .panel, .tw, .note, .tk, .eq-c, "
                     "[data-testid=\"stMarkdownContainer\"] h2, [data-testid=\"stMarkdownContainer\"] h3, [data-testid=\"stDataFrame\"], "
                     "[data-testid=\"stPlotlyChart\"], [data-testid=\"stVegaLiteChart\"], [data-testid=\"stArrowVegaLiteChart\"], [data-testid=\"stExpander\"], [data-testid=\"stMetric\"], .titre2, .pied")
_UI_JS = r"""function(window,document,CFG){
var ORDER=CFG.order,LAB=CFG.labels,SEL=CFG.sel,offs=[],local=null,lt=null,DISP={},last=0;
if(window.__maroUI){try{window.__maroUI.off();}catch(e){}}
function on(t,ev,fn,opt){t.addEventListener(ev,fn,opt);offs.push(function(){t.removeEventListener(ev,fn,opt);});}
function q(s,r){return (r||document).querySelector(s);}
function qa(s,r){return Array.prototype.slice.call((r||document).querySelectorAll(s));}

/* ---------- 1. apparitions au défilement ---------- */
var io=new window.IntersectionObserver(function(es){es.forEach(function(e){var el=e.target;window.clearTimeout(el.__dn);if(e.isIntersecting){el.classList.add('rv-in');el.classList.add('bn-in');compter(el);el.__dn=window.setTimeout(function(){el.classList.add('rv-done');},900);}else{el.classList.remove('rv-in');el.classList.remove('rv-done');el.classList.remove('bn-in');}});},{threshold:.1,rootMargin:'0px 0px -6% 0px'});
var ALT='.stat,.step,.nc,.fc,.kpi,.panel',alt=0,REDUIT=!!(window.matchMedia&&window.matchMedia('(prefers-reduced-motion: reduce)').matches);
/* compteur : l'indicateur monte jusqu'à sa valeur RÉELLE (le texte d'origine est toujours rétabli à la fin, aucune valeur n'est calculée ici) */
function compter(el){var b=el.matches&&el.matches('.kpi,.stat')?el.querySelector('b'):null;if(!b||b.__cu||REDUIT||!b.firstChild||b.firstChild.nodeType!==3){return;}b.__cu=1;
 var t=b.firstChild.nodeValue,m=/\d{1,3}(?:[ ,\u00a0\u202f]\d{3})+(?!\d)|\d+(?:[.,]\d+)?/.exec(t);if(!m||t.length>40){return;}
 var tok=m[0],grp=/^\d{1,3}(?:[ ,\u00a0\u202f]\d{3})+$/.test(tok),sep=grp?tok.charAt(tok.search(/[ ,\u00a0\u202f]/)):'',dec=0,ds='.',cible;
 if(grp){cible=parseFloat(tok.replace(/[ ,\u00a0\u202f]/g,''));}else{var mm=/[.,](\d+)$/.exec(tok);if(mm){dec=mm[1].length;ds=tok.charAt(tok.length-dec-1);}cible=parseFloat(tok.replace(',','.'));}
 if(!isFinite(cible)||Math.abs(cible)>1e12||cible===0){return;}
 var av=t.slice(0,m.index),ap=t.slice(m.index+tok.length),n0=b.firstChild,t0=null,D=900;
 function fmt(v){var x=Math.abs(v).toFixed(dec),p=x.split('.'),i=p[0];if(grp){i=i.replace(/\B(?=(\d{3})+(?!\d))/g,sep);}return (v<0?'-':'')+i+(dec?ds+p[1]:'');}
 function pas(ts){if(t0===null){t0=ts;}var k=Math.min(1,(ts-t0)/D),e=1-Math.pow(1-k,3);if(k<1){n0.nodeValue=av+fmt(cible*e)+ap;window.requestAnimationFrame(pas);}else{n0.nodeValue=t;}}
 n0.nodeValue=av+fmt(0)+ap;window.requestAnimationFrame(pas);}
function scan(){qa(SEL).forEach(function(el){if(el.__rv||el.closest('.tk-view')||el.closest('.st-key-barre')||el.closest('.st-key-tiroir')||el.closest('.st-key-kbnav')){return;}
 el.__rv=1;var p=el.parentElement,k=p?Array.prototype.indexOf.call(p.children,el):0;el.style.setProperty('--rvd',(Math.min(k,5)*70)+'ms');
 if(el.matches(ALT)){var col=el.closest('[data-testid="stColumn"]'),ix;if(col&&col.parentElement){ix=Array.prototype.indexOf.call(col.parentElement.children,col);}else if(el.parentElement&&el.parentElement.classList.contains('stats')){ix=k;}else{ix=alt++;}if(ix%2===1){el.classList.add('rv-r');}}
 el.classList.add('rv-t');io.observe(el);});}
function videos(){var H=q('.st-key-hero');if(H&&!q('.hero-vid',H)){var nv=document.createElement('video');nv.className='hero-vid';nv.src='app/static/accueil.mp4';nv.poster='app/static/accueil_poster.jpg';nv.muted=true;nv.defaultMuted=true;nv.setAttribute('muted','');nv.setAttribute('playsinline','');nv.setAttribute('aria-hidden','true');nv.preload='auto';H.insertBefore(nv,H.firstChild);}
 qa('.hero-vid').forEach(function(v){if(v.__v){return;}v.__v=1;v.muted=true;v.playsInline=true;v.loop=true;v.removeAttribute('autoplay');v.pause();
 v.addEventListener('ended',function(){try{v.currentTime=0;v.play();}catch(e){}});v.addEventListener('error',function(){var sc=CFG.secours;v.__i=v.__i||0;if(sc&&sc.video&&v.__i<sc.video.length){var k=v.__i++;var hh=v.parentElement;if(hh&&sc.poster&&sc.poster[k]){hh.style.backgroundImage='url("'+sc.poster[k]+'")';}v.poster=(sc.poster&&sc.poster[k])||'';v.src=sc.video[k];try{v.load();}catch(e){}return;}v.classList.add('fin');});});}
/* la vidéo démarre quand la zone d'accueil est visible à l'écran (et se rejoue au retour) ; sans lecture possible : photo fixe */
function lecture(){qa('.hero-vid').forEach(function(v){var h=v.parentElement,r=h?h.getBoundingClientRect():null;if(!r||!r.height){return;}
 var vis=r.top<window.innerHeight*.7&&r.bottom>window.innerHeight*.3;
 if(vis&&!v.__on){v.__on=1;v.classList.remove('fin');var p=v.play();if(p&&p.catch){p.catch(function(){v.classList.add('fin');});}}
 else if(!vis&&v.__on){v.__on=0;v.pause();}});}
function ong(){
 var D=window.__maroDef;if(!D){D=window.__maroDef={x:0,t:0,v:.045};}
 if(D.stop){try{D.stop();}catch(e){}}
 var go=true,raf=0;D.stop=function(){go=false;if(raf){window.cancelAnimationFrame(raf);}};
 if(REDUIT){return;}
 document.documentElement.classList.add('maro-def');
 function tick(ts){if(!go){return;}raf=window.requestAnimationFrame(tick);
  var s=q('.st-key-onglets'),p=q('.st-key-onglets_piste');if(!s||!p){D.t=0;return;}
  var dt=D.t?Math.min(ts-D.t,48):0;D.t=ts;
  var w=p.getBoundingClientRect().width/2;if(!(w>50)){return;}
  if(!document.hidden&&!D.pause&&!s.matches(':hover')){D.x+=dt*D.v;}
  D.x=((D.x%w)+w)%w;
  p.style.transform='translate3d('+(-D.x).toFixed(2)+'px,0,0)';}
 raf=window.requestAnimationFrame(tick);
 offs.push(function(){go=false;if(raf){window.cancelAnimationFrame(raf);}document.documentElement.classList.remove('maro-def');});
 on(document,'wheel',function(e){var s=e.target&&e.target.closest?e.target.closest('.st-key-onglets'):null;if(!s){return;}if(Math.abs(e.deltaX)>Math.abs(e.deltaY)||e.shiftKey){D.x+=(e.deltaX||e.deltaY);e.preventDefault();}},{passive:false});
}
ong();
function bannieres(){videos();lecture();qa('.bn').forEach(function(el){if(!el.__bn){el.__bn=1;el.classList.add('rv-t');io.observe(el);}});}
var mt=null,mo=new window.MutationObserver(function(){if(mt){return;}mt=window.setTimeout(function(){mt=null;scan();bannieres();confirmer();placer();},60);});
mo.observe(document.body,{childList:true,subtree:true,characterData:true});
/* masque le badge de l'hébergeur (icône Streamlit et avatar GitHub, en bas à droite) dans la fenêtre parente, si le navigateur le permet */
(function(){var cibles=[window,window.parent,window.top];cibles.forEach(function(w){try{var d=w.document;if(d&&!d.getElementById('maro-nobadge')){var s=d.createElement('style');s.id='maro-nobadge';s.textContent='[class*="viewerBadge"],[class*="ViewerBadge"],[class*="profileContainer"],[data-testid="appCreatorAvatar"],[class*="embeddedAppMetaInfoBar"],[data-testid="stAppDeployButton"],.stDeployButton,#MainMenu{display:none !important;}';d.head.appendChild(s);}}catch(e){}});})();
scan();bannieres();document.documentElement.classList.add('rv-on');
window.setTimeout(function(){qa('.rv-t:not(.rv-in)').forEach(function(el){var r=el.getBoundingClientRect();if(r.top<window.innerHeight&&r.bottom>0){el.classList.add('rv-in');}});},2500);

/* ---------- 2. page affichée : lue dans la feuille de style du fragment de navigation (marqueur maro-page) ---------- */
function marqueur(){var st=document.getElementsByTagName('style');for(var i=0;i<st.length;i++){var m=/maro-page:([a-z]+)/.exec(st[i].textContent||'');if(m){return m[1];}}return null;}
function courante(){return local||marqueur()||ORDER[0];}
function elems(p){var c=q('.st-key-page_'+p);if(!c){return null;}var w=c.parentElement;return {c:c,w:(w&&w.getAttribute('data-testid')==='stLayoutWrapper')?w:null};}
function apprendre(){if(local){return;}var e=elems(marqueur()||ORDER[0]);if(e){var d=window.getComputedStyle(e.c).display;if(d&&d!=='none'){DISP.c=d;}if(e.w){var d2=window.getComputedStyle(e.w).display;if(d2&&d2!=='none'){DISP.w=d2;}}}}
function effacer(){local=null;window.clearTimeout(lt);ORDER.forEach(function(p){var e=elems(p);if(e){e.c.style.removeProperty('display');if(e.w){e.w.style.removeProperty('display');}}});var b=q('.st-key-barre');if(b){b.removeAttribute('data-maro-pend');}}
function confirmer(){if(local&&marqueur()===local){effacer();}}
/* bascule immédiate de l'affichage (le serveur confirme ensuite : voir confirmer) */
function afficher(p){apprendre();var av=ORDER.indexOf(courante()),ap=ORDER.indexOf(p);document.documentElement.setAttribute('data-maro-dir',ap<av?'back':'fwd');local=p;
 ORDER.forEach(function(x){var e=elems(x);if(!e){return;}var v=(x===p);e.c.style.setProperty('display',v?(DISP.c||'flex'):'none','important');if(e.w){e.w.style.setProperty('display',v?(DISP.w||'block'):'none','important');}});
 var b=q('.st-key-barre');if(b){b.setAttribute('data-maro-pend',p);}
 window.clearTimeout(lt);lt=window.setTimeout(effacer,8000);
 var m=q('[data-testid="stMain"]')||q('section.main');if(m&&m.scrollTo){m.scrollTo(0,0);}placer();}

/* ---------- 3. indicateur de position (annonce vocale + pastille) ---------- */
var toast=q('#maro-toast');if(!toast){toast=document.createElement('div');toast.id='maro-toast';toast.setAttribute('role','status');toast.setAttribute('aria-live','polite');document.body.appendChild(toast);}
var tt=null;
function annoncer(p){var i=ORDER.indexOf(p)+1;toast.innerHTML='';var n=document.createElement('span');n.textContent=(LAB[p]||p);var s=document.createElement('small');s.textContent='\u2190  '+i+' / '+ORDER.length+'  \u2192';toast.appendChild(n);toast.appendChild(s);toast.classList.add('on');window.clearTimeout(tt);tt=window.setTimeout(function(){toast.classList.remove('on');},1400);}

/* ---------- 4. clavier : flèches gauche / droite ---------- */
var BLOQUE='[role=textbox],[role=combobox],[role=listbox],[role=option],[role=slider],[role=spinbutton],[role=grid],[role=gridcell],[role=menu],[role=menuitem],[role=tab],[role=tablist],[role=radiogroup],[role=radio],[role=dialog],[role=switch],[data-baseweb=select],[data-baseweb=popover],[data-baseweb=slider],[data-baseweb=datepicker],[data-testid=stDataFrame],[data-testid=stDataEditor],[data-testid=stTextInput],[data-testid=stTextArea],[data-testid=stNumberInput],[data-testid=stSlider],[data-testid=stSelectSlider],[data-testid=stFileUploader] input,canvas,.stSlider';
function saisie(t){if(!t||t.nodeType!==1){return false;}var tg=t.tagName;
 if(tg==='INPUT'){var ty=(t.type||'text').toLowerCase();return ['button','checkbox','submit','reset','image','file'].indexOf(ty)<0;}
 if(tg==='TEXTAREA'||tg==='SELECT'||t.isContentEditable){return true;}
 try{return !!t.closest(BLOQUE);}catch(e){return false;}}
function aller(delta){var p=courante(),i=ORDER.indexOf(p),j=i+delta;if(i<0||j<0||j>=ORDER.length){annoncer(p);return;}   /* aux extrémités : aucun changement, aucune erreur */
 var cible=ORDER[j];afficher(cible);annoncer(cible);
 var b=q('.st-key-kb_'+cible+' button');if(b){b.click();}}
on(document,'keydown',function(e){
 if(e.defaultPrevented||e.altKey||e.ctrlKey||e.metaKey||e.shiftKey||e.isComposing){return;}
 if(e.key!=='ArrowLeft'&&e.key!=='ArrowRight'){return;}
 if(saisie(e.target)||saisie(document.activeElement)){return;}
 var now=Date.now();if(now-last<90){e.preventDefault();return;}last=now;
 e.preventDefault();aller(e.key==='ArrowRight'?1:-1);});

/* ---------- 5. clic souris sur la barre ou le menu : même bascule immédiate ---------- */
on(document,'click',function(e){var b=e.target&&e.target.closest?e.target.closest('.st-key-barre button,.st-key-tiroir button'):null;if(!b){return;}
 var h=b.closest('[class*="st-key-nav_"],[class*="st-key-menu_"]');if(!h){return;}
 var m=/st-key-(?:nav|menu)_([a-z]+)/.exec(h.className||'');if(m&&ORDER.indexOf(m[1])>=0&&m[1]!==courante()){afficher(m[1]);}},true);

/* adresse e-mail : le message s'ouvre dans une petite fenêtre Gmail (si le navigateur la bloque, ouverture normale dans un onglet) */
on(document,'click',function(e){var a=e.target&&e.target.closest?e.target.closest('a[href^="https://mail.google.com/mail/"]'):null;if(!a){return;}
 var w=640,h=700,l=Math.max(0,Math.round((window.screen.width-w)/2)),t=Math.max(0,Math.round((window.screen.height-h)/3)),p=null;
 try{p=window.open(a.href,'maroifrs_mail','popup=yes,width='+w+',height='+h+',left='+l+',top='+t);}catch(x){p=null;}
 if(p){e.preventDefault();e.stopPropagation();try{p.focus();}catch(x2){}}},true);

/* ---------- 6. barre de progression de lecture ---------- */
var pg=q('#maro-prog');if(!pg){pg=document.createElement('div');pg.id='maro-prog';document.body.appendChild(pg);}
var raf=0,reduit=false;
function prog(){raf=0;var m=q('[data-testid="stMain"]')||q('section.main');if(!m){return;}var h=m.scrollHeight-m.clientHeight;pg.style.transform='scaleX('+(h>0?Math.min(1,m.scrollTop/h):0)+')';
 /* barre du haut : réduite après 24 px de défilement, rétablie sous 6 px (hystérésis : pas de scintillement) */
 var y=m.scrollTop,r=document.documentElement;if(!reduit&&y>24){reduit=true;r.classList.add('maro-sc');window.setTimeout(placer,280);}else if(reduit&&y<6){reduit=false;r.classList.remove('maro-sc');window.setTimeout(placer,280);}}
/* indicateur animé sous l'onglet actif de la barre (aucun indicateur si la page active est dans le menu ☰) */
function placer(){var b=q('.st-key-barre');if(!b){return;}var w=b.parentElement;if(!w){return;}var ind=q('#maro-ind');if(!ind||ind.parentElement!==w){if(ind&&ind.parentElement){ind.parentElement.removeChild(ind);}ind=document.createElement('div');ind.id='maro-ind';ind.setAttribute('aria-hidden','true');w.appendChild(ind);}
 var pend=b.getAttribute('data-maro-pend'),btn=pend?q('.st-key-nav_'+pend+' button',b):(q('.st-key-barre .stButton button[kind="primary"]',b)||q('[data-testid="stBaseButton-primary"]',b));
 if(!btn||(btn.closest('.st-key-nav_burger'))){ind.classList.remove('on');return;}
 var rb=btn.getBoundingClientRect(),rw=w.getBoundingClientRect();if(!rb.width){ind.classList.remove('on');return;}
 var wd=Math.max(18,rb.width*.56);ind.style.width=wd+'px';ind.style.transform='translate('+Math.round(rb.left-rw.left-w.clientLeft+(rb.width-wd)/2)+'px,'+Math.round(rb.bottom-rw.top-w.clientTop-6)+'px)';ind.classList.add('on');}
var pt=null;on(window,'resize',function(){window.clearTimeout(pt);pt=window.setTimeout(placer,120);});
/* liens du pied de page : même bascule immédiate que la barre, puis synchronisation avec Streamlit par le bouton relais */
on(document,'click',function(e){var a=e.target&&e.target.closest?e.target.closest('[data-maro-go]'):null;if(!a){return;}var p=a.getAttribute('data-maro-go');if(ORDER.indexOf(p)<0){return;}e.preventDefault();
 if(p!==courante()){afficher(p);var rb=q('.st-key-kb_'+p+' button');if(rb){rb.click();}}else{var mm=q('[data-testid="stMain"]')||q('section.main');if(mm&&mm.scrollTo){mm.scrollTo({top:0,behavior:REDUIT?'auto':'smooth'});}}},true);
on(document,'scroll',function(){if(!raf){raf=window.requestAnimationFrame(prog);}lecture();},{capture:true,passive:true});

placer();prog();
window.__maroUI={off:function(){offs.forEach(function(f){try{f();}catch(e){}});try{io.disconnect();mo.disconnect();}catch(e){}
 qa('.rv-t:not(.rv-in)').forEach(function(el){el.__rv=0;el.classList.remove('rv-t');});effacer();var i2=q('#maro-ind');if(i2&&i2.parentElement){i2.parentElement.removeChild(i2);}document.documentElement.classList.remove('maro-sc');}};
}
"""


# Copie publique de la vidéo d'accueil : utilisée seulement si le dossier static de l'application n'est pas servi (ex. réglage .streamlit/config.toml absent
# sur l'hébergement). Elle exige un dépôt GitHub public ; sans elle, l'accueil garde simplement la photo fixe.
_DEPOTS = ("Hiba-oss393/MaroIFRS", "Hiba-oss393/verification-etats-synthese")
_RAW = "https://raw.githubusercontent.com/%s/main/%s"
# adresses de secours essayées dans l'ordre si app/static/ ne répond pas : dossier static/ du dépôt, puis fichier posé à la racine
VIDEO_SECOURS = [_RAW % (d, r) for d in _DEPOTS for r in ("static/accueil.mp4", "accueil.mp4")]
POSTER_SECOURS = [_RAW % (d, r) for d in _DEPOTS for r in ("static/accueil_poster.jpg", "accueil_poster.jpg")]


def reveal_html(ordre=None, libelles=None):
    """Composant HTML invisible (hauteur 0) qui installe, dans la page parente, le script d'interface (visuel et clavier uniquement, aucune donnée) :
      - apparitions au défilement ; barre de progression de lecture ;
      - navigation entre les pages avec les flèches gauche / droite du clavier (bascule immédiate puis synchronisation avec Streamlit).
    Le script est injecté dans la page parente pour survivre à la recréation du composant ; s'il ne peut pas agir, la page s'affiche normalement."""
    ordre = list(ordre or PAGES)
    libelles = dict(libelles or {p: PAGES[p][0] for p in ordre})
    cfg = {"order": ordre, "labels": {p: libelles.get(p, p) for p in ordre}, "sel": REVEAL_SELECTEURS, "secours": {"video": VIDEO_SECOURS, "poster": POSTER_SECOURS}}
    corps = _UI_JS.replace("</", "<\\/")
    return ("<!DOCTYPE html><html><body><script>(function(){try{var P=window.parent,src=%s,cfg=%s,code='('+src+')(window,document,'+JSON.stringify(cfg)+');';"
            "try{var s=P.document.createElement('script');s.textContent=code;P.document.head.appendChild(s);s.parentNode.removeChild(s);}"
            "catch(e){(new Function('return '+src))()(P,P.document,cfg);}}catch(e){}})();</script></body></html>") % (json.dumps(corps), json.dumps(cfg))

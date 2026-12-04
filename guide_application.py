"""Guide de la plateforme MaroIFRS pour l'assistant : réponses sur l'application elle-même (pages, fonctions, mode d'emploi, limites).
Texte seulement : ce module n'importe pas Streamlit et ne lit aucune donnée comptable.

Chaque fiche a des « declencheurs » : liste de groupes de radicaux ; la fiche répond si TOUS les radicaux d'un groupe figurent (comme début de mot)
dans la question. Plus un groupe est long (plus de radicaux), plus la fiche est spécifique ; à égalité, l'ordre de la liste décide."""
import re
import unicodedata


def _norm(t):
    t = unicodedata.normalize("NFD", str(t or "").lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9 ]+", " ", t)


def _tokens(t):
    return [w for w in _norm(t).split() if len(w) >= 3]


GUIDE = [
    {"titre": "Importer vos documents",
     "declencheurs": [["importe"], ["importat"], ["depos", "docum"], ["depos", "fichi"], ["charg", "fichi"], ["charg", "balan"], ["charg", "docum"],
                      ["format", "accep"], ["format", "fichi"], ["modele", "balan"], ["modele", "excel"], ["televers"], ["upload"], ["scann"], ["ocr"]],
     "texte": "Ouvrez la page **Conversion** puis déposez vos documents (balance, bilan, CPC, états de synthèse, factures…) en **Excel, CSV ou PDF**, un ou plusieurs à la "
              "fois. L'application reconnaît le type de document, puis le contrôle au regard du CGNC. Les PDF scannés sont lus par reconnaissance de caractères lorsque ce "
              "composant est installé. Un bouton permet de télécharger un **modèle de balance Excel** si vous préférez remplir un fichier type. Aucun chiffre n'est "
              "inventé ni forcé : si la balance n'équilibre pas, l'écart est signalé."},
    {"titre": "Comprendre les résultats et le statut de conformité",
     "declencheurs": [["resultat", "conform"], ["score"], ["conform"], ["constat"], ["statut"], ["resultats"], ["etats", "ifrs"], ["bilan", "ifrs"]],
     "texte": "La page **Résultats** présente les constats par norme (IAS/IFRS), les états IFRS (bilan et compte de résultat) et un **statut de conformité** : conforme, conforme avec "
              "réserves ou non conforme, selon les contrôles effectués. Ce statut résume les contrôles automatiques ; ce n'est **pas une certification** et il doit être "
              "relu par un expert-comptable. Les rapports PDF et Excel se téléchargent depuis cette page."},
    {"titre": "Rapports PDF et Excel",
     "declencheurs": [["rappor"], ["export"], ["telecharg", "rapp"], ["pdf"], ["excel", "rapp"], ["imprim"]],
     "texte": "Dans la page **Résultats**, deux boutons produisent le **rapport MaroIFRS en PDF** et en **Excel** : constats, retraitements, états IFRS et limites. "
              "La consolidation a son propre export Excel (page Consolidation), et le tableau de bord permet de suivre plusieurs fichiers."},
    {"titre": "Passer du résultat comptable au résultat fiscal",
     "declencheurs": [["fisca"], ["impot", "societe"], ["impot", "soc"], ["exercice"], ["cotisation", "minim"], ["taux", "impot"]],
     "texte": "La page **Contrôle fiscal** déduit le résultat fiscal du résultat comptable de la balance importée et calcule l'impôt sur les sociétés. L'**exercice fiscal "
              "est à choisir** (2026 par défaut) : les règles appliquées (taux, cotisation minimale, report des déficits) sont listées avec leur référence et leur "
              "date d'application. Aucun taux n'est supposé en silence. Importez d'abord une balance dans la page Conversion."},
    {"titre": "Calculateurs IAS 12 et IAS 36",
     "declencheurs": [["calcul"]],
     "texte": "La page **Calculateurs** propose deux outils : **IAS 12** (impôts différés : comparaison de la valeur comptable IFRS et de la valeur fiscale de chaque poste) et "
              "**IAS 36** (test de dépréciation : valeur comptable contre valeur recouvrable). Les paramètres (taux, flux, hypothèses) sont les vôtres et leurs résultats "
              "sont repris dans le rapport."},
    {"titre": "Consolider un groupe dans MaroIFRS",
     "declencheurs": [["conso", "appli"], ["conso", "plate"], ["conso", "maroi"], ["conso", "page"], ["conso", "onglet"], ["conso", "import"], ["conso", "fonct"],
                      ["conso", "excel"], ["conso", "comment", "utili"]],
     "texte": "La page **Consolidation** réunit les comptes sociaux de la société mère et des filiales importés par l'utilisateur. Vous indiquez le périmètre et le pourcentage "
              "de détention ; la méthode (intégration globale, mise en équivalence) est **décidée et justifiée par vous**, jamais imposée par un seuil automatique. "
              "L'outil calcule le goodwill (méthode partielle ou complète), les intérêts ne conférant pas le contrôle, les éliminations intragroupe, la mise en équivalence "
              "et un tableau des flux de trésorerie, avec export Excel."},
    {"titre": "Tableau de bord",
     "declencheurs": [["tableau", "bord"], ["dashb"], ["graphi"], ["evolut"], ["indicat"]],
     "texte": "Le **Tableau de bord** montre l'évolution de la conformité d'un fichier à l'autre et les indicateurs issus de vos transformations enregistrées."},
    {"titre": "Historique",
     "declencheurs": [["histor"]],
     "texte": "La page **Historique** conserve les résultats de chaque transformation enregistrée (date, société, statut), **sans conserver les balances importées**."},
    {"titre": "Normes IAS/IFRS, IFRIC et plan comptable CGNC",
     "declencheurs": [["page", "norme"], ["catalogue"], ["ifric"], ["plan", "compt"], ["plan", "cgnc"], ["rechercher", "norme"], ["fiche", "norme"]],
     "texte": "La page **Normes IAS/IFRS** a trois onglets : le catalogue des normes (avec leur statut : *Contrôle auto*, *Rappel* ou *Référence*), les interprétations "
              "IFRIC/SIC et le plan comptable CGNC. Vous pouvez rechercher par numéro ou mot-clé et ouvrir une fiche détaillée par norme."},
    {"titre": "Espace client",
     "declencheurs": [["espace", "client"], ["creer", "espace"], ["compte", "entrep"], ["inscri"], ["mot", "passe"], ["connexi"], ["connecter"]],
     "texte": "L'**Espace client** permet à une entreprise de **créer son espace** (nom de l'entreprise et mot de passe d'au moins 8 caractères), de s'y connecter, de **déposer des "
              "documents** (PDF, Excel, CSV, Word), de retrouver la liste de ses dépôts, de les télécharger ou de les supprimer. Chaque espace est séparé des autres et "
              "les mots de passe sont enregistrés sous forme chiffrée. Après 5 échecs de connexion, le compte est bloqué 5 minutes. Version de démonstration : ne déposez "
              "pas de documents confidentiels."},
    {"titre": "Espace admin",
     "declencheurs": [["espace", "admin"], ["page", "admin"], ["onglet", "admin"], ["connecter", "admin"]],
     "texte": "L'**Espace admin** est réservé à l'équipe MaroIFRS, protégé par un mot de passe. Il permet de suivre les entreprises inscrites, de consulter et télécharger les "
              "fichiers déposés et de lire un journal d'audit des connexions et des dépôts."},
    {"titre": "Changer de langue",
     "declencheurs": [["langue"], ["anglais"], ["english"], ["traduc"], ["francais"]],
     "texte": "Le sélecteur de langue, en haut à droite, permet d'afficher l'application en **français** ou en **anglais**. Les données et les calculs ne changent pas."},
    {"titre": "Utiliser MaroIFRS sur mobile",
     "declencheurs": [["mobil"], ["telephon"], ["smartph"], ["tablette"], ["qr"], ["flasher"], ["scanner", "code"]],
     "texte": "MaroIFRS s'adapte aux petits écrans. Lorsque l'application est publiée en ligne, la page **À propos** affiche un **code QR** à scanner avec l'appareil photo "
              "du téléphone pour l'ouvrir directement."},
    {"titre": "Navigation et menu",
     "declencheurs": [["naviga"], ["menu"], ["onglet"], ["bouton", "page"], ["trouver", "page"], ["clavier"]],
     "texte": "En haut de l'écran, le **bandeau défilant** présente tous les onglets (Accueil, Conversion, Résultats, Tableau de bord, Espace client, Espace admin, Normes, "
              "Contrôle fiscal, Calculateurs, Consolidation, Historique, À propos, Contact). Le bouton **Menu** ouvre la liste complète ; les flèches gauche et droite du "
              "clavier changent aussi de page."},
    {"titre": "Confidentialité et fonctionnement hors ligne",
     "declencheurs": [["confiden"], ["securit"], ["donnees", "protege"], ["donnees", "envoy"], ["hors", "ligne"], ["internet"], ["connexion", "internet"],
                      ["donnees", "stock"], ["donnees", "personn"]],
     "texte": "L'application fonctionne **hors ligne** : l'import, les contrôles, la conversion IFRS, la consolidation et les rapports se font sur l'appareil qui l'exécute. "
              "Seules les questions posées à l'assistant peuvent être cherchées sur le web quand une connexion existe ; vos documents et vos chiffres n'y sont jamais envoyés. "
              "Sur la version publique de démonstration, n'importez pas de données réelles de clients."},
    {"titre": "Contacter l'équipe",
     "declencheurs": [["contact"], ["email"], ["mail"], ["joindre"], ["ecrire"], ["suggestion"], ["signaler"]],
     "texte": "Écrivez à **maroifrs@gmail.com** ou ouvrez la page **Contact** : indiquez le type de document importé, la page concernée et le message affiché, pour que nous "
              "puissions vous répondre rapidement."},
    {"titre": "L'équipe et le projet",
     "declencheurs": [["equipe"], ["propos"], ["qui", "cree"], ["qui", "fait"], ["qui", "developpe"], ["auteur"], ["realis"], ["concepteur"]],
     "texte": "MaroIFRS est un projet réalisé dans le module **Consolidation et normes IFRS**. La page **À propos** présente le projet, ses fonctionnalités, ses limites et "
              "l'équipe qui l'a réalisé."},
    {"titre": "Limites de l'outil",
     "declencheurs": [["limite"], ["fiabil"], ["certifi"], ["remplace"], ["expert"], ["responsab"], ["erreur", "outil"], ["precision"]],
     "texte": "MaroIFRS est un **outil d'aide** : il ne remplace ni le texte officiel des normes ni l'avis d'un expert-comptable. Certains retraitements ne sont pas chiffrés "
              "sans informations complémentaires (IFRS 16, IFRS 9, IAS 2, IAS 37, IAS 19, IAS 21). Le taux d'impôt différé est un paramètre à justifier. La page **À propos** "
              "détaille les limites."},
    {"titre": "Unités et montants",
     "declencheurs": [["unite"], ["milliers"], ["devise"], ["dirham"], ["milli"]],
     "texte": "Les montants sont lus et affichés **dans l'unité du document** importé (dirhams, milliers de dirhams…) : l'application ne convertit rien sans le dire et ne "
              "force aucun chiffre."},
    {"titre": "Balance déséquilibrée",
     "declencheurs": [["equilib"], ["desequil"], ["debit", "credit"], ["ecart", "balance"]],
     "texte": "Si le total des débits ne correspond pas au total des crédits, l'application affiche un **diagnostic de l'écart** et ne produit pas de retraitement chiffré tant "
              "que la balance n'est pas corrigée. Elle ne force jamais un montant pour faire équilibrer."},
    {"titre": "Lancer l'application",
     "declencheurs": [["lancer"], ["installer"], ["demarrer"], ["ouvrir", "appli"], ["streamlit"], ["telecharger", "appli"]],
     "texte": "Sur un ordinateur Windows, décompressez le dossier puis double-cliquez sur **lancer.bat** : l'application vérifie ses composants et s'ouvre dans le navigateur "
              "(adresse locale). Si elle est publiée en ligne, il suffit d'ouvrir le lien public."},
    {"titre": "L'assistant MaroIFRS",
     "declencheurs": [["assistant"], ["chatbot"], ["bulle"]],
     "texte": "Je réponds aux questions sur la plateforme (pages, import, rapports, espaces, mobile…) et sur les normes IFRS, le CGNC et la consolidation. Avec une connexion "
              "Internet, je peux aussi chercher sur le web pour les questions de normes ; sans connexion, je réponds à partir de mes documents."},
    {"titre": "Présentation de MaroIFRS",
     "declencheurs": [["sert"], ["objectif"], ["maroifrs"], ["application"], ["plateforme"], ["presentation"], ["fonctionnalit"], ["fonction"]],
     "texte": "MaroIFRS convertit les états de synthèse marocains (**CGNC**) vers les normes **IAS/IFRS**. Il importe vos documents, contrôle leur conformité, passe du résultat "
              "comptable au résultat fiscal, propose des calculateurs (IAS 12, IAS 36), consolide un groupe et génère des rapports PDF et Excel."},
]

_MOTS_APP = ("appli", "platef", "maroi", "outil", "onglet", "bouton", "fonction", "utilis", "page ", "site")

APERCU = ("Je peux vous renseigner sur MaroIFRS : **importer des documents** (Conversion), **comprendre les résultats** et le statut de conformité, les **rapports PDF "
          "et Excel**, le **contrôle fiscal**, les **calculateurs** IAS 12 et IAS 36, la **consolidation**, le **tableau de bord**, l'**Espace client** et l'**Espace admin**, "
          "la **langue**, l'usage sur **mobile**, la **confidentialité** et les **limites** de l'outil. Posez votre question avec vos propres mots.")


def reponse_application(question):
    """Retourne (texte markdown, titre, force) si la question concerne la plateforme ; (None, None, 0) sinon.
    force : longueur du groupe de radicaux qui a déclenché la fiche (1 = indice faible, 2 ou plus = question précise) ; 0 pour l'aperçu général."""
    toks = _tokens(question)
    sont = lambda rad: any(t.startswith(rad) for t in toks)
    meilleur, score = None, 0
    for f in GUIDE:
        s = max((len(g) for g in f["declencheurs"] if all(sont(r) for r in g)), default=0)
        if s > score:
            meilleur, score = f, s
    if meilleur is not None:
        return f"**{meilleur['titre']}**\n\n{meilleur['texte']}", meilleur["titre"], score
    brut = " " + _norm(question) + " "
    if any(m in brut for m in _MOTS_APP):
        return APERCU, "Aperçu", 0
    return None, None, -1

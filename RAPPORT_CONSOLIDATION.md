# MaroIFRS – Rapport de la mission « moteur de conversion et de consolidation » (3 décembre 2026)

## 1. Erreurs détectées (conversion individuelle CGNC → IFRS)
| # | Erreur | Preuve chiffrée (balance fictive) | État |
|---|--------|-----------------------------------|------|
| 1 | Deux états IFRS incohérents dans le même rapport : l'état de situation (IAS 1) gardait les non-valeurs et les provisions réglementées, le bilan consolidé les éliminait | Total actif 1 830 contre 1 770 | Corrigé |
| 2 | Résultat porté au compte 119 ignoré quand les classes 6/7 existent aussi | Bilan déséquilibré de 100 | Corrigé |
| 3 | Provisions pour risques (compte 45) classées en « autres dettes » | 50 en dettes au lieu de provisions | Corrigé |
| 4 | Écarts de conversion marqués « éliminé » alors qu'ils restaient dans les états | – | Statut passé à « à revoir » (IAS 21.28, non chiffré) |
| 5 | Crédit-bail / loyers marqués « reclassé » alors qu'aucun retraitement n'était fait | – | Statut passé à « ajusté » (IFRS 16, non chiffré) |
| 6 | Graphique d'évolution : « Seuil de conformité 80 % » présentait un repère arbitraire comme un seuil de conformité | – | Renommé « Repère indicatif 80 % (pas un seuil de conformité) » |

Limites du moteur de consolidation d'origine (`consolidation_groupe.py`, conservé tel quel) : pas de conversion IFRS par filiale, goodwill partiel uniquement, pas de date d'acquisition, pas de contrôle indirect, pas d'état du résultat global ni des variations des capitaux propres.

## 2. Corrections faites
`app.py` : `etat_situation` aligné sur les retraitements de `etats_consolides` ; résultat bilan = classes 6-7 + compte 119 ; provisions 15 + 45 ; statuts IAS 21 et IFRS 16 ; libellé du repère. Test de non-régression : `tests/test_conversion_individuelle.py`.

## 3. Nouveaux modules
- `moteur_consolidation.py` : moteur complet (conversion IFRS société par société, harmonisation, périmètre et contrôle, IFRS 3, NCI, éliminations, mise en équivalence, états, rapprochements, contrôles, Excel, organigramme).
- Nouvel onglet **Consolidation IFRS détaillée** (page Consolidation) : gestion du groupe (sociétés, participations multi-niveaux, intragroupe, harmonisation, OCI).
- `tests/donnees_groupe.py` (groupe fictif, résultats calculés à la main), `tests/test_moteur_consolidation.py`.

## 4. Formules utilisées
- Actif net identifiable = capitaux propres à l'acquisition + écart de juste valeur (net d'impôt différé)
- NCI à l'acquisition = (1 − i) × actif net identifiable (partiel, IFRS 3.19 b) ou juste valeur saisie (complet, IFRS 3.19 a)
- Goodwill = contrepartie transférée + NCI + juste valeur de l'intérêt antérieur − actif net identifiable (IFRS 3.32) ; négatif = profit d'acquisition signalé
- NCI de clôture = NCI à l'acquisition + (1 − i) × (capitaux propres de clôture − capitaux propres à l'acquisition − amortissement cumulé de l'écart)
- Résultat NCI = (1 − i) × (résultat − dividendes intragroupe reçus − amortissement de l'écart)
- Intérêt économique i = somme (détenteur × % direct) en chaîne, détenteurs consolidés en intégration globale uniquement
- Mise en équivalence = coût + i × (capitaux propres de clôture − capitaux propres à l'acquisition) − dépréciation ; dividendes reçus éliminés du résultat
- Marge interne : résultat −m × (1 − t), impôt différé actif +m × t (IAS 12) ; part du NCI du vendeur imputée
- Titres éliminés contre les capitaux propres **à la date d'acquisition**, jamais ceux de clôture
- Contrôle : > 50 % = présumé (à confirmer), 20-50 % = influence notable (MEE), < 20 % = IFRS 9 ; jamais d'intégration globale automatique

## 5. Résultats des tests (groupe fictif : mère, S1 80 %, S2 60 %, associée A 30 %)
Attendu à la main = obtenu : goodwill 220 (160 + 60) ; valeur MEE 180 ; NCI 440 ; résultat ensemble 641 ; NCI 90 ; groupe 551 ; capitaux propres 2 672 ; réserves 681 ; total actifs 4 062 ; CA 4 100 (milliers de MAD).
Bilan équilibré, rapprochements étape par étape, recalcul indépendant des NCI. Variante goodwill complet (NCI 190) : goodwill 90, NCI 470. Intérêt indirect 80 % × 60 % = 48 %. Données manquantes → blocage. Suite complète : 129 réussis, 0 échec, 3 ignorés (Streamlit absent dans mon environnement).

## 6. Limites (pourquoi on ne reproduit pas exactement des comptes publiés)
- Données non disponibles dans une balance sociale : juste valeurs à l'acquisition, opérations intragroupe, dividendes, OCI, flux de trésorerie, exercice précédent. Sans elles, aucun montant n'est inventé.
- Non traités : conversion de devises (IAS 21), variation de pourcentage et cession en cours d'exercice (blocage explicite), acquisition en cours d'exercice (avertissement), élimination partielle des opérations avec associées (IAS 28.28), amortissement recalculé des marges sur immobilisations.
- Retraitements propres aux sociétés non chiffrés : IFRS 16, IFRS 9, IAS 37 détaillée, IAS 19, IAS 12 complet.
- Tableau des flux de trésorerie : établi (méthode indirecte) dès que l'exercice précédent est lu dans les mêmes PDF ; sinon non établi. État des variations des capitaux propres : solde d'ouverture déduit, sous réserve des autres mouvements.
- Les comptes publiés (ex. Lesieur) sont consolidés en millions de MAD, avec périmètre, évaluations et retraitements propres : un écart avec l'outil n'est pas une erreur de l'outil.
- Aucun pourcentage de « conformité IFRS » n'est présenté : chaque point de contrôle a un statut et une explication.
- Je n'ai pas pu voir l'écran réel (Streamlit absent chez moi) : l'exécution a été vérifiée avec un simulateur, pas visuellement.

## 7. Mise à jour du 3 décembre, 22 h : import depuis les documents et flux de trésorerie
**Ce que les documents publiés contiennent réellement (vérifié sur les 5 liasses)**
- Tableau des titres de participation : % du capital, prix d'acquisition, valeur nette comptable, situation nette et résultat de l'émettrice à la dernière clôture, produits de participation (dividendes). Il est maintenant lu et prérempli (module `titres_participation.py`). Les totaux lus égalent les totaux imprimés pour Lesieur (35 lignes), SBM (5), Managem (21), LafargeHolcim (9). Dari Couspate n'en contient pas : rien n'est inventé.
- Créances et dettes « sur les entreprises liées » : en total seulement, sans la contrepartie, donc non utilisables pour éliminer société par société.
- Ne figurent PAS dans la liasse de la mère : capitaux propres à l'acquisition, juste valeurs, droits de vote, méthode IG / MEE, balance de chaque filiale. Ces données restent à saisir ou à importer depuis d'autres documents (la balance de chaque filiale est indispensable).
- Une consolidation « exacte » d'un groupe coté demande donc : la liasse de la mère, la balance de chaque filiale, et les informations d'acquisition. Avec la seule liasse de la mère, le périmètre proposé est un point de départ, pas une consolidation.

**Exercice précédent et flux de trésorerie**
- Le lecteur ignorait la colonne « exercice précédent » ; il la lit maintenant (`lire_pdf_precedent`). Sur les 5 liasses, la balance N-1 est équilibrée et le résultat N-1 égale celui imprimé (Managem 215 924 925,23 ; SBM 641 929 421,21 ; Lesieur 8 872 574,29 ; LafargeHolcim 1 413 116 647,69 ; Dari 47 339 183,21).
- Tableau des flux (IAS 7, méthode indirecte) = variations entre le bilan consolidé N et le bilan consolidé N-1 reconstitué avec le même périmètre. Contrôle : la variation des flux égale la variation de trésorerie des bilans.
- Limites : investissements, dividendes et cessions sont des flux NETS déduits ; intérêts et impôts payés non séparés ; variations de périmètre incluses dans les postes ; les opérations intragroupe de N-1 doivent être saisies (sinon doubles comptes dans le bilan N-1). Seuls les PDF d'états de synthèse portent les deux exercices.

## 8. Correctif du 03/12 (rapport Lesieur Cristal 2024)
- Tableau de financement : « BESOINS de financement » (pluriel) n'était pas reconnu et la ligne « III. Variation du BFG » (6 184 004) était lue à la place du BFG (587 086 375) ; le tiret du libellé « Trésorerie nette (Actif - Passif) A - B » était lu comme un montant 0. Résultat : deux fausses erreurs et un statut « NON CONFORME » à tort. Corrigé (liasses Lesieur et LafargeHolcim). Statut après correction : CONFORME AVEC RÉSERVES.
- ETIC non détecté quand la liasse n'a pas de titre « ETIC » : les annexes (immobilisations, provisions, titres, créances, dettes, sûretés, engagements) sont désormais reconnues.
- Engagements hors bilan lus : retraites 244 477 489 MAD (IAS 19), avals et cautions 401 635 297 MAD (IAS 37), couvertures de change à terme (IFRS 9 / IFRS 7). Points « à vérifier », aucun montant inventé.
- Contrôle fiscal : plus de conclusion « provision excédentaire » ; écart présenté comme à justifier (réintégrations non saisies).
- Tableau IAS 12 : n'apparaît dans le rapport que si une base fiscale réelle a été saisie (sinon impôt différé = 0 par construction).
- Exercice fiscal : 2026 par défaut, modifiable (liste 2023-2027) ; avant 2026, « Autre taux » et taux à saisir.

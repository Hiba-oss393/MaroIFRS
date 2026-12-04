# MaroIFRS – consignes pour Claude Code

Projet : application Streamlit **MaroIFRS** (conversion CGNC → IAS/IFRS, contrôle, consolidation, rapports) de Hiba EL MAGHAT, étudiante en 4e année Contrôle, Audit et Conseil à l'ENCG Oujda. Elle la présente à des experts-comptables **samedi 5 décembre 2026**. **Gel de l'application : vendredi 4 décembre à 18 h.** Samedi = présentation uniquement. Elle n'est pas développeuse : explique simplement, étape par étape, et donne les commandes exactes.

Réponds en français.

## Lancer et tester
- Lancer : `lancer.bat` (ou `python -m streamlit run app.py`), ouvre http://localhost:8501
- Tests : `python tests/run_tests.py` (ou `lancer_tests.bat`). Doit afficher 0 échec. Après chaque série de modifications, lance-les.
- Streamlit n'est pas toujours installé là où l'on a travaillé avant : trois tests d'interface peuvent être « ignorés ». Ici, sur son ordinateur, ils doivent tourner.
- Vérifie visuellement avec Claude in Chrome (ouvrir localhost:8501) quand c'est possible.

## Règles à ne pas casser
1. **Ne modifie pas la logique comptable** (modules de conversion, contrôle, consolidation, lecteur de liasses). Un test de garde calcule des empreintes de ces modules (couleurs masquées). Si tu dois y toucher, explique pourquoi et mets à jour le test en le documentant.
2. **Palette pétrole et sable** : #0F4C5C, #0A2A33, #D6A85C, #F5F3EE. Vert/rouge uniquement pour les statuts (conforme / non conforme).
3. Les **unités** des documents sont conservées (milliers de MAD restent en milliers) ; ne pas diviser ni multiplier sans détection d'unité (`unites.py`).
4. Si le total débit ≠ total crédit, afficher le diagnostic (`diagnostic_equilibre.py`).
5. **Fonctionnement hors ligne** (sauf l'assistant IA) : polices, images, vidéos dans `assets/` et `static/`. Pas de CDN.
6. Ne jamais forcer des chiffres pour obtenir un rapprochement : afficher l'écart et l'expliquer.
7. Animations réversibles au défilement (descendre = apparaît, remonter = repart). Durées ≤ 0,9 s (un test le vérifie). Un seul `IntersectionObserver` et un seul écouteur `keydown` dans le script de l'interface (un test le vérifie).
8. Avant une grosse modification, fais une copie de sauvegarde du dossier.

## Fichiers clés
- `app.py` : application (pages : accueil, normes, transformation, fiscal, calc, résultats, conso, dashboard, historique, à propos, contact).
- `interface_maroifrs.py` : tout le CSS et le JavaScript de l'interface (bannières photo, carrousel, vidéo d'accueil, animations, navigation).
- `unites.py`, `diagnostic_equilibre.py` : détection d'unités, diagnostic débit/crédit.
- `static/accueil.mp4` + `accueil_poster.jpg` : vidéo d'accueil (servie par `enableStaticServing` dans `.streamlit/config.toml` et `config.toml`).
- `assets/images/` : photos (bannières `bn_*.jpg`, carrousel `image_0*.jpg`), `assets/fonts/` : Inter.
- `tests/` : tests ; `tests/donnees_reelles/` : cinq liasses réelles (Managem, SBM, Lesieur, LafargeHolcim extrait, Dari Couspate).

## Déjà fait
Palette pétrole/sable, plein écran, barre du haut, onglets actifs en blanc, e-mail maroifrs@gmail.com (ouvre Gmail dans une petite fenêtre), IS 2026 automatique, sélecteur d'unité, diagnostic débit/crédit, lecteur de liasses (5 liasses réelles validées au centime : bilan équilibré + résultat net identique à l'imprimé), bannières photo sur les 10 onglets en 3 dispositions (droite, centre, gauche) avec animation réversible, vidéo d'accueil en boucle, carrousel.

## Reste à faire (par priorité)
**Jeudi 3 décembre**
- Accueil : le carrousel et la vidéo ont la même largeur (10 px d'espace de chaque côté), la même hauteur d'écran sous la barre ; le bandeau défilant est **pleine largeur, sans espace gauche/droite**, placé entre les deux avec son propre espace. À vérifier visuellement et corriger si besoin.
- Accueil plus léger avec 3 axes : Analyse, Contrôle, Conseil. Expliquer à quoi sert « Calculateurs » et pourquoi il y a 2 rapports.
- Page À propos : cartes équipe (« étudiante à l'ENCG »), emplacements vides tant que noms/photos/accords ne sont pas fournis.
- Brancher la police Inter (`assets/fonts/`) dans l'interface.

**Vendredi 4 décembre (gel à 18 h)**
- **Un seul rapport PDF et un seul rapport Excel** : présentation CGNC + présentation IAS/IFRS + constats + comptes consolidés ; l'Excel doit être plus soigné.
- Conversion IFRS des comptes sociaux (Lesieur, Managem, SBM, Lafarge, Dari) + rapprochement + comparaison avec les comptes consolidés publiés, écarts expliqués, gestion des unités (sociaux en DH, consolidés Lesieur en millions de MAD). L'application importe uniquement des **comptes sociaux** et produit l'IFRS ; elle n'importe pas de consolidés.
- Assistant IA local d'abord (référentiel IFRS avec sources), version mobile, QR code, déploiement (Streamlit Community Cloud).
- Tests finaux, archive finale à 18 h.

**Seulement si le temps le permet** : espaces Admin/Client minimaux, contrôle fiscal CGNC/IFRS, formulaire de contact par SMTP, normes d'autres pays (en perspective uniquement).

## En attente de la part de Hiba
- Réponse du professeur sur le périmètre de consolidation.
- Noms, photos et accord de l'équipe pour À propos.
- Confirmation de la provenance de la vidéo « Conversion CGNC vers IFRS ».

## Assistant IA (assistant_ia.py, bouton flottant en bas à droite, visible sur toutes les pages, fenêtre de chat)
- Aucune clé. Avec Internet : recherche web (DuckDuckGo HTML, repli API Wikipédia fr ; sources fiables classées d'abord), réponse = extraits + liens, ENREGISTRÉE dans donnees_assistant/memoire_assistant.json. Sans Internet : réponse enregistrée, sinon fiches/référentiel locaux, sinon « Pas de réponse disponible. ».
- Seule la question part en ligne, jamais une balance. La recherche web n'a pas pu être testée en réel (tests avec réponses simulées) ; le format HTML de DuckDuckGo peut changer.

## Accès mobile (mobile_qr.py, GUIDE_DEPLOIEMENT.md)
- Le QR est généré hors ligne (reportlab) et n'apparaît dans « À propos » que si une adresse https est configurée (MAROIFRS_URL, secrets Streamlit ou adresse_publique.txt). generer_qr.bat crée qr_maroifrs.png/.svg. Le déploiement (GitHub + Streamlit Community Cloud) reste à faire par l'utilisatrice.

## Espaces client / admin et nouvel en-tête (4 déc.)
- Module espaces.py : comptes entreprise (PBKDF2, verrouillage 5 essais), dépôts dans donnees_espaces/ (ignoré par Git), espace admin (secret ADMIN_PASSWORD ou création à la première ouverture), journal d'audit.
- En-tête : barre d'onglets défilante (container key="onglets") entre le logo et la langue ; le menu ☰ garde toutes les pages + groupe « Espaces ».
- Accueil : bandeau des fonctionnalités retiré ; bloc vidéo (key="hero") en bas de page, bord à bord, hauteur max(100vh, 700px) ; vidéo de secours depuis GitHub si static/ n'est pas servi.

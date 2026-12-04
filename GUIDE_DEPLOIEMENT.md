# Mettre MaroIFRS en ligne (accès téléphone) — guide simple

But : obtenir une adresse web (https://...) pour ouvrir MaroIFRS sur un téléphone, et un code QR à montrer pendant la présentation.
Durée : 20 à 30 minutes. À faire AVANT samedi, avec une bonne connexion.

## À savoir avant de commencer
- L'adresse sera publique : toute personne qui la connaît peut utiliser l'application. N'y mettez jamais de données réelles de clients.
- Le service gratuit (Streamlit Community Cloud) met l'application en veille après quelques jours sans visite : ouvrez-la 10 minutes avant la présentation.
- Sur ce service, les réponses enregistrées de l'assistant et l'historique sont effacés à chaque redémarrage. Hors ligne, sur votre PC, ils restent.
- Gardez de toute façon la version locale (lancer.bat) comme solution de secours pour samedi.

## Étapes
1. Créez un compte gratuit sur https://github.com (si vous n'en avez pas).
2. Créez un dépôt (« New repository ») nommé `maroifrs`, en **Public** (obligatoire pour la formule gratuite).
3. Dézippez MaroIFRS, puis dans le dépôt : « Add file » > « Upload files » et glissez TOUT le contenu du dossier MaroIFRS (app.py, les .py, les .json, les dossiers
   static, assets, .streamlit, requirements.txt...). Le dossier `tests` n'est pas nécessaire. Cliquez « Commit changes ».
4. Allez sur https://share.streamlit.io et connectez-vous avec GitHub.
5. « Create app » > choisissez le dépôt `maroifrs`, la branche `main`, le fichier principal `app.py`. Dans « App URL », choisissez un nom court (par exemple `maroifrs`).
6. Cliquez « Deploy ». La première installation prend 5 à 10 minutes.
7. Quand l'application s'ouvre, copiez l'adresse (par exemple https://maroifrs.streamlit.app).
8. Collez cette adresse dans le fichier `adresse_publique.txt` de votre dossier local (ou dans le dépôt GitHub) : le code QR apparaît alors dans la page « À propos ».
9. Pour une image du code QR à mettre dans votre présentation : double-cliquez `generer_qr.bat`, collez l'adresse. Le fichier `qr_maroifrs.png` est créé.

## Si le déploiement échoue
- Message « resource limits » ou application qui redémarre sans cesse : ouvrez `requirements.txt` sur GitHub et supprimez la ligne `rapidocr-onnxruntime`
  (c'est le lecteur de photos de factures, très lourd). Le reste de l'application fonctionne ; seule la lecture des photos et des scans est désactivée.
- Message « ModuleNotFoundError » : le nom du module manquant est à ajouter dans `requirements.txt`, une ligne par module.
- Page blanche après le déploiement : attendez 1 minute et actualisez (F5).

## Après le déploiement
- Testez sur votre téléphone : accueil, une page de calcul avec un fichier de démonstration, le bouton de l'assistant en bas à droite.
- Testez le code QR avec l'appareil photo d'un autre téléphone.

# Parions sur l'annonce ! — Anto & Clem

Petite appli Streamlit pour parier en famille sur la grande annonce d'**Anto et Clem** le **28 décembre à 19h00**.

**Les votes restent strictement secrets avant l'annonce** : seul l'administrateur peut consulter les pronostics en direct, clore les paris, puis révéler la vraie annonce et le classement à tout le monde !

## Fonctionnalités

- Compte à rebours en direct jusqu'au 28 décembre 2026 à 19h00 (heure de Paris)
- 10 pronostics sélectionnables en un clic + une carte **« Autre théorie »** + un champ libre pour ajouter une précision
- Vote nominatif par prénom (modifiable tant que les paris sont ouverts)
- **Confidentialité avant l'annonce** : après son vote, un invité ne voit que la confirmation de son propre pari et le nombre total de participants
- **Espace administrateur** protégé par mot de passe :
  - Aperçu confidentiel des résultats, du détail par prénom et des théories bonus (+ export CSV)
  - Bouton pour **clore / rouvrir** les paris
  - Sélection de la **vraie annonce** (option officielle ou texte libre) et bouton **« Révéler à tous »** (persistant)
  - Bouton **« Remettre en secret »** si besoin après un test
- **Après la révélation** : verdict officiel, tableau des gagnants, sondage complet et théories bonus visibles par tous
- Stockage persistant via **Google Sheets** (onglets `Votes` et `Config` créés automatiquement), avec fallback local automatique en mode démo

## Lancer en local

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

Sans `.streamlit/secrets.toml`, l'appli tourne en mode local (`data/votes.json` et `data/state.json`, ignorés par git) avec le mot de passe admin de démo **`demo-admin`**.

## Configurer Google Sheets & l'admin (recommandé pour Streamlit Cloud)

1. Crée une **Google Sheet** vide (par ex. `Parions Mariage - Votes`).
2. Dans **Google Cloud Console** :
   - Crée (ou choisis) un projet gratuit.
   - Active les APIs **Google Sheets API** et **Google Drive API**.
   - Va dans **IAM et administration → Comptes de service** → crée un compte de service.
   - Dans l'onglet **Clés**, crée une clé au format **JSON** et télécharge-la.
3. Partage ta Google Sheet en mode **Éditeur** avec l'adresse `client_email` du compte de service.
4. Copie `.streamlit/secrets.toml.example` (ou colle son contenu dans **Streamlit Community Cloud → App Settings → Secrets**) et remplis :
   - `[admin] password` : **ton mot de passe admin secret** (obligatoire en ligne)
   - `[gsheets] spreadsheet_url` : l'URL de ta Google Sheet
   - `[gcp_service_account]` : les valeurs du fichier JSON téléchargé

> ⚠️ Ne commite jamais ton fichier JSON ni `.streamlit/secrets.toml` dans le repo Git (ils sont déjà dans `.gitignore`).

## Déployer sur Streamlit Community Cloud

1. Va sur [share.streamlit.io](https://share.streamlit.io) et connecte-toi avec GitHub (`Gregoire-Bidault`).
2. Clique sur **Create app** → repo `Gregoire-Bidault/parions-mariage`, branche `main`, fichier principal `app.py`.
3. Ouvre **Advanced settings → Secrets**, colle ta configuration TOML (`[admin]`, `[gsheets]`, `[gcp_service_account]`), puis clique sur **Deploy!**

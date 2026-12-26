# Vélo'v Lyon : pipeline ELT et prévision des tensions à +1 h

Les camions de régulation doivent agir **avant** qu'une station soit vide ou pleine. Ce projet collecte
l'état du réseau toutes les 15 minutes, le modélise avec dbt + DuckDB, prévoit les tensions dans
l'heure avec LightGBM, et les montre sur une carte avec un copilote IA.

```
API GBFS ─> collecte.py ─> Parquet (branche data) ─> dbt + DuckDB ─> LightGBM ─> latest.parquet ─> Streamlit + agent
            └──────────── GitHub Actions, toutes les 15 min ───────────────────┘
```

## Essayer en local (données fictives, sans attendre)

```bash
pip install -r requirements.txt
export VELOV_DATA=$PWD/data_demo VELOV_DB=$PWD/data_demo/demo.duckdb
python simuler.py
(cd dbt && dbt build --profiles-dir . --vars "{chemin_brut: '$VELOV_DATA/raw/*/*.parquet'}")
python train.py
python predict.py
streamlit run app.py
```

Sous Windows (PowerShell) : `$env:VELOV_DATA="$PWD\data_demo"; $env:VELOV_DB="$PWD\data_demo\demo.duckdb"`,
et remplacer `$VELOV_DATA` par `$env:VELOV_DATA` dans la commande dbt.

**Les scores obtenus sur ces données n'ont aucune valeur** : elles sont inventées pour tester la chaîne.

## Mettre en ligne

1. Créer un dépôt GitHub **public** et y pousser ce dossier sur `main`. En privé, 96 exécutions par jour
   dépassent les 2 000 minutes mensuelles du forfait gratuit.
2. Onglet *Actions* : lancer « Collecte et prévision » à la main une première fois. La branche `data`
   est créée automatiquement.
3. Attendre. L'entraînement démarre seul à partir de 3 jours d'historique ; compter 2 à 3 semaines
   pour que le modèle connaisse les jours de semaine et les week-ends.
4. Sur [Streamlit Community Cloud](https://share.streamlit.io) : choisir le dépôt et `app.py`, puis dans *Secrets* :

```toml
DATA_URL = "https://raw.githubusercontent.com/<compte>/<depot>/data/predictions/latest.parquet"
GROQ_API_KEY = "..."   # ou MISTRAL_API_KEY
```

Ne jamais écrire une clé dans le code.

## Données et choix

| Élément | Choix |
|---|---|
| Source | Flux GBFS Vélo'v (`station_information`, `station_status`), Licence Ouverte 2.0 |
| Cible « pénurie » | moins de 10 % de vélos à un moment de l'heure suivante |
| Cible « saturation » | moins de 10 % de bornettes libres à un moment de l'heure suivante |
| Arrondissement | **déduit du numéro de station** (2002 → Lyon 2, 10xxx → Villeurbanne) : absent des flux |
| Secteurs | cercles approximatifs, modifiables dans `dbt/seeds/secteurs.csv` |
| Évaluation | découpage dans le temps (20 % les plus récents), comparé à une règle simple |

À regarder dans `models/metriques.json` (branche `data`) : la ligne `pas_encore_en_tension`. Prévoir
qu'une station déjà vide le restera est facile ; l'intérêt est d'anticiper les autres.

## Limites

- GitHub Actions peut retarder ou sauter des exécutions : il y aura des trous.
- GitHub désactive les tâches planifiées d'un dépôt public après 60 jours sans activité.
- L'historique grossit à chaque collecte ; au-delà de quelques mois, compacter les fichiers.
- Ni la météo, ni les vacances, ni les camions déjà passés ne sont pris en compte.
- L'agent propose ; il ne déclenche rien. Un régulateur vérifie et décide.

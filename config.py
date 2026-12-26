"""Chemins communs. VELOV_DATA permet de travailler sur des données de démonstration."""
import os
from pathlib import Path

RACINE = Path(__file__).resolve().parent
DATA = Path(os.environ.get("VELOV_DATA", RACINE / "data")).resolve()
BRUT = DATA / "raw"
MODELES = DATA / "models"
PREDICTIONS = DATA / "predictions" / "latest.parquet"
BASE = Path(os.environ.get("VELOV_DB", RACINE / "velov.duckdb")).resolve()

VARIABLES = [
    "velos", "places", "capacite", "taux_velos", "taux_places", "variation_30min",
    "minute_du_jour", "jour_semaine", "arrondissement_code", "station_id", "velos_electriques",
]
CATEGORIELLES = ["arrondissement_code", "station_id"]

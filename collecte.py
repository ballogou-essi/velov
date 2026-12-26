"""Étape 1 : un instantané du réseau Vélo'v (station_information + station_status) en Parquet."""
import os
from datetime import datetime, timezone

import pandas as pd
import requests

from config import BRUT

DECOUVERTE = os.environ.get(
    "GBFS_URL", "https://api.cyclocity.fr/contracts/lyon/gbfs/gbfs.json"
)


def lire_json(url: str) -> dict:
    for essai in range(3):
        try:
            reponse = requests.get(url, timeout=20)
            reponse.raise_for_status()
            return reponse.json()
        except (requests.RequestException, ValueError):
            if essai == 2:
                raise


def adresses_des_flux(decouverte: dict) -> dict:
    langues = decouverte["data"]
    flux = (langues.get("fr") or next(iter(langues.values())))["feeds"]
    return {f["name"]: f["url"] for f in flux}


def fusionner(information: dict, statut: dict, instant: datetime) -> pd.DataFrame:
    infos = {s["station_id"]: s for s in information["data"]["stations"]}
    lignes = []
    for s in statut["data"]["stations"]:
        i = infos.get(s["station_id"])
        if i is None:
            continue
        types = {t["vehicle_type_id"]: t["count"] for t in s.get("vehicle_types_available", [])}
        lignes.append({
            "collecte_utc": instant,
            "station_id": int(s["station_id"]),
            "nom": i.get("name") or "",
            "adresse": i.get("address") or "",
            "latitude": float(i.get("lat") or 0),
            "longitude": float(i.get("lon") or 0),
            "capacite": int(i.get("capacity") or 0),
            "velos": int(s.get("num_bikes_available") or 0),
            "velos_mecaniques": int(types.get("mechanical", 0)),
            "velos_electriques": int(types.get("electrical", 0)),
            "places": int(s.get("num_docks_available") or 0),
            "installee": bool(s.get("is_installed")),
            "en_location": bool(s.get("is_renting")),
            "en_retour": bool(s.get("is_returning")),
            "remontee_utc": datetime.fromtimestamp(s.get("last_reported") or 0, tz=timezone.utc),
        })
    return pd.DataFrame(lignes)


def enregistrer(tableau: pd.DataFrame, instant: datetime):
    dossier = BRUT / f"date={instant:%Y-%m-%d}"
    dossier.mkdir(parents=True, exist_ok=True)
    chemin = dossier / f"{instant:%H%M%S}.parquet"
    tableau.to_parquet(chemin, index=False, compression="zstd")
    return chemin


def main():
    flux = adresses_des_flux(lire_json(DECOUVERTE))
    instant = datetime.now(timezone.utc).replace(microsecond=0)
    tableau = fusionner(
        lire_json(flux["station_information"]), lire_json(flux["station_status"]), instant
    )
    # Un flux vide ou tronqué ne doit pas entrer dans l'historique.
    if len(tableau) < 100:
        raise SystemExit(f"Seulement {len(tableau)} stations reçues : collecte rejetée.")
    print(f"{len(tableau)} stations -> {enregistrer(tableau, instant)}")


if __name__ == "__main__":
    main()

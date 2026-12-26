"""Données FICTIVES pour tester la chaîne sans attendre. Ne jamais en tirer de résultat."""
from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd

import collecte
from config import BRUT


def main(jours: int = 8, stations: int = 120):
    if "demo" not in str(BRUT):
        raise SystemExit("Par sécurité : définissez VELOV_DATA=data_demo avant de simuler.")
    alea = np.random.default_rng(42)
    ids = np.array([1000 * a + n for a in (1, 2, 3, 6, 7) for n in range(1, stations // 6 + 1)]
                   + [10000 + n for n in range(1, stations // 6 + 1)])
    n = len(ids)
    capacite = alea.integers(12, 35, n)
    lat = 45.758 + alea.normal(0, 0.012, n)
    lon = 4.845 + alea.normal(0, 0.015, n)
    sens = alea.choice([-1.0, 1.0], n)  # quartier résidentiel ou pôle d'emploi
    velos = capacite * 0.5
    fin = datetime.now(timezone.utc).replace(second=0, microsecond=0)
    instant = fin - timedelta(days=jours)
    while instant <= fin:
        heure = instant.hour + instant.minute / 60 + 1
        flux = np.exp(-(heure - 8.5) ** 2) - np.exp(-(heure - 18) ** 2)
        velos = np.clip(velos + sens * flux * 2.5 + alea.normal(0, 1.2, n)
                        + 0.02 * (capacite * 0.5 - velos), 0, capacite)
        v = velos.round().astype(int)
        collecte.enregistrer(pd.DataFrame({
            "collecte_utc": instant, "station_id": ids,
            "nom": [f"DEMO {i}" for i in ids], "adresse": "", "latitude": lat, "longitude": lon,
            "capacite": capacite, "velos": v, "velos_mecaniques": v // 2,
            "velos_electriques": v - v // 2, "places": capacite - v,
            "installee": True, "en_location": True, "en_retour": True, "remontee_utc": instant,
        }), instant)
        instant += timedelta(minutes=15)
    print(f"Données fictives écrites dans {BRUT}")


if __name__ == "__main__":
    main()

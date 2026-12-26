"""Applique les modèles au dernier instantané et écrit le fichier lu par la carte et l'agent."""
import duckdb
import lightgbm as lgb

from config import BASE, MODELES, PREDICTIONS, VARIABLES

REQUETE = """
select f.*, d.nom, d.arrondissement, d.secteur, d.latitude, d.longitude, t.etat
from ml_features f
join dim_stations d using (station_id)
join mart_stations_tension t using (station_id, ts_utc)
where f.ts_utc = (select max(ts_utc) from ml_features)
"""


def main():
    with duckdb.connect(str(BASE), read_only=True) as con:
        actuel = con.sql(REQUETE).df()
    for nom in ("penurie", "saturation"):
        chemin = MODELES / f"{nom}.txt"
        if chemin.exists():
            actuel[f"p_{nom}"] = lgb.Booster(model_file=str(chemin)).predict(actuel[VARIABLES])
        else:
            actuel[f"p_{nom}"] = float("nan")  # pas encore de modèle : la carte montre l'état actuel
    PREDICTIONS.parent.mkdir(parents=True, exist_ok=True)
    actuel.drop(columns=["cible_penurie", "cible_saturation"]).to_parquet(PREDICTIONS, index=False)
    print(f"{len(actuel)} stations -> {PREDICTIONS}")


if __name__ == "__main__":
    main()

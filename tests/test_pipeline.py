from datetime import datetime, timezone

import pandas as pd

import agent
import collecte


def test_fusion_des_deux_flux():
    info = {"data": {"stations": [{"station_id": "2002", "name": "BELLECOUR", "lat": 45.75,
                                   "lon": 4.83, "capacity": 40}]}}
    statut = {"data": {"stations": [
        {"station_id": "2002", "num_bikes_available": 5, "num_docks_available": 35,
         "vehicle_types_available": [{"vehicle_type_id": "electrical", "count": 5}],
         "is_installed": True, "is_renting": True, "is_returning": True,
         "last_reported": 1798000000},
        {"station_id": "9999"},  # inconnue : ignorée
    ]}}
    t = collecte.fusionner(info, statut, datetime.now(timezone.utc))
    assert len(t) == 1
    assert (t.velos[0], t.velos_electriques[0], t.velos_mecaniques[0]) == (5, 5, 0)


def test_outil_de_l_agent():
    p = pd.DataFrame({
        "nom": ["A", "B", "C"], "secteur": ["Part-Dieu", "Presqu'île", "Part-Dieu"],
        "arrondissement": ["Lyon 3", "Lyon 2", "Lyon 3"], "velos": [0, 1, 9],
        "places": [20, 19, 11], "capacite": [20, 20, 20],
        "p_penurie": [0.9, 0.8, 0.1], "p_saturation": [0.0, 0.0, 0.0],
    })
    assert [s["nom"] for s in agent.stations_a_risque(p, "penurie", "part dieu")] == ["A"]
    assert [s["nom"] for s in agent.stations_a_risque(p, "penurie", "Presqu'ile")] == ["B"]
    assert agent.stations_a_risque(p, "saturation") == []

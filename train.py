"""Étape 3 : deux modèles LightGBM (pénurie et saturation à +1 h), évalués dans le temps."""
import json

import duckdb
import lightgbm as lgb
import pandas as pd
from sklearn.metrics import average_precision_score, brier_score_loss

from config import BASE, CATEGORIELLES, MODELES, VARIABLES

CIBLES = {"penurie": ("cible_penurie", "taux_velos"), "saturation": ("cible_saturation", "taux_places")}
JOURS_MINIMUM = 3
PARAMETRES = dict(
    objective="binary", learning_rate=0.03, num_leaves=31, min_data_in_leaf=200,
    feature_fraction=0.9, lambda_l2=5.0, verbosity=-1, seed=42, num_threads=2,
)


def decouper(donnees: pd.DataFrame):
    """Passé pour apprendre, 20 % les plus récents pour tester, avec 65 min d'écart."""
    debut, fin = donnees.ts_utc.min(), donnees.ts_utc.max()
    coupure = debut + (fin - debut) * 0.8
    ecart = pd.Timedelta(minutes=65)
    return donnees[donnees.ts_utc < coupure - ecart], donnees[donnees.ts_utc >= coupure]


def jeu(donnees, cible):
    return lgb.Dataset(donnees[VARIABLES], donnees[cible], categorical_feature=CATEGORIELLES)


def evaluer(y, proba, reference):
    if y.nunique() < 2:
        return None
    return {
        "lignes": int(len(y)),
        "frequence": float(y.mean()),
        "pr_auc_modele": float(average_precision_score(y, proba)),
        "pr_auc_reference": float(average_precision_score(y, reference)),
        "brier_modele": float(brier_score_loss(y, proba)),
    }


def entrainer(donnees: pd.DataFrame, nom: str):
    cible, taux = CIBLES[nom]
    donnees = donnees.dropna(subset=[cible])
    appris, test = decouper(donnees)
    if appris[cible].nunique() < 2 or test.empty:
        raise SystemExit(f"{nom} : pas assez de cas différents pour apprendre.")
    modele = lgb.train(PARAMETRES, jeu(appris, cible), num_boost_round=300)
    proba = pd.Series(modele.predict(test[VARIABLES]), index=test.index)
    reference = 1 - test[taux]  # règle simple : plus c'est vide (ou plein), plus c'est risqué
    pas_encore = test[taux] >= 0.10  # le cas utile : la station n'est pas encore en tension
    mesures = {
        "toutes": evaluer(test[cible], proba, reference),
        "pas_encore_en_tension": evaluer(test[cible][pas_encore], proba[pas_encore], reference[pas_encore]),
    }
    # modèle final réentraîné sur tout l'historique
    final = lgb.train(PARAMETRES, jeu(donnees, cible), num_boost_round=300)
    return final, mesures


def main():
    with duckdb.connect(str(BASE), read_only=True) as con:
        donnees = con.sql("select * from ml_features").df()
    jours = (donnees.ts_utc.max() - donnees.ts_utc.min()).total_seconds() / 86400
    if jours < JOURS_MINIMUM:
        print(f"Historique de {jours:.1f} j (< {JOURS_MINIMUM} j) : entraînement reporté.")
        return
    MODELES.mkdir(parents=True, exist_ok=True)
    bilan = {"jours_historique": round(jours, 1)}
    for nom in CIBLES:
        modele, bilan[nom] = entrainer(donnees, nom)
        modele.save_model(str(MODELES / f"{nom}.txt"))
    (MODELES / "metriques.json").write_text(json.dumps(bilan, indent=2))
    print(json.dumps(bilan, indent=2))


if __name__ == "__main__":
    main()

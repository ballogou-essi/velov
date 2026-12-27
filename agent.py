"""Étape 4 : copilote de régulation. Il lit les prévisions, propose, et n'exécute aucune action."""
import json
import os
import unicodedata

import pandas as pd
import requests

FOURNISSEURS = {
    "groq": ("https://api.groq.com/openai/v1/chat/completions", "openai/gpt-oss-120b"),
    "mistral": ("https://api.mistral.ai/v1/chat/completions", "mistral-small-latest"),
}
SEUIL = 0.5
CONSIGNE = (
    "Tu assistes les régulateurs Vélo'v. Réponds en français, brièvement. "
    "Appelle l'outil pour obtenir les chiffres et n'en invente aucun. "
    "Les probabilités concernent l'heure qui suit l'instantané. "
    "Tu proposes des interventions ; la décision revient au régulateur."
)
OUTIL = {
    "type": "function",
    "function": {
        "name": "stations_a_risque",
        "description": "Stations les plus à risque dans l'heure qui vient.",
        "parameters": {
            "type": "object",
            "properties": {
                "risque": {"type": "string", "enum": ["penurie", "saturation"]},
                "zone": {
                    "type": "string",
                    "description": "Secteur (Part-Dieu, Presqu'île, Gerland, Villeurbanne) ou arrondissement (Lyon 3). Vide = tout le réseau.",
                },
                "nombre": {"type": "integer"},
            },
            "required": ["risque"],
        },
    },
}


def simplifier(texte: str) -> str:
    sans_accent = unicodedata.normalize("NFKD", texte).encode("ascii", "ignore").decode()
    return "".join(c for c in sans_accent.lower() if c.isalnum())


def stations_a_risque(predictions: pd.DataFrame, risque: str, zone: str = "", nombre: int = 8) -> list:
    if risque not in ("penurie", "saturation"):
        raise ValueError("risque doit valoir penurie ou saturation")
    t = predictions
    if zone:
        z = simplifier(zone)
        t = t[(t.secteur.map(simplifier) == z) | (t.arrondissement.map(simplifier) == z)]
    colonne = f"p_{risque}"
    t = t.dropna(subset=[colonne]).nlargest(max(1, min(int(nombre), 20)), colonne)
    t = t[t[colonne] >= SEUIL]
    champs = ["nom", "secteur", "arrondissement", "velos", "places", "capacite", colonne]
    return json.loads(t[champs].round(2).to_json(orient="records"))


def bulletin_sans_ia(predictions: pd.DataFrame, zone: str = "") -> str:
    if predictions.p_penurie.isna().all():
        return "Aucun modèle entraîné pour le moment : pas de prévision disponible."
    lignes = []
    for risque, titre, action in (
        ("penurie", "Pénuries probables", "apporter des vélos"),
        ("saturation", "Saturations probables", "retirer des vélos"),
    ):
        lignes.append(f"**{titre}** ({action})")
        stations = stations_a_risque(predictions, risque, zone, 5)
        lignes += [
            f"- {s['nom']} : {s['velos']} vélos, {s['places']} places, risque {s['p_' + risque]:.0%}"
            for s in stations
        ] or ["- aucune au-dessus de 50 %"]
    return "\n".join(lignes)


def repondre(question: str, predictions: pd.DataFrame, cle: str, fournisseur: str = "groq") -> str:
    if predictions.p_penurie.isna().all():
        return "Aucun modèle entraîné pour le moment : je ne peux pas encore prévoir les risques."
    url, modele = FOURNISSEURS[fournisseur]
    modele = os.environ.get("LLM_MODEL", modele)
    messages = [{"role": "system", "content": CONSIGNE}, {"role": "user", "content": question}]
    for _ in range(4):
        reponse = requests.post(
            url,
            headers={"Authorization": f"Bearer {cle}"},
            json={"model": modele, "messages": messages, "tools": [OUTIL], "temperature": 0.2},
            timeout=60,
        )
        reponse.raise_for_status()
        message = reponse.json()["choices"][0]["message"]
        appels = message.get("tool_calls")
        if not appels:
            return message.get("content") or ""
        messages.append({"role": "assistant", "content": message.get("content") or "", "tool_calls": appels})
        for appel in appels:
            try:
                resultat = stations_a_risque(predictions, **json.loads(appel["function"]["arguments"]))
            except (ValueError, TypeError) as erreur:
                resultat = {"erreur": str(erreur)}
            messages.append({
                "role": "tool",
                "tool_call_id": appel["id"],
                "content": json.dumps(resultat, ensure_ascii=False),
            })
    return "Je n'ai pas pu conclure. Reformulez la question."

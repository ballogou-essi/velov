"""Carte des stations à risque à +1 h et copilote de régulation."""
import io
import os

import pandas as pd
import pydeck as pdk
import requests
import streamlit as st

import agent
from config import PREDICTIONS

st.set_page_config(page_title="Vélo'v : tensions à +1 h", layout="wide")


def secret(nom: str) -> str:
    try:
        return st.secrets.get(nom, "") or os.environ.get(nom, "")
    except FileNotFoundError:
        return os.environ.get(nom, "")


@st.cache_data(ttl=300)
def charger(url: str) -> pd.DataFrame:
    if url:
        reponse = requests.get(url, timeout=20)
        reponse.raise_for_status()
        return pd.read_parquet(io.BytesIO(reponse.content))
    return pd.read_parquet(PREDICTIONS)


try:
    donnees = charger(secret("DATA_URL"))
except (OSError, requests.RequestException):
    st.error("Aucune prévision disponible. Lancez predict.py ou renseignez DATA_URL.")
    st.stop()

instant = donnees.ts_lyon.max()
age = (pd.Timestamp.now(tz="Europe/Paris").tz_localize(None) - instant).total_seconds() / 60
st.title("Vélo'v Lyon : tensions dans l'heure qui vient")
st.caption(f"Instantané du {instant:%d/%m/%Y à %H:%M} (heure de Lyon)")
if age > 45:
    st.warning(f"Données vieilles de {age:.0f} minutes : la prévision n'est plus fiable.")

zones = ["Tout le réseau"] + sorted(set(donnees.secteur) - {"Autre"}) + sorted(set(donnees.arrondissement))
zone = st.selectbox("Zone", list(dict.fromkeys(zones)))
zone = "" if zone == "Tout le réseau" else zone
vue = donnees if not zone else donnees[(donnees.secteur == zone) | (donnees.arrondissement == zone)]
vue = vue.copy()


def couleur(s):
    if s.p_penurie >= agent.SEUIL or s.etat == "VIDE":
        return [214, 39, 40]
    if s.p_saturation >= agent.SEUIL or s.etat == "SATUREE":
        return [31, 90, 200]
    return [90, 170, 90]


vue["couleur"] = vue.apply(couleur, axis=1)
vue["info"] = vue.apply(
    lambda s: f"{s.nom}\n{s.velos} vélos, {s.places} places"
    + ("" if pd.isna(s.p_penurie) else f"\npénurie {s.p_penurie:.0%}, saturation {s.p_saturation:.0%}"),
    axis=1,
)
st.pydeck_chart(pdk.Deck(
    map_style=None,
    initial_view_state=pdk.ViewState(latitude=45.758, longitude=4.85, zoom=11.8),
    layers=[pdk.Layer("ScatterplotLayer", vue[["longitude", "latitude", "couleur", "info"]],
                      get_position="[longitude, latitude]", get_fill_color="couleur",
                      get_radius=60, pickable=True)],
    tooltip={"text": "{info}"},
))
st.caption("Rouge : vide ou pénurie probable. Bleu : pleine ou saturation probable. Vert : normal.")

st.subheader("Bulletin de régulation")
st.markdown(agent.bulletin_sans_ia(donnees, zone))

st.subheader("Copilote")
fournisseur = "mistral" if secret("MISTRAL_API_KEY") else "groq"
cle = secret("MISTRAL_API_KEY") or secret("GROQ_API_KEY")
if not cle:
    st.info("Ajoutez GROQ_API_KEY ou MISTRAL_API_KEY dans les secrets pour activer le copilote.")
else:
    question = st.chat_input("Quelles stations autour de la Part-Dieu risquent la saturation ?")
    if question:
        st.chat_message("user").write(question)
        try:
            st.chat_message("assistant").write(agent.repondre(question, donnees, cle, fournisseur))
        except requests.RequestException:
            st.error("Le service IA ne répond pas. Réessayez dans un instant.")

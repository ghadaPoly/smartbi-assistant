import streamlit as st
import requests
import plotly.io as pio
import os

BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")

st.title("SmartBI Assistant")
st.caption("Posez une question sur vos données de ventes en langage naturel")

question = st.text_input("Votre question :", placeholder="Quel est le produit le plus vendu en région Nord ?")

if st.button("Analyser") and question:
    with st.spinner("Analyse en cours..."):
        try:
            response = requests.post(f"{BACKEND_URL}/ask", json={"question": question}, timeout=60)
            response.raise_for_status()
            result = response.json()

            st.subheader("Explication")
            st.write(result["explanation"])

            with st.expander("Voir la requête SQL générée"):
                st.code(result["sql_generated"], language="sql")

            st.subheader("Données")
            st.dataframe(result["data"])

            if result["chart"]:
                fig = pio.from_json(result["chart"])
                st.plotly_chart(fig)
        except Exception as e:
            st.error(f"Erreur: {e}")
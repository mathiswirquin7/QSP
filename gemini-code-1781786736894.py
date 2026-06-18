import streamlit as st
import pandas as pd
import json
import plotly.express as px
import numpy as np

# 1. Chargement de la configuration dynamique
def load_config():
    with open("config.json", "r", encoding="utf-8") as f:
        return json.load(f)

config = load_config()

# Configuration de la page Web
st.set_page_config(page_title="MSP - Conditionnement Savon", layout="wide")
st.title("📊 Contrôle Qualité MSP - Ligne de Conditionnement")
st.markdown("*Développement d'un outil web de contrôle qualité paramétrable*")

# --- BARRE LATÉRALE : PARAMÉTRAGE ---
st.sidebar.header("⚙️ Configuration")

# Sélection du format (Exigence L2 : gère le changement de format)
format_choisi = st.sidebar.selectbox(
    "Sélectionner le format de flacon :", 
    list(config["formats"].keys())
)

# Récupération des données du JSON pour le format choisi
specs = config["formats"][format_choisi]
cible = specs["volume_nominal"]
lsl = specs["limite_inf"]  # Limite Inférieure de Spécification
usl = specs["limite_sup"]  # Limite Supérieure de Spécification

st.sidebar.subheader("Spécifications Actuelles")
st.sidebar.info(f"**Format :** {format_choisi}\n\n**Cible :** {cible} mL\n\n**LSL :** {lsl} mL\n\n**USL :** {usl} mL")

# Outil pour la soutenance : Simulation d'une dérive de procédé en direct
st.sidebar.subheader("🧪 Mode Soutenance (Simulation)")
simuler_derive = st.sidebar.checkbox("Simuler une dérive du procédé")

# --- SIMULATION DES DONNÉES DE PRODUCTION ---
# Génération de 30 échantillons autour de la cible
np.random.seed(42)
nb_points = 30
pente_derive = 0.4 if simuler_derive else 0.0

# Calcul des volumes mesurés (avec dérive linéaire si cochée)
volumes = np.random.normal(loc=cible, scale=1.2, size=nb_points) + (np.arange(nb_points) * pente_derive)

df = pd.DataFrame({
    "Numéro Échantillon": range(1, nb_points + 1),
    "Volume (mL)": volumes
})

# --- CALCULS STATISTIQUES (MSP) ---
moyenne = df["Volume (mL)"].mean()
ecart_type = df["Volume (mL)"].std()

# Formules de Capabilité Procédé
if ecart_type > 0:
    cp = (usl - lsl) / (6 * ecart_type)
    cpk = min((usl - moyenne) / (3 * ecart_type), (moyenne - lsl) / (3 * ecart_type))
else:
    cp, cpk = 0, 0

# --- AFFICHAGE DES INDICATEURS (KPI) ---
st.header(f"📈 Suivi du Poste Remplissage ({format_choisi})")

col1, col2, col3, col4 = st.columns(4)
col1.metric("Moyenne Réelle", f"{moyenne:.2f} mL")
col2.metric("Écart-type ($\sigma$)", f"{ecart_type:.3f}")
col3.metric("Indicateur Cp", f"{cp:.2f}")

# Statut du Cpk (Vert si > 1.33, Rouge sinon)
if cpk >= 1.33:
    col4.metric("Indicateur Cpk", f"{cpk:.2f}", delta="Procédé Capable", delta_color="normal")
else:
    col4.metric("Indicateur Cpk", f"{cpk:.2f}", delta="Procédé Insuffisant", delta_color="inverse")

# --- DÉTECTION AUTOMATIQUE DES VIOLATIONS (Exigence L2) ---
df["Hors_Limite"] = (df["Volume (mL)"] < lsl) | (df["Volume (mL)"] > usl)
violations = df[df["Hors_Limite"] == True]

if not violations.empty:
    st.error(f"⚠️ **ALERTE QUALITÉ :** {len(violations)} échantillon(s) hors tolérances détecté(s) !")
else:
    st.success("✅ Aucun échantillon hors tolérances réglementaires.")

# --- CARTE DE CONTRÔLE GRAPHIQUE ---
fig = px.line(
    df, 
    x="Numéro Échantillon", 
    y="Volume (mL)", 
    title=f"Carte de Contrôle de Remplissage - {format_choisi}",
    markers=True
)

# Ajout des lignes de limites réglementaires et nominale
fig.add_hline(y=cible, line_dash="dash", line_color="green", annotation_text="Valeur Nominale")
fig.add_hline(y=lsl, line_dash="dot", line_color="red", annotation_text="Limite Inf (LSL)")
fig.add_hline(y=usl, line_dash="dot", line_color="red", annotation_text="Limite Sup (USL)")

# Style du graphique
fig.update_layout(yaxis_range=[lsl - 5, usl + 5])

st.plotly_chart(fig, use_container_width=True)
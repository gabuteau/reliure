import pandas as pd
import streamlit as st
from supabase import create_client


# --- CONNEXION SUPABASE ---
def obtenir_client_supabase():
    return create_client(st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"])


# --- CONFIGURATION STREAMLIT ---
st.set_page_config(
    page_title="Gestion des Toiles & Couleurs", page_icon="🎨", layout="wide"
)

st.title("🎨 Référentiel des Toiles & Couleurs")
st.write(
    "Gérez ici les types de toiles, leurs références fournisseurs et les"
    " couleurs disponibles dans le formulaire de saisie."
)
st.write("---")

supabase = obtenir_client_supabase()

# Chargement préalable des données
donnees = []
try:
    reponse = (
        supabase.table("referentiel_toiles")
        .select("*")
        .order("type_toile")
        .order("couleur")
        .execute()
    )
    donnees = reponse.data
except Exception as e:
    st.error(f"Impossible de charger le référentiel des toiles : {e}")

# Construction dynamique des types de toiles
types_en_base = [row["type_toile"] for row in donnees] if donnees else []
toiles_suggestions = sorted(
    list(set(["Buckram", "Fantasia", "Métisse"] + types_en_base))
)

# --- 1. FORMULAIRE D'AJOUT ---
st.subheader("➕ Ajouter une nouvelle déclinaison")

col_add1, col_add2, col_add3, col_add4 = st.columns([2, 2, 1.5, 1])

with col_add1:
    toile_saisie = st.selectbox(
        "Type de toile",
        options=toiles_suggestions + ["-- Autre (Nouveau type) --"],
    )
    if toile_saisie == "-- Autre (Nouveau type) --":
        type_toile_final = st.text_input(
            "Saisir le nouveau type de toile", placeholder="Ex: Chagrin, Satin..."
        )
    else:
        type_toile_final = toile_saisie

with col_add2:
    nouvelle_couleur = st.text_input(
        "Nom de la couleur", placeholder="Ex: Bleu Marine, Bordeaux..."
    )

with col_add3:
    nouvelle_reference = st.text_input(
        "Référence toile", placeholder="Ex: BK-402, REF-12..."
    )

with col_add4:
    st.write(" ")
    st.write(" ")
    if st.button("💾 Enregistrer", type="primary", use_container_width=True):
        if type_toile_final and nouvelle_couleur:
            toile_propre = type_toile_final.strip().capitalize()
            couleur_propre = nouvelle_couleur.strip().capitalize()
            ref_propre = nouvelle_reference.strip().upper() if nouvelle_reference else ""

            doublon = any(
                d["type_toile"].lower() == toile_propre.lower()
                and d["couleur"].lower() == couleur_propre.lower()
                for d in donnees
            )

            if doublon:
                st.warning(
                    f"⚠️ Le couple **{toile_propre} — {couleur_propre}** existe déjà."
                )
            else:
                try:
                    supabase.table("referentiel_toiles").insert({
                        "type_toile": toile_propre,
                        "couleur": couleur_propre,
                        "reference": ref_propre,
                        "actif": True,
                    }).execute()
                    st.success(
                        f"✅ La couleur '{couleur_propre}' (Réf: {ref_propre or 'Aucune'}) a été ajoutée pour la toile '{toile_propre}'."
                    )
                    st.rerun()
                except Exception as e:
                    st.error(f"Erreur d'enregistrement : {e}")
        else:
            st.warning("Veuillez renseigner le type de toile et la couleur.")

st.write("---")

# --- 2. LISTAGE, MODIFICATION ET SUPPRESSION ---
st.subheader("📋 Liste des Couleurs & Références par Toile")

if donnees:
    df = pd.DataFrame(donnees)

    # Filtre de recherche
    col_f1, col_f2 = st.columns([2, 2])
    with col_f1:
        types_existants = sorted(list(set(df["type_toile"])))
        filtre_toile = st.selectbox(
            "🔍 Filtrer par type de toile :",
            ["-- Tous les types --"] + types_existants,
        )

    if filtre_toile != "-- Tous les types --":
        df_affiche = df[df["type_toile"] == filtre_toile]
    else:
        df_affiche = df

    st.write("")

    # En-tête du tableau d'édition
    col_h1, col_h2, col_h3, col_h4, col_h5, col_h6 = st.columns([1.8, 2, 1.5, 0.8, 1.2, 1.2])
    with col_h1:
        st.markdown("**Type de Toile**")
    with col_h2:
        st.markdown("**Couleur**")
    with col_h3:
        st.markdown("**Référence**")
    with col_h4:
        st.markdown("**En stock**")
    with col_h5:
        st.markdown("**Mise à jour**")
    with col_h6:
        st.markdown("**Action**")
    st.write("---")

    # Lignes d'édition dynamique
    for idx, row in df_affiche.iterrows():
        c1, c2, c3, c4, c5, c6 = st.columns([1.8, 2, 1.5, 0.8, 1.2, 1.2])

        with c1:
            st.write(f"**{row['type_toile']}**")

        with c2:
            couleur_modifiee = st.text_input(
                label=f"couleur_{row['id']}",
                value=row["couleur"],
                key=f"input_couleur_{row['id']}",
                label_visibility="collapsed",
            )

        with c3:
            ref_actuelle = row.get("reference") or ""
            ref_modifiee = st.text_input(
                label=f"ref_{row['id']}",
                value=ref_actuelle,
                key=f"input_ref_{row['id']}",
                placeholder="Réf...",
                label_visibility="collapsed",
            )

        with c4:
            actif_actuel = bool(row.get("actif", True))
            actif_modifie = st.checkbox(
                label=f"actif_{row['id']}",
                value=actif_actuel,
                key=f"chk_actif_{row['id']}",
                label_visibility="collapsed",
            )

        with c5:
            a_change = (
                (couleur_modifiee.strip() != row["couleur"])
                or (ref_modifiee.strip() != ref_actuelle)
                or (actif_modifie != actif_actuel)
            )
            if a_change:
                if st.button(
                    "✏️ Valider",
                    key=f"btn_edit_{row['id']}",
                    type="primary",
                    use_container_width=True,
                ):
                    try:
                        supabase.table("referentiel_toiles").update({
                            "couleur": couleur_modifiee.strip().capitalize(),
                            "reference": ref_modifiee.strip().upper(),
                            "actif": actif_modifie,
                        }).eq("id", row["id"]).execute()
                        st.success("Modifié !")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Erreur : {e}")
            else:
                st.caption("Inchangé")

        with c6:
            if st.button(
                "🗑️ Supprimer", key=f"btn_del_{row['id']}", use_container_width=True
            ):
                try:
                    supabase.table("referentiel_toiles").delete().eq(
                        "id", row["id"]
                    ).execute()
                    st.success("Supprimé !")
                    st.rerun()
                except Exception as e:
                    st.error(f"Erreur de suppression : {e}")

else:
    st.info("Aucune couleur n'est enregistrée dans la base de données.")

st.write("---")
if st.button("⬅️ Retour au Menu principal"):
    st.switch_page("app.py")

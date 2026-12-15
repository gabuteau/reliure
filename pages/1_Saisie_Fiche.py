import streamlit as st
from supabase import create_client
from datetime import datetime
import pandas as pd
import re
import json

def obtenir_client_supabase():
    return create_client(st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"])

def determiner_categorie_format(l, h):
    if l <= 115 and h <= 185: return "115 x 185 (In 12)"
    elif l <= 130 and h <= 200: return "130 x 200 (In 8° écu)"
    elif l <= 160 and h <= 245: return "160 x 245 (In 8° raisin)"
    elif l <= 175 and h <= 270: return "175 x 270 (In 8° jésus)"
    elif l <= 245 and h <= 320: return "245 x 320 (In 4° raisin)"
    elif l <= 270 and h <= 350: return "270 x 350 (In 4° jésus)"
    elif l <= 280 and h <= 440: return "280 x 440 (Folio carré)"
    elif l <= 320 and h <= 490: return "320 x 490 (Folio raisin)"
    elif l <= 350 and h <= 540: return "350 x 540 (Folio jésus)"
    elif l <= 440 and h <= 600: return "440 x 600 (Grand folio)"
    elif l <= 700: return "Plano A"
    else: return "Plano B"

def lister_tous_les_clients():
    supabase = obtenir_client_supabase()
    try:
        reponse = supabase.table("clients").select("nom").order("nom").execute()
        return [row["nom"] for row in reponse.data]
    except Exception:
        return []

def lister_les_trains_du_client(client):
    supabase = obtenir_client_supabase()
    reponse = supabase.table("fiches_livres").select("numero_train").eq("nom_client", client.strip()).execute()
    return sorted(list(set([row["numero_train"] for row in reponse.data])), reverse=True)

def generer_automatiquement_numero_train(client):
    annee_courante = datetime.now().year
    prefixe = f"T{annee_courante}"
    supabase = obtenir_client_supabase()
    reponse = supabase.table("fiches_livres").select("numero_train").eq("nom_client", client.strip()).like("numero_train", f"{prefixe}%").execute()
    trains = list(set([row["numero_train"] for row in reponse.data]))
    if trains:
        trains.sort(reverse=True)
        str_num = trains[0][5:]
        try:
            prochain_ordre = int(str_num) + 1
        except ValueError:
            prochain_ordre = 1
    else:
        prochain_ordre = 1
    return f"{prefixe}{prochain_ordre:03d}"

def determiner_prochain_numero_livre(client, train):
    supabase = obtenir_client_supabase()
    reponse = supabase.table("fiches_livres").select("numero_livre").eq("nom_client", client.strip()).eq("numero_train", train.strip()).execute()
    if not reponse.data:
        return 1
    nums = [int(row["numero_livre"]) for row in reponse.data if row["numero_livre"] is not None]
    return (max(nums) + 1) if nums else 1

def recuperer_livre_specifique(client, train, num_livre):
    supabase = obtenir_client_supabase()
    reponse = supabase.table("fiches_livres").select("*").eq("nom_client", client.strip()).eq("numero_train", train.strip()).eq("numero_livre", num_livre).execute()
    return reponse.data[0] if reponse.data else None

def supprimer_livre_specifique(client, train, num_livre):
    supabase = obtenir_client_supabase()
    try:
        try:
            supabase.table("titrage_system3").delete().eq("nom_client", client.strip()).eq("numero_train", train.strip()).eq("numero_livre", num_livre).execute()
        except Exception:
            pass
        supabase.table("fiches_livres").delete().eq("nom_client", client.strip()).eq("numero_train", train.strip()).eq("numero_livre", num_livre).execute()
        return True
    except Exception as e:
        st.error(f"Erreur lors de la suppression : {e}")
        return False

def supprimer_train_complet(client, train):
    """Supprime toutes les fiches d'un train et leurs titrages associés."""
    supabase = obtenir_client_supabase()
    try:
        try:
            supabase.table("titrage_system3").delete().eq("nom_client", client.strip()).eq("numero_train", train.strip()).execute()
        except Exception:
            pass
        supabase.table("fiches_livres").delete().eq("nom_client", client.strip()).eq("numero_train", train.strip()).execute()
        return True
    except Exception as e:
        st.error(f"Erreur lors de la suppression du train : {e}")
        return False

def recuperer_livres_du_train(client, train):
    supabase = obtenir_client_supabase()
    reponse = supabase.table("fiches_livres").select("numero_livre, nature_doc, text_doc, largeur, hauteur, type_reliure, couleur, reference, cocher_piece_titre, couleur_pieces_toile").eq("nom_client", client.strip()).eq("numero_train", train.strip()).order("numero_livre").execute()
    
    donnees_formatees = []
    for r in reponse.data:
        pt_active = f"Oui ({r['couleur_pieces_toile']})" if r['cocher_piece_titre'] else "Non"
        toile_aff = f"{r['couleur']} ({r['reference']})" if r.get('reference') else r['couleur']
        donnees_formatees.append([
            r['numero_livre'], r['nature_doc'], r['text_doc'], r['largeur'], r['hauteur'], r['type_reliure'], toile_aff, pt_active
        ])
    return donnees_formatees

def enregistrer_ou_mettre_a_jour_livre(donnees):
    supabase = obtenir_client_supabase()
    supabase.table("fiches_livres").upsert(donnees).execute()

def charger_types_toile_supabase():
    supabase = obtenir_client_supabase()
    try:
        reponse = supabase.table("referentiel_toiles").select("type_toile").execute()
        types = sorted(list(set([row["type_toile"] for row in reponse.data])))
        return types if types else ["Buckram", "Fantasia", "Métisse"]
    except Exception:
        return ["Buckram", "Fantasia", "Métisse"]

def charger_couleurs_par_toile_supabase(type_toile_selectionne):
    supabase = obtenir_client_supabase()
    try:
        reponse = supabase.table("referentiel_toiles") \
            .select("couleur") \
            .eq("type_toile", type_toile_selectionne) \
            .order("couleur") \
            .execute()
        couleurs = [row["couleur"] for row in reponse.data]
        return couleurs if couleurs else liste_couleurs_generique
    except Exception:
        return liste_couleurs_generique


# --- PARSEUR ET DÉCODEUR SYSTEM 3 (.S3T) ---
def decoder_texte_system3(texte):
    """Convertit les codes d'échappement System3 en texte français lisible."""
    if not texte:
        return ""
    t = str(texte)
    remplacements_inverses = {
        "\\Af": "É", "\\Ae": "È", "\\Ag": "Ê", "\\Aj": "Ë",
        "\\Aa": "À", "\\Ac": "Â", "\\Ad": "Ä",
        "\\Am": "Ç",
        "\\Au": "Î", "\\Al": "Ï",
        "\\At": "Ô", "\\Az": "Ö",
        "\\Ax": "Ù", "\\Aw": "Û",
        "]": "°", "\\F1": "", "\\F5": "", "\\F6": ""
    }
    for code, char in remplacements_inverses.items():
        t = t.replace(code, char)
    t = re.sub(r"\\S\d{3}", "", t)
    return t.strip()

def parser_fichier_system3(contenu_texte):
    """Parse un fichier .S3T et extrait fidèlement la position Y, le texte et la référence toile."""
    lignes = [l.rstrip("\r\n") for l in contenu_texte.split("\n") if l.strip()]
    if not lignes:
        return []

    blocs_bruts = []
    bloc_courant = []
    for l in lignes[1:]:
        if l.startswith("//"):
            if bloc_courant:
                blocs_bruts.append(bloc_courant)
                bloc_courant = []
        elif not l.startswith("..."):
            bloc_courant.append(l)

    livres_importes = []
    for bloc in blocs_bruts:
        if not bloc:
            continue
        
        # 1. Cartouche pièce (Ligne 1)
        ligne_entete = bloc[0]
        try:
            num_seq = int(ligne_entete[8:12].strip())
        except Exception:
            num_seq = len(livres_importes) + 1

        code_client = ligne_entete[12:22].strip()
        epaisseur_str = ligne_entete[22:27].replace("B", "").strip()
        hauteur_str = ligne_entete[37:43].strip()
        consigne_atelier = ligne_entete[48:].strip() if len(ligne_entete) > 48 else ""

        try:
            epaisseur = float(epaisseur_str)
        except Exception:
            epaisseur = 20.0

        try:
            hauteur = float(hauteur_str)
        except Exception:
            hauteur = 220.0

        is_long = any(l.startswith("UCC") or l.startswith("ULL") for l in bloc) or (epaisseur <= 20.0)

        # Détection pièces de titre et extraction dans le champ reference
        consigne_upper = consigne_atelier.upper()
        cocher_pt = "P." in consigne_upper or "PIECE" in consigne_upper
        
        ref_detectee = ""
        match_ref = re.search(r"\b(\d{2,3}|BF|BX|VF|MF|NOIR|ROUGE|BLEU|VERT|MARRON)\b", consigne_upper)
        if match_ref:
            ref_detectee = match_ref.group(1)

        # 2. Extraction exacte du texte et de la hauteur Y
        lignes_titrage = []
        for l in bloc[1:]:
            if l.startswith("UCC") or l.startswith("ULL"):
                texte_brut = re.sub(r"^(UCC|ULL)\d+\s+\d+[A-Z0-9]+\s+\d+", "", l).strip()
                if texte_brut and texte_brut != ".":
                    lignes_titrage.append({
                        "Hauteur du titre (mm)": int(hauteur * 0.70),
                        "Titrage": decoder_texte_system3(texte_brut)
                    })
            else:
                if len(l) >= 14:
                    code_pos = l[11:14].strip()
                    texte_brut = l[14:].strip()

                    try:
                        val_y = int(code_pos)
                    except Exception:
                        val_y = int(hauteur * 0.20)

                    if texte_brut and texte_brut != ".":
                        lignes_titrage.append({
                            "Hauteur du titre (mm)": val_y,
                            "Titrage": decoder_texte_system3(texte_brut)
                        })

        df_l = pd.DataFrame(lignes_titrage) if lignes_titrage else pd.DataFrame([{"Hauteur du titre (mm)": int(hauteur * 0.20), "Titrage": "TITRE"}])

        livres_importes.append({
            "sequence": num_seq,
            "client_code": code_client,
            "largeur": max(int(hauteur * 0.65), 140),
            "hauteur": int(hauteur - 5) if hauteur > 30 else int(hauteur),
            "hauteur_maquette": int(hauteur),
            "epaisseur": int(epaisseur),
            "sens_titrage": "Long" if is_long else "Classique",
            "cocher_piece_titre": cocher_pt,
            "reference": ref_detectee,
            "nombre_pieces_titre": 2 if "2 P" in consigne_upper else 1,
            "df_lignes": df_l
        })

    return livres_importes


# --- CONFIGURATION STREAMLIT ---
st.set_page_config(page_title="Saisie & Suivi des Livres", layout="wide")
st.title("📚 Saisie de Fiche — Devis + Traitements")

liste_clients_existants = lister_tous_les_clients()
liste_couleurs_generique = ["Noir", "Rouge", "Bleu", "Vert", "Jaune", "Orange", "Violet", "Marron"]

OPTIONS_SUPPLEMENTS = [
    "Plats conservés", "Onglets", "Doublage japon", "Charnières toile", 
    "Conservation de gardes", "Couture sur nerfs", "Couvrure sur nerf", 
    "Filets fleurons", "Plaçure", "Sup ouvrage déjà relié", 
    "Plaçure intercalaires", "Doublage couverture", "Montage de couverture", 
    "Fonds de cahiers", "Pose antivol", "Désacidification", 
    "Désinfection", "Charnière cuir", "Enlever agrafes", 
    "Couture manuelle sur rubans"
]

PRIX_SUPPLEMENTS = {
    "Plats conservés": 15.00, "Onglets": 8.50, "Doublage japon": 22.00, "Charnières toile": 14.00,
    "Conservation de gardes": 12.00, "Couture sur nerfs": 35.00, "Couvrure sur nerf": 40.00,
    "Filets fleurons": 25.00, "Plaçure": 18.00, "Sup ouvrage déjà relié": 30.00,
    "Plaçure intercalaires": 15.00, "Doublage couverture": 20.00, "Montage de couverture": 17.50,
    "Fonds de cahiers": 12.50, "Pose antivol": 3.00, "Désacidification": 45.00,
    "Désinfection": 50.00, "Charnière cuir": 28.00, "Enlever agrafes": 9.00,
    "Couture manuelle sur rubans": 32.00
}

if not liste_clients_existants:
    st.warning("⚠️ Créez d'abord un client dans le module 'Fiches Clients'.")
else:
    col_saisie, col_visualisation = st.columns([1.2, 0.8])
    
    with col_saisie:
        st.subheader("Clé d'identification du Train")
        nom_client_valide = st.selectbox("1. Sélectionner le client", options=["-- Choisir un client --"] + liste_clients_existants)
        
        if nom_client_valide == "-- Choisir un client --":
            st.info("💡 Sélectionnez un client pour afficher ou créer un train de livres.")
            train_charge_valide = False
        else:
            liste_trains_existants = lister_les_trains_du_client(nom_client_valide)
            prochain_train_auto = generer_automatiquement_numero_train(nom_client_valide)

            # --- ZONE D'IMPORTATION DIRECTEMENT APRÈS LE CLIENT ---
            with st.expander("📥 Importer un fichier System3 (.S3T) pour ce client", expanded=False):
                st.caption(f"Charge un lot complet de livres et préremplit leurs titrages pour **{nom_client_valide}**.")
                fichier_uploade = st.file_uploader("Sélectionner un fichier .S3T", key=f"upload_s3t_{nom_client_valide}")
                
                if fichier_uploade is not None:
                    contenu_str = fichier_uploade.getvalue().decode("latin-1", errors="replace")
                    livres_importes = parser_fichier_system3(contenu_str)
                    
                    if livres_importes:
                        st.info(f"🔍 **{len(livres_importes)} livre(s)** détecté(s) dans le fichier.")
                        
                        train_cible_import = st.selectbox(
                            "Affecter ces livres au Train :",
                            options=[f"[+] Nouveau Train : {prochain_train_auto}"] + liste_trains_existants,
                            key="sel_train_cible_import"
                        )
                        num_train_final = prochain_train_auto if train_cible_import.startswith("[+]") else train_cible_import
                        
                        if st.button(f"⚡ Valider l'importation vers {num_train_final}", type="primary", use_container_width=True):
                            supabase = obtenir_client_supabase()
                            for l_imp in livres_importes:
                                n_livre = l_imp["sequence"]
                                
                                donnees_fiche_imp = {
                                    "nom_client": nom_client_valide.strip(),
                                    "numero_train": num_train_final.strip(),
                                    "numero_livre": n_livre,
                                    "nature_doc": "Périodique (Pério)",
                                    "text_doc": "Neuf",
                                    "option_autre": "N/A",
                                    "repro_scanne": False,
                                    "repro_report": False,
                                    "hauteur": l_imp["hauteur"],
                                    "hauteur_maquette": l_imp["hauteur_maquette"],
                                    "largeur": l_imp["largeur"],
                                    "epaisseur": l_imp["epaisseur"],
                                    "ne_pas_rogner": False,
                                    "traitement": "T1",
                                    "type_reliure": "Bradel",
                                    "type_couture": "Cahiers machine",
                                    "agraphes": False,
                                    "nombre_cahiers": 0,
                                    "sans_titrage": False,
                                    "titrage_sens": l_imp["sens_titrage"],
                                    "lignes_sup": 0,
                                    "titrage_couleur": "OR",
                                    "police": "Elzévir",
                                    "police_style": "Simple",
                                    "type_toile": "Buckram",
                                    "couleur": "",
                                    "reference": l_imp["reference"],
                                    "cocher_piece_titre": l_imp["cocher_piece_titre"],
                                    "couleur_pieces_toile": "N/A",
                                    "marquage_pieces": "OR",
                                    "nombre_pieces_titre": l_imp["nombre_pieces_titre"],
                                    "supplement_1": "",
                                    "supplement_2": "",
                                    "supplement_3": "",
                                    "supplement_4": ""
                                }
                                enregistrer_ou_mettre_a_jour_livre(donnees_fiche_imp)
                                
                                json_lignes = json.dumps(l_imp["df_lignes"].to_dict(orient="records"), ensure_ascii=False)
                                donnees_titrage_imp = {
                                    "nom_client": nom_client_valide.strip(),
                                    "numero_train": num_train_final.strip(),
                               

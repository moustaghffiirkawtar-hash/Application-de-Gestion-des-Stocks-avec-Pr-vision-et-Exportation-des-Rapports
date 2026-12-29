
import pandas as pd
import os
from datetime import datetime, date

# ==========================================
# 1. CHEMINS DES FICHIERS
# ==========================================

BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

DATA_DIR = os.path.join(BASE_DIR, "data")

PRODUITS_FILE = os.path.join(DATA_DIR, "produits.csv")
DEPOTS_FILE = os.path.join(DATA_DIR, "depots.csv")
LOTS_FILE = os.path.join(DATA_DIR, "lots.csv")
MOUVEMENTS_FILE = os.path.join(DATA_DIR, "mouvements.csv")


# ==========================================
# 2. CHARGER LES DONNEES
# ==========================================

def load_data():

    produits = pd.read_csv(PRODUITS_FILE)
    depots = pd.read_csv(DEPOTS_FILE)
    lots = pd.read_csv(LOTS_FILE)
    mouvements = pd.read_csv(MOUVEMENTS_FILE)

    lots["date_entree"] = pd.to_datetime(
        lots["date_entree"], errors="coerce"
    )

    lots["date_peremption"] = pd.to_datetime(
        lots["date_peremption"], errors="coerce"
    )

    mouvements["date_heure"] = pd.to_datetime(
        mouvements["date_heure"], errors="coerce"
    )

    return produits, depots, lots, mouvements


# ==========================================
# 3. SAUVEGARDER LES LOTS
# ==========================================

def save_lots(df_lots):

    df_lots.to_csv(LOTS_FILE, index=False)


# ==========================================
# 4. SAUVEGARDER LES MOUVEMENTS
# ==========================================

def save_movements(df_mouvements):

    df_mouvements.to_csv(
        MOUVEMENTS_FILE, index=False
    )


# ==========================================
# 5. ENREGISTRER UN MOUVEMENT
# ==========================================

def log_movement(
    df_mouvements,
    type_mouvement,
    produit_id,
    lot_id,
    depot_source,
    depot_dest,
    quantite
):

    numero = len(df_mouvements) + 1
    mouvement_id = f"M{numero:03d}"

    nouveau_mouvement = {
        "mouvement_id": mouvement_id,
        "date_heure": datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        ),
        "type": type_mouvement,
        "produit_id": produit_id,
        "lot_id": lot_id,
        "depot_source": depot_source,
        "depot_dest": depot_dest,
        "quantite": quantite
    }

    df_mouvements.loc[len(df_mouvements)] = (
        nouveau_mouvement
    )

    return df_mouvements


# ==========================================
# 6. LOTS DISPONIBLES SELON FEFO
# ==========================================

def get_fefo_lots(
    df_lots,
    produit_id,
    depot_id,
    ref_date=None
):

    if ref_date is None:
        ref_date = pd.Timestamp(date.today())
    else:
        ref_date = pd.Timestamp(ref_date)

    lots = df_lots.copy()

    lots["date_entree"] = pd.to_datetime(
        lots["date_entree"], errors="coerce"
    )

    lots["date_peremption"] = pd.to_datetime(
        lots["date_peremption"], errors="coerce"
    )

    # Sélectionner le produit et le dépôt demandés
    lots = lots[
        (lots["produit_id"] == produit_id) &
        (lots["depot_id"] == depot_id) &
        (lots["quantite"] > 0)
    ].copy()

    # Exclure les lots expirés
    lots = lots[
        lots["date_peremption"].isna() |
        (lots["date_peremption"] >= ref_date)
    ].copy()

    # Les lots non périssables passent après
    lots["is_non_perishable"] = (
        lots["date_peremption"].isna()
    )

    # Trier les lots
    lots = lots.sort_values(
        by=[
            "is_non_perishable",
            "date_peremption",
            "date_entree",
            "lot_id"
        ],
        ascending=True,
        na_position="last"
    )

    return lots.drop(
        columns=["is_non_perishable"]
    )


# ==========================================
# 7. CALCULER LE STOCK DISPONIBLE
# ==========================================

def get_available_stock(
    df_lots,
    produit_id,
    depot_id
):

    lots_valides = get_fefo_lots(
        df_lots,
        produit_id,
        depot_id
    )

    return lots_valides["quantite"].sum()


# ==========================================
# 8. EFFECTUER UNE SORTIE
# ==========================================

def process_outbound(
    df_lots,
    df_mouvements,
    produit_id,
    depot_id,
    quantite
):

    if quantite <= 0:
        return False, "Quantite invalide."

    stock = get_available_stock(
        df_lots,
        produit_id,
        depot_id
    )

    if stock < quantite:
        return False, "Stock insuffisant."

    # Travailler sur des copies
    lots_copy = df_lots.copy(deep=True)
    mouvements_copy = df_mouvements.copy(deep=True)

    lots_fefo = get_fefo_lots(
        lots_copy,
        produit_id,
        depot_id
    )

    restant = quantite

    for index, lot in lots_fefo.iterrows():

        if restant == 0:
            break

        disponible = lot["quantite"]

        preleve = min(disponible, restant)

        # Modifier la quantité du lot
        lots_copy.loc[index, "quantite"] -= preleve

        # Enregistrer la sortie
        log_movement(
            mouvements_copy,
            "SORTIE",
            produit_id,
            lot["lot_id"],
            depot_id,
            "",
            preleve
        )

        restant -= preleve

    # Sauvegarder les changements
    save_lots(lots_copy)
    save_movements(mouvements_copy)

    # Mettre à jour les DataFrames fournis
    df_lots.loc[:, :] = lots_copy.values
    df_mouvements.loc[:, :] = mouvements_copy.values

    return True, "Sortie effectuee avec succes."

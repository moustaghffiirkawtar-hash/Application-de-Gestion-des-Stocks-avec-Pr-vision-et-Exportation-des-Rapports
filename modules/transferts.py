
import os
import shutil
import tempfile

from modules.inventory import (
    get_available_stock,
    get_fefo_lots,
    log_movement,
    LOTS_FILE,
    MOUVEMENTS_FILE
)


def execute_transfer(
    df_lots,
    df_mouvements,
    produit_id,
    depot_source,
    depot_dest,
    quantite
):

    # 1. Vérifier la quantité
    if quantite <= 0:
        return False, "Quantite invalide."

    # 2. Vérifier les dépôts
    if depot_source == depot_dest:
        return False, "Depots identiques."

    # 3. Vérifier le stock disponible
    stock = get_available_stock(
        df_lots,
        produit_id,
        depot_source
    )

    if stock < quantite:
        return False, "Insufficient valid stock"

    # 4. Travailler sur des copies
    lots_copy = df_lots.copy(deep=True)
    mouvements_copy = df_mouvements.copy(deep=True)

    # 5. Récupérer les lots selon FEFO
    lots_fefo = get_fefo_lots(
        lots_copy,
        produit_id,
        depot_source
    )

    restant = quantite
    nouveaux_lots = []

    for index, lot in lots_fefo.iterrows():

        if restant == 0:
            break

        disponible = lot["quantite"]
        transfere = min(disponible, restant)

        # Déduire du dépôt source
        lots_copy.loc[index, "quantite"] -= transfere

        # Préparer le nouveau lot destination
        nouveaux_lots.append({
            "lot_id": None,
            "produit_id": produit_id,
            "depot_id": depot_dest,
            "quantite": transfere,
            "date_entree": lot["date_entree"],
            "date_peremption": lot["date_peremption"]
        })

        # Enregistrer le mouvement
        log_movement(
            mouvements_copy,
            "TRANSFERT",
            produit_id,
            lot["lot_id"],
            depot_source,
            depot_dest,
            transfere
        )

        restant -= transfere

    if restant != 0:
        return False, "Erreur de transfert."

    # 6. Créer les nouveaux identifiants
    numeros = []

    for identifiant in lots_copy["lot_id"]:
        try:
            numeros.append(int(str(identifiant)[1:]))
        except (ValueError, TypeError):
            pass

    prochain_numero = max(numeros, default=0) + 1

    for nouveau_lot in nouveaux_lots:

        nouveau_lot["lot_id"] = f"L{prochain_numero:03d}"

        lots_copy.loc[len(lots_copy)] = nouveau_lot

        prochain_numero += 1

    # 7. Préparer les fichiers temporaires
    dossier = os.path.dirname(LOTS_FILE)

    fichier_temp_lots = None
    fichier_temp_mouvements = None

    sauvegarde_lots = LOTS_FILE + ".bak"
    sauvegarde_mouvements = MOUVEMENTS_FILE + ".bak"

    try:

        with tempfile.NamedTemporaryFile(
            mode="w",
            suffix=".csv",
            dir=dossier,
            delete=False,
            encoding="utf-8"
        ) as fichier:
            fichier_temp_lots = fichier.name

        with tempfile.NamedTemporaryFile(
            mode="w",
            suffix=".csv",
            dir=dossier,
            delete=False,
            encoding="utf-8"
        ) as fichier:
            fichier_temp_mouvements = fichier.name

        lots_copy.to_csv(
            fichier_temp_lots,
            index=False
        )

        mouvements_copy.to_csv(
            fichier_temp_mouvements,
            index=False
        )

        # Sauvegarder les fichiers originaux
        shutil.copy2(LOTS_FILE, sauvegarde_lots)
        shutil.copy2(
            MOUVEMENTS_FILE,
            sauvegarde_mouvements
        )

        try:

            os.replace(fichier_temp_lots, LOTS_FILE)
            fichier_temp_lots = None

            os.replace(
                fichier_temp_mouvements,
                MOUVEMENTS_FILE
            )
            fichier_temp_mouvements = None

        except Exception:

            shutil.copy2(sauvegarde_lots, LOTS_FILE)

            shutil.copy2(
                sauvegarde_mouvements,
                MOUVEMENTS_FILE
            )

            raise

        finally:

            if os.path.exists(sauvegarde_lots):
                os.remove(sauvegarde_lots)

            if os.path.exists(sauvegarde_mouvements):
                os.remove(sauvegarde_mouvements)

    except Exception as erreur:

        return False, f"Erreur de sauvegarde : {erreur}"

    finally:

        if fichier_temp_lots and os.path.exists(
            fichier_temp_lots
        ):
            os.remove(fichier_temp_lots)

        if fichier_temp_mouvements and os.path.exists(
            fichier_temp_mouvements
        ):
            os.remove(fichier_temp_mouvements)

    # 8. Mettre à jour les DataFrames originaux
    df_lots.drop(df_lots.index, inplace=True)

    for colonne in lots_copy.columns:
        df_lots[colonne] = lots_copy[colonne].values

    df_mouvements.drop(df_mouvements.index, inplace=True)

    for colonne in mouvements_copy.columns:
        df_mouvements[colonne] = (
            mouvements_copy[colonne].values
        )

    return True, "Transfert effectue avec succes."

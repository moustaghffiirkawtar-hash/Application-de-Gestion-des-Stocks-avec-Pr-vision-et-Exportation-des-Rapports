
import pandas as pd
import modules.transferts as transferts


def creer_donnees():

    lots = pd.DataFrame([
        {
            "lot_id": "L01",
            "produit_id": "P01",
            "depot_id": "D1",
            "quantite": 20,
            "date_entree": "2026-12-01",
            "date_peremption": "2026-12-20"
        },
        {
            "lot_id": "L02",
            "produit_id": "P01",
            "depot_id": "D1",
            "quantite": 50,
            "date_entree": "2026-12-05",
            "date_peremption": "2027-01-10"
        },
        {
            "lot_id": "L03",
            "produit_id": "P01",
            "depot_id": "D2",
            "quantite": 30,
            "date_entree": "2026-12-10",
            "date_peremption": "2027-02-10"
        }
    ])

    mouvements = pd.DataFrame(columns=[
        "mouvement_id", "date_heure", "type",
        "produit_id", "lot_id", "depot_source",
        "depot_dest", "quantite"
    ])

    return lots, mouvements


def preparer_fichiers(tmp_path, monkeypatch):

    fichier_lots = tmp_path / "lots.csv"
    fichier_mouvements = tmp_path / "mouvements.csv"

    fichier_lots.write_text("initial\n")
    fichier_mouvements.write_text("initial\n")

    monkeypatch.setattr(
        transferts, "LOTS_FILE", str(fichier_lots)
    )

    monkeypatch.setattr(
        transferts, "MOUVEMENTS_FILE",
        str(fichier_mouvements)
    )


def test_transfert_insuffisant(tmp_path, monkeypatch):

    preparer_fichiers(tmp_path, monkeypatch)

    lots, mouvements = creer_donnees()

    lots_avant = lots.copy(deep=True)
    mouvements_avant = mouvements.copy(deep=True)

    succes, message = transferts.execute_transfer(
        lots,
        mouvements,
        "P01",
        "D1",
        "D2",
        100
    )

    assert succes is False

    pd.testing.assert_frame_equal(lots, lots_avant)

    pd.testing.assert_frame_equal(
        mouvements,
        mouvements_avant
    )


def test_transfert_reussi(tmp_path, monkeypatch):

    preparer_fichiers(tmp_path, monkeypatch)

    lots, mouvements = creer_donnees()

    stock_avant = lots["quantite"].sum()

    succes, message = transferts.execute_transfer(
        lots,
        mouvements,
        "P01",
        "D1",
        "D2",
        30
    )

    stock_apres = lots["quantite"].sum()

    assert succes is True

    assert stock_avant == stock_apres

    assert "TRANSFERT" in mouvements["type"].values

    # Le lot expiré reste inchangé
    assert lots.loc[
        lots["lot_id"] == "L01",
        "quantite"
    ].iloc[0] == 20

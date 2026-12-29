
import pandas as pd
import modules.inventory as inventory


def creer_lots():

    return pd.DataFrame([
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
            "quantite": 30,
            "date_entree": "2026-12-05",
            "date_peremption": "2027-01-10"
        },
        {
            "lot_id": "L03",
            "produit_id": "P01",
            "depot_id": "D1",
            "quantite": 40,
            "date_entree": "2026-12-02",
            "date_peremption": "2027-01-10"
        }
    ])


def test_lot_expire_non_utilise(monkeypatch):

    lots = creer_lots()

    mouvements = pd.DataFrame(columns=[
        "mouvement_id", "date_heure", "type",
        "produit_id", "lot_id", "depot_source",
        "depot_dest", "quantite"
    ])

    # Ne pas modifier les vrais CSV
    monkeypatch.setattr(
        inventory, "save_lots", lambda df: None
    )

    monkeypatch.setattr(
        inventory, "save_movements", lambda df: None
    )

    succes, message = inventory.process_outbound(
        lots, mouvements, "P01", "D1", 10
    )

    assert succes is True

    quantite_expiree = lots.loc[
        lots["lot_id"] == "L01",
        "quantite"
    ].iloc[0]

    assert quantite_expiree == 20


def test_fefo():

    lots = creer_lots()

    resultat = inventory.get_fefo_lots(
        lots,
        "P01",
        "D1",
        ref_date="2026-12-29"
    )

    ordre = resultat["lot_id"].tolist()

    assert ordre == ["L03", "L02"]

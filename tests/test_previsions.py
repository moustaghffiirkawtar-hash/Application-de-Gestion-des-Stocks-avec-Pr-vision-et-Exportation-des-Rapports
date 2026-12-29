from datetime import date, timedelta
import pandas as pd

from modules.previsions import estimate_demand, get_replenishment_plan


def test_estimate_demand_basic():
    today = date(2026, 12, 29)
    mouvements = pd.DataFrame([
        {
            "mouvement_id": "M1",
            "date_heure": (today - timedelta(days=5)).isoformat(),
            "type": "SORTIE",
            "produit_id": "P01",
            "lot_id": "L1",
            "depot_source": "D1",
            "depot_dest": "",
            "quantite": 30,
        },
        {
            "mouvement_id": "M2",
            "date_heure": (today - timedelta(days=2)).isoformat(),
            "type": "ENTREE",  # Should be ignored by demand forecast
            "produit_id": "P01",
            "lot_id": "L2",
            "depot_source": "",
            "depot_dest": "D1",
            "quantite": 100,
        },
    ])

    result = estimate_demand(mouvements, lookback_days=30, horizon_days=7, ref_date=today)
    assert len(result) == 1
    assert result.iloc[0]["depot_id"] == "D1"
    assert result.iloc[0]["produit_id"] == "P01"
    assert result.iloc[0]["besoin_prevu"] == 7  # (30 / 30) * 7 = 7


def test_transfer_proposed_before_purchase():
    today = date(2026, 12, 29)
    # D1 needs 10 (has 2 -> shortage of 8)
    # D2 needs 5  (has 15 -> surplus of 10)
    lots = pd.DataFrame([
        {"lot_id": "L1", "produit_id": "P01", "depot_id": "D1", "quantite": 2, "date_entree": "2026-12-01", "date_peremption": "2027-06-01"},
        {"lot_id": "L2", "produit_id": "P01", "depot_id": "D2", "quantite": 15, "date_entree": "2026-12-01", "date_peremption": "2027-06-01"},
    ])
    mouvements = pd.DataFrame([
        {"mouvement_id": "M1", "date_heure": (today - timedelta(days=3)).isoformat(), "type": "SORTIE", "produit_id": "P01", "lot_id": "L1", "depot_source": "D1", "depot_dest": "", "quantite": 10},
        {"mouvement_id": "M2", "date_heure": (today - timedelta(days=3)).isoformat(), "type": "SORTIE", "produit_id": "P01", "lot_id": "L2", "depot_source": "D2", "depot_dest": "", "quantite": 5},
    ])

    plan = get_replenishment_plan(lots, mouvements, lookback_days=7, horizon_days=7, ref_date=today)
    assert len(plan) == 1
    assert plan.iloc[0]["action"] == "PROPOSITION_TRANSFERT"
    assert plan.iloc[0]["depot_source"] == "D2"
    assert plan.iloc[0]["depot_dest"] == "D1"
    assert plan.iloc[0]["quantite"] == 8


def test_expired_lot_not_counted_as_surplus():
    today = date(2026, 12, 29)
    # D2 only has an EXPIRED lot of 50 -> cannot transfer to D1!
    lots = pd.DataFrame([
        {"lot_id": "L1", "produit_id": "P01", "depot_id": "D1", "quantite": 2, "date_entree": "2026-12-01", "date_peremption": "2027-06-01"},
        {"lot_id": "L2", "produit_id": "P01", "depot_id": "D2", "quantite": 50, "date_entree": "2026-01-01", "date_peremption": "2026-12-01"},
    ])
    mouvements = pd.DataFrame([
        {"mouvement_id": "M1", "date_heure": (today - timedelta(days=2)).isoformat(), "type": "SORTIE", "produit_id": "P01", "lot_id": "L1", "depot_source": "D1", "depot_dest": "", "quantite": 10},
    ])

    plan = get_replenishment_plan(lots, mouvements, lookback_days=7, horizon_days=7, ref_date=today)
    assert len(plan) == 1
    assert plan.iloc[0]["action"] == "PROPOSITION_ACHAT"
    assert plan.iloc[0]["depot_source"] == "FOURNISSEUR"
    assert plan.iloc[0]["depot_dest"] == "D1"
    assert plan.iloc[0]["quantite"] == 8
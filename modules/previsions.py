from datetime import date, timedelta
import pandas as pd


def _get_valid_stock(df_lots: pd.DataFrame, ref_date: date) -> pd.DataFrame:
    """Return available (non-expired, qty > 0) stock grouped by (depot_id, produit_id)."""
    lots = df_lots.copy()
    lots["date_peremption"] = pd.to_datetime(lots["date_peremption"], errors="coerce")
    ref_ts = pd.Timestamp(ref_date)

    eligible = lots[
        (lots["quantite"] > 0)
        & (lots["date_peremption"].isna() | (lots["date_peremption"] >= ref_ts))
    ]
    return (
        eligible.groupby(["depot_id", "produit_id"], as_index=False)["quantite"]
        .sum()
        .rename(columns={"quantite": "stock_valide"})
    )


def estimate_demand(
    df_mouvements: pd.DataFrame,
    lookback_days: int = 30,
    horizon_days: int = 7,
    ref_date: date | None = None,
) -> pd.DataFrame:
    """Estimate future demand per (depot_id, produit_id) from recent SORTIE movements."""
    if ref_date is None:
        ref_date = date.today()

    if df_mouvements.empty:
        return pd.DataFrame(columns=["depot_id", "produit_id", "besoin_prevu"])

    mvt = df_mouvements.copy()
    mvt["date_heure"] = pd.to_datetime(mvt["date_heure"], errors="coerce")
    start_ts = pd.Timestamp(ref_date - timedelta(days=lookback_days))

    sorties = mvt[(mvt["type"] == "SORTIE") & (mvt["date_heure"] >= start_ts)]
    if sorties.empty:
        return pd.DataFrame(columns=["depot_id", "produit_id", "besoin_prevu"])

    totals = (
        sorties.groupby(["depot_source", "produit_id"], as_index=False)["quantite"]
        .sum()
        .rename(columns={"depot_source": "depot_id", "quantite": "sorties_recentes"})
    )
    totals["besoin_prevu"] = (totals["sorties_recentes"] / lookback_days) * horizon_days
    totals["besoin_prevu"] = totals["besoin_prevu"].round().astype(int)
    return totals[["depot_id", "produit_id", "besoin_prevu"]]


def get_replenishment_plan(
    df_lots: pd.DataFrame,
    df_mouvements: pd.DataFrame,
    lookback_days: int = 30,
    horizon_days: int = 7,
    ref_date: date | None = None,
) -> pd.DataFrame:
    """
    Propose internal transfers from surplus depots BEFORE suggesting purchases.
    Returns a DataFrame with columns:
    [action, produit_id, depot_source, depot_dest, quantite]
    """
    if ref_date is None:
        ref_date = date.today()

    stock = _get_valid_stock(df_lots, ref_date)
    demand = estimate_demand(df_mouvements, lookback_days, horizon_days, ref_date)

    if demand.empty:
        return pd.DataFrame(columns=["action", "produit_id", "depot_source", "depot_dest", "quantite"])

    merged = demand.merge(stock, on=["depot_id", "produit_id"], how="left").fillna({"stock_valide": 0})
    merged["stock_valide"] = merged["stock_valide"].astype(int)
    merged["solde"] = merged["stock_valide"] - merged["besoin_prevu"]

    actions = []

    for produit_id, group in merged.groupby("produit_id"):
        shortages = group[group["solde"] < 0].copy()
        surpluses = group[group["solde"] > 0].copy()

        # Convert to mutable dicts for matching
        surplus_map = dict(zip(surpluses["depot_id"], surpluses["solde"]))

        for _, row in shortages.iterrows():
            dest_depot = row["depot_id"]
            needed = abs(int(row["solde"]))

            # 1. Propose internal transfers first
            for src_depot in list(surplus_map.keys()):
                if needed == 0:
                    break
                available = surplus_map[src_depot]
                if available <= 0:
                    continue

                transfer_qty = min(needed, available)
                actions.append({
                    "action": "PROPOSITION_TRANSFERT",
                    "produit_id": produit_id,
                    "depot_source": src_depot,
                    "depot_dest": dest_depot,
                    "quantite": transfer_qty,
                })
                surplus_map[src_depot] -= transfer_qty
                needed -= transfer_qty

            # 2. Only propose purchase for remaining shortage
            if needed > 0:
                actions.append({
                    "action": "PROPOSITION_ACHAT",
                    "produit_id": produit_id,
                    "depot_source": "FOURNISSEUR",
                    "depot_dest": dest_depot,
                    "quantite": needed,
                })

    return pd.DataFrame(actions, columns=["action", "produit_id", "depot_source", "depot_dest", "quantite"])
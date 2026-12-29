from datetime import date, timedelta
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt


EXPORT_DIR = Path("exports")


def _ensure_export_dir() -> None:
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)


def get_at_risk_lots(
    df_lots: pd.DataFrame,
    days_threshold: int = 15,
    ref_date: date | None = None,
) -> pd.DataFrame:
    """
    Return lots that are either already EXPIRED or EXPIRING_SOON
    (within `days_threshold` days).
    """
    if ref_date is None:
        ref_date = date.today()

    lots = df_lots.copy()
    lots["date_peremption"] = pd.to_datetime(lots["date_peremption"], errors="coerce")
    ref_ts = pd.Timestamp(ref_date)
    limit_ts = pd.Timestamp(ref_date + timedelta(days=days_threshold))

    # Only keep lots with stock and an expiration date
    active_perishable = lots[(lots["quantite"] > 0) & lots["date_peremption"].notna()].copy()

    def classify(exp_ts):
        if exp_ts < ref_ts:
            return "EXPIRED"
        if exp_ts <= limit_ts:
            return "EXPIRING_SOON"
        return "OK"

    active_perishable["statut_risque"] = active_perishable["date_peremption"].apply(classify)
    at_risk = active_perishable[active_perishable["statut_risque"] != "OK"].copy()
    at_risk = at_risk.sort_values(by=["statut_risque", "date_peremption"])
    return at_risk


def export_stock_report(
    df_lots: pd.DataFrame,
    ref_date: date | None = None,
    filename: str = "etat_stocks.csv",
) -> Path:
    """Export current stock summary (valid vs expired) per depot and product."""
    _ensure_export_dir()
    if ref_date is None:
        ref_date = date.today()

    lots = df_lots.copy()
    lots["date_peremption"] = pd.to_datetime(lots["date_peremption"], errors="coerce")
    ref_ts = pd.Timestamp(ref_date)

    lots["est_perime"] = lots["date_peremption"].notna() & (lots["date_peremption"] < ref_ts)
    lots["qte_valide"] = lots["quantite"].where(~lots["est_perime"], 0)
    lots["qte_perimee"] = lots["quantite"].where(lots["est_perime"], 0)

    summary = (
        lots.groupby(["depot_id", "produit_id"], as_index=False)[["qte_valide", "qte_perimee"]]
        .sum()
    )
    output_path = EXPORT_DIR / filename
    summary.to_csv(output_path, index=False)
    return output_path


def export_at_risk_report(
    df_lots: pd.DataFrame,
    days_threshold: int = 15,
    ref_date: date | None = None,
    filename: str = "lots_a_risque.csv",
) -> Path:
    """Export expired and expiring-soon lots to CSV."""
    _ensure_export_dir()
    at_risk = get_at_risk_lots(df_lots, days_threshold=days_threshold, ref_date=ref_date)
    output_path = EXPORT_DIR / filename
    at_risk.to_csv(output_path, index=False)
    return output_path


def export_replenishment_plan(
    df_plan: pd.DataFrame,
    filename: str = "plan_reappro.csv",
) -> Path:
    """Export the forecasting & transfer-before-purchase recommendations."""
    _ensure_export_dir()
    output_path = EXPORT_DIR / filename
    df_plan.to_csv(output_path, index=False)
    return output_path


def plot_stock_by_depot(df_lots: pd.DataFrame, ref_date: date | None = None) -> None:
    """Display a bar chart comparing valid vs expired stock across depots."""
    if ref_date is None:
        ref_date = date.today()

    lots = df_lots.copy()
    lots["date_peremption"] = pd.to_datetime(lots["date_peremption"], errors="coerce")
    ref_ts = pd.Timestamp(ref_date)

    lots["est_perime"] = lots["date_peremption"].notna() & (lots["date_peremption"] < ref_ts)
    lots["qte_valide"] = lots["quantite"].where(~lots["est_perime"], 0)
    lots["qte_perimee"] = lots["quantite"].where(lots["est_perime"], 0)

    by_depot = lots.groupby("depot_id")[["qte_valide", "qte_perimee"]].sum()

    depots = by_depot.index.tolist()
    x = range(len(depots))
    width = 0.35

    plt.figure(figsize=(8, 5))
    plt.bar([i - width / 2 for i in x], by_depot["qte_valide"], width=width, label="Stock valide", color="#2ecc71")
    plt.bar([i + width / 2 for i in x], by_depot["qte_perimee"], width=width, label="Stock périmé", color="#e74c3c")

    plt.xticks(list(x), depots)
    plt.xlabel("Dépôts")
    plt.ylabel("Quantité")
    plt.title("Niveaux de stock par dépôt (Valide vs Périmé)")
    plt.legend()
    plt.grid(axis="y", linestyle="--", alpha=0.5)
    plt.tight_layout()
    plt.show()
from pathlib import Path
import pandas as pd

from modules.previsions import estimate_demand, get_replenishment_plan
from modules.rapports import (
    get_at_risk_lots,
    export_stock_report,
    export_at_risk_report,
    export_replenishment_plan,
    plot_stock_by_depot,
)

DATA_DIR = Path("data")


def load_csv_safe(filename: str, columns: list[str]) -> pd.DataFrame:
    path = DATA_DIR / filename
    if not path.exists() or path.stat().st_size == 0:
        return pd.DataFrame(columns=columns)
    return pd.read_csv(path)


def load_all_data():
    df_produits = load_csv_safe("produits.csv", ["produit_id", "nom", "categorie", "perissable"])
    df_depots = load_csv_safe("depots.csv", ["depot_id", "nom", "ville"])
    df_lots = load_csv_safe("lots.csv", ["lot_id", "produit_id", "depot_id", "quantite", "date_entree", "date_peremption"])
    df_mouvements = load_csv_safe("mouvements.csv", ["mouvement_id", "date_heure", "type", "produit_id", "lot_id", "depot_source", "depot_dest", "quantite"])
    return df_produits, df_depots, df_lots, df_mouvements


def main():
    while True:
        df_produits, df_depots, df_lots, df_mouvements = load_all_data()

        print("\n=== GESTION DES STOCKS & PRÉVISIONS (PROJET 27) ===")
        print("1. Afficher l'état des stocks (lots)")
        print("2. Afficher les lots à risque (périmés / bientôt périmés)")
        print("3. Estimer les besoins & plan de réapprovisionnement")
        print("4. Afficher le graphique des stocks par dépôt")
        print("5. Exporter tous les rapports CSV dans exports/")
        print("0. Quitter")

        choice = input("\nVotre choix : ").strip()

        if choice == "1":
            if df_lots.empty:
                print("\n[!] Aucun lot trouvé dans data/lots.csv.")
            else:
                print("\n--- Lots actuels ---")
                print(df_lots.to_string(index=False))

        elif choice == "2":
            if df_lots.empty:
                print("\n[!] Aucun lot trouvé.")
            else:
                at_risk = get_at_risk_lots(df_lots, days_threshold=15)
                if at_risk.empty:
                    print("\nAucun lot périmé ou bientôt périmé !")
                else:
                    print("\n--- Lots à risque ---")
                    print(at_risk.to_string(index=False))

        elif choice == "3":
            if df_lots.empty or df_mouvements.empty:
                print("\n[!] Il faut des données dans lots.csv et mouvements.csv pour prévoir.")
            else:
                demand = estimate_demand(df_mouvements, lookback_days=30, horizon_days=7)
                plan = get_replenishment_plan(df_lots, df_mouvements, lookback_days=30, horizon_days=7)
                print("\n--- Prévisions de besoins (7 prochains jours) ---")
                print(demand.to_string(index=False) if not demand.empty else "Aucune sortie récente.")
                print("\n--- Plan de réapprovisionnement (Transferts avant Achats) ---")
                print(plan.to_string(index=False) if not plan.empty else "Aucun besoin urgent détecté.")

        elif choice == "4":
            if df_lots.empty:
                print("\n[!] Aucun lot à afficher.")
            else:
                plot_stock_by_depot(df_lots)

        elif choice == "5":
            if df_lots.empty:
                print("\n[!] Aucun lot à exporter.")
            else:
                p1 = export_stock_report(df_lots)
                p2 = export_at_risk_report(df_lots, days_threshold=15)
                plan = get_replenishment_plan(df_lots, df_mouvements)
                p3 = export_replenishment_plan(plan)
                print("\n[OK] Rapports exportés :")
                print(f" - {p1}")
                print(f" - {p2}")
                print(f" - {p3}")

        elif choice == "0":
            print("\nÀ bientôt !")
            break

        else:
            print("\n[!] Choix invalide, réessayez.")


if __name__ == "__main__":
    main()
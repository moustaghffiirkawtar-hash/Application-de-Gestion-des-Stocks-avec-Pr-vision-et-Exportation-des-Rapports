# Application de Gestion des Stocks avec Prévision et Exportation des Rapports (Projet 27)

Application Python modulaire de gestion de stocks multi-dépôts par lots, incluant l'allocation **FEFO** (*First Expired, First Out*), les transferts atomiques inter-dépôts, la prévision de demande par moyenne mobile, un tableau de bord interactif **Dash/Plotly** et l'exportation automatique de rapports CSV.

---

## Équipe

* **SOFIA GHAZALI** — Gestion des données (`data/`), logique de stock & FEFO (`modules/inventory.py`), transferts atomiques (`modules/transferts.py`), tests unitaires (`tests/test_stocks.py`, `tests/test_transferts.py`).
* **KAWTAR MOUSTAGHFIR** — Prévisions & rééquilibrage (`modules/previsions.py`), alertes & exports CSV (`modules/rapports.py`), tests de prévision (`tests/test_previsions.py`), interface console (`main.py`) et tableau de bord interactif (`app.py`).

---

## Structure du projet

```text
.
├── app.py                   # Tableau de bord web interactif (Dash / Plotly)
├── main.py                  # Interface console (menu interactif)
├── data/
│   ├── produits.csv         # 20 références produits (périssables et non périssables)
│   ├── depots.csv           # 3 dépôts (D1, D2, D3)
│   ├── lots.csv             # Lots en stock avec dates d'entrée et de péremption
│   └── mouvements.csv       # Historique des ENTREE, SORTIE et TRANSFERT
├── modules/
│   ├── inventory.py         # Chargement/sauvegarde, stock disponible et allocation FEFO
│   ├── transferts.py        # Transferts atomiques avec conservation du stock global
│   ├── previsions.py        # Estimation des besoins et plan transfert avant achat
│   └── rapports.py          # Détection des lots à risque, graphiques Matplotlib et exports CSV
├── exports/                 # Rapports CSV générés (etat_stocks, lots_a_risque, plan_reappro)
├── tests/
│   ├── test_stocks.py
│   ├── test_transferts.py
│   └── test_previsions.py
└── README.md
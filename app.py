from pathlib import Path
import pandas as pd
from dash import Dash, html, dcc, dash_table, Input, Output, State
import plotly.graph_objects as go

from modules.previsions import estimate_demand, get_replenishment_plan
from modules.rapports import (
    get_at_risk_lots,
    export_stock_report,
    export_at_risk_report,
    export_replenishment_plan,
)

DATA_DIR = Path("data")


def load_data():
    df_lots = pd.read_csv(DATA_DIR / "lots.csv")
    df_mouvements = pd.read_csv(DATA_DIR / "mouvements.csv")
    return df_lots, df_mouvements


app = Dash(__name__)
app.title = "Projet 27 - Gestion des Stocks"

app.layout = html.Div(
    style={"fontFamily": "Arial, sans-serif", "padding": "20px", "backgroundColor": "#f4f6f9", "minHeight": "100vh"},
    children=[
        html.H1("📦 Tableau de Bord — Gestion des Stocks & Prévisions", style={"color": "#1e293b", "marginBottom": "5px"}),
        html.P("Projet 27 : Suivi temps réel par lots, FEFO, prévisions et rééquilibrage", style={"color": "#64748b", "marginTop": "0"}),

        # Controls bar
        html.Div(
            style={"display": "flex", "gap": "20px", "alignItems": "center", "marginBottom": "20px", "flexWrap": "wrap"},
            children=[
                html.Div(
                    style={"width": "250px"},
                    children=[
                        html.Label("Filtrer par dépôt :", style={"fontWeight": "bold"}),
                        dcc.Dropdown(
                            id="depot-filter",
                            options=[
                                {"label": "Tous les dépôts", "value": "ALL"},
                                {"label": "Dépôt D1", "value": "D1"},
                                {"label": "Dépôt D2", "value": "D2"},
                                {"label": "Dépôt D3", "value": "D3"},
                            ],
                            value="ALL",
                            clearable=False,
                        ),
                    ],
                ),
                html.Div(
                    style={"width": "250px"},
                    children=[
                        html.Label("Horizon de prévision (jours) :", style={"fontWeight": "bold"}),
                        dcc.Slider(
                            id="horizon-slider",
                            min=7,
                            max=30,
                            step=7,
                            value=7,
                            marks={7: "7j", 14: "14j", 21: "21j", 30: "30j"},
                        ),
                    ],
                ),
                html.Button(
                    "📥 Exporter les rapports CSV",
                    id="export-btn",
                    n_clicks=0,
                    style={
                        "backgroundColor": "#2563eb",
                        "color": "white",
                        "border": "none",
                        "padding": "10px 18px",
                        "borderRadius": "6px",
                        "cursor": "pointer",
                        "fontWeight": "bold",
                        "marginTop": "18px",
                    },
                ),
                html.Span(id="export-status", style={"color": "#16a34a", "fontWeight": "bold", "marginTop": "18px"}),
            ],
        ),

        # KPI Cards
        html.Div(id="kpi-container", style={"display": "flex", "gap": "15px", "marginBottom": "20px", "flexWrap": "wrap"}),

        # Chart
        html.Div(
            style={"backgroundColor": "white", "padding": "15px", "borderRadius": "8px", "boxShadow": "0 1px 3px rgba(0,0,0,0.1)", "marginBottom": "20px"},
            children=[dcc.Graph(id="stock-chart")],
        ),

        # Tables Row
        html.Div(
            style={"display": "grid", "gridTemplateColumns": "1fr 1fr", "gap": "20px"},
            children=[
                html.Div(
                    style={"backgroundColor": "white", "padding": "15px", "borderRadius": "8px", "boxShadow": "0 1px 3px rgba(0,0,0,0.1)"},
                    children=[
                        html.H3("⚠️ Lots à risque (Périmés / Bientôt périmés)", style={"marginTop": "0", "color": "#dc2626"}),
                        html.Div(id="at-risk-table"),
                    ],
                ),
                html.Div(
                    style={"backgroundColor": "white", "padding": "15px", "borderRadius": "8px", "boxShadow": "0 1px 3px rgba(0,0,0,0.1)"},
                    children=[
                        html.H3("🔮 Plan de réapprovisionnement", style={"marginTop": "0", "color": "#0284c7"}),
                        html.Div(id="plan-table"),
                    ],
                ),
            ],
        ),
    ],
)


@app.callback(
    [
        Output("kpi-container", "children"),
        Output("stock-chart", "figure"),
        Output("at-risk-table", "children"),
        Output("plan-table", "children"),
    ],
    [Input("depot-filter", "value"), Input("horizon-slider", "value")],
)
def update_dashboard(selected_depot, horizon_days):
    df_lots, df_mouvements = load_data()

    # Classify valid vs expired
    lots = df_lots.copy()
    lots["date_peremption_dt"] = pd.to_datetime(lots["date_peremption"], errors="coerce")
    today_ts = pd.Timestamp.today().normalize()
    lots["est_perime"] = lots["date_peremption_dt"].notna() & (lots["date_peremption_dt"] < today_ts)
    lots["qte_valide"] = lots["quantite"].where(~lots["est_perime"], 0)
    lots["qte_perimee"] = lots["quantite"].where(lots["est_perime"], 0)

    filtered_lots = lots if selected_depot == "ALL" else lots[lots["depot_id"] == selected_depot]

    total_valide = int(filtered_lots["qte_valide"].sum())
    total_perime = int(filtered_lots["qte_perimee"].sum())
    at_risk_df = get_at_risk_lots(filtered_lots.drop(columns=["date_peremption_dt", "est_perime", "qte_valide", "qte_perimee"]), days_threshold=15)
    nb_at_risk = len(at_risk_df)

    card_style = {
        "backgroundColor": "white",
        "padding": "15px 20px",
        "borderRadius": "8px",
        "boxShadow": "0 1px 3px rgba(0,0,0,0.1)",
        "flex": "1",
        "minWidth": "180px",
    }

    kpis = [
        html.Div([html.Div("Stock Valide", style={"color": "#64748b", "fontSize": "14px"}), html.Div(f"{total_valide}", style={"fontSize": "28px", "fontWeight": "bold", "color": "#16a34a"})], style=card_style),
        html.Div([html.Div("Stock Périmé", style={"color": "#64748b", "fontSize": "14px"}), html.Div(f"{total_perime}", style={"fontSize": "28px", "fontWeight": "bold", "color": "#dc2626"})], style=card_style),
        html.Div([html.Div("Lots à risque (≤ 15j)", style={"color": "#64748b", "fontSize": "14px"}), html.Div(f"{nb_at_risk}", style={"fontSize": "28px", "fontWeight": "bold", "color": "#f59e0b"})], style=card_style),
    ]

    # Plotly bar chart
    grouped = filtered_lots.groupby("depot_id", as_index=False)[["qte_valide", "qte_perimee"]].sum()
    fig = go.Figure(
        data=[
            go.Bar(name="Stock valide", x=grouped["depot_id"], y=grouped["qte_valide"], marker_color="#2ecc71"),
            go.Bar(name="Stock périmé", x=grouped["depot_id"], y=grouped["qte_perimee"], marker_color="#e74c3c"),
        ]
    )
    fig.update_layout(barmode="group", title="Niveaux de stock par dépôt (Valide vs Périmé)", xaxis_title="Dépôt", yaxis_title="Quantité", margin={"l": 40, "r": 20, "t": 40, "b": 40})

    # At-risk table
    if at_risk_df.empty:
        at_risk_view = html.P("Aucun lot à risque.", style={"color": "#16a34a"})
    else:
        at_risk_display = at_risk_df[["lot_id", "produit_id", "depot_id", "quantite", "date_peremption", "statut_risque"]].copy()
        at_risk_display["date_peremption"] = at_risk_display["date_peremption"].astype(str)
        at_risk_view = dash_table.DataTable(
            data=at_risk_display.to_dict("records"),
            columns=[{"name": c, "id": c} for c in at_risk_display.columns],
            page_size=6,
            style_table={"overflowX": "auto"},
            style_cell={"textAlign": "left", "padding": "6px", "fontSize": "13px"},
            style_data_conditional=[
                {"if": {"filter_query": '{statut_risque} = "EXPIRED"'}, "backgroundColor": "#fee2e2", "color": "#991b1b", "fontWeight": "bold"}
            ],
        )

    # Replenishment plan table
    plan_df = get_replenishment_plan(df_lots, df_mouvements, lookback_days=30, horizon_days=horizon_days)
    if selected_depot != "ALL" and not plan_df.empty:
        plan_df = plan_df[(plan_df["depot_dest"] == selected_depot) | (plan_df["depot_source"] == selected_depot)]

    if plan_df.empty:
        plan_view = html.P(f"Aucun besoin urgent sur les {horizon_days} prochains jours.", style={"color": "#16a34a"})
    else:
        plan_view = dash_table.DataTable(
            data=plan_df.to_dict("records"),
            columns=[{"name": c, "id": c} for c in plan_df.columns],
            page_size=6,
            style_table={"overflowX": "auto"},
            style_cell={"textAlign": "left", "padding": "6px", "fontSize": "13px"},
        )

    return kpis, fig, at_risk_view, plan_view


@app.callback(
    Output("export-status", "children"),
    Input("export-btn", "n_clicks"),
    State("horizon-slider", "value"),
    prevent_initial_call=True,
)
def handle_export(n_clicks, horizon_days):
    df_lots, df_mouvements = load_data()
    export_stock_report(df_lots)
    export_at_risk_report(df_lots, days_threshold=15)
    plan_df = get_replenishment_plan(df_lots, df_mouvements, horizon_days=horizon_days)
    export_replenishment_plan(plan_df)
    return "✓ 3 fichiers CSV exportés dans exports/"


if __name__ == "__main__":
    app.run(debug=True)
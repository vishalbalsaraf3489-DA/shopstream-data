"""ShopStream dashboard. Run from the project root: streamlit run dashboard/app.py"""

import os
import sys
from pathlib import Path

import altair as alt
import duckdb
import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.common.config import lake_bucket, require

st.set_page_config(page_title="ShopStream", layout="wide")

DARK = st.context.theme.type == "dark"
BLUE, ORANGE = ("#338ced", "#e76624") if DARK else ("#257de0", "#f47230")
# Low values fade into the background, in light and dark mode alike.
HEAT = ["#0e3d7e", "#6aabf1"] if DARK else ["#cce3fd", "#0e3d7e"]


@st.cache_data(ttl=300, show_spinner="Reading the marts...")
def load(name: str) -> pd.DataFrame:
    with duckdb.connect() as conn:
        conn.execute("install httpfs; load httpfs")
        for setting, value in {
            "s3_endpoint": os.getenv("MINIO_ENDPOINT", "127.0.0.1:9000"),
            "s3_access_key_id": require("MINIO_ROOT_USER"),
            "s3_secret_access_key": require("MINIO_ROOT_PASSWORD"),
            "s3_url_style": "path",
        }.items():
            conn.execute(f"set {setting} = $value", {"value": value})
        conn.execute("set s3_use_ssl = false")
        frame = conn.execute(f"from 's3://{lake_bucket()}/marts/{name}.parquet'").df()
    for column in frame.columns:
        if column.endswith(("_date", "_month")):
            frame[column] = pd.to_datetime(frame[column])
        elif pd.api.types.is_object_dtype(frame[column]) and "revenue" in column:
            frame[column] = frame[column].astype(float)
    return frame


def show(title: str, chart: alt.Chart, data: pd.DataFrame, note: str = "") -> None:
    """Draw one chart with its title, an optional note and the numbers behind it."""
    st.subheader(title)
    if note:
        st.caption(note)
    st.altair_chart(chart, width="stretch")
    with st.expander("Show as table"):
        st.dataframe(data, hide_index=True, width="stretch")


def bars(data: pd.DataFrame, value: str, name: str, title: str, fmt: str, sort="-x") -> alt.Chart:
    base = alt.Chart(data).encode(
        x=alt.X(f"{value}:Q", title=title, axis=alt.Axis(format=fmt, tickCount=5)),
        y=alt.Y(f"{name}:N", title=None, sort=sort, axis=alt.Axis(labelLimit=220)),
        tooltip=[
            alt.Tooltip(f"{name}:N", title=" "),
            alt.Tooltip(f"{value}:Q", title=title, format=fmt),
        ],
    )
    return base.mark_bar(color=BLUE, cornerRadiusEnd=4, height={"band": 0.7}).properties(
        height=28 * len(data) + 45
    )


def money(value: float) -> str:
    return f"R$ {value / 1e6:,.2f}M" if value >= 1e6 else f"R$ {value:,.0f}"


st.title("ShopStream")

revenue = load("mart_daily_revenue")
first, last = revenue["order_date"].min().date(), revenue["order_date"].max().date()
finance, operations, marketing, product = st.tabs(["Finance", "Operations", "Marketing", "Product"])

with finance:
    picked = st.date_input("Order dates", (first, last), min_value=first, max_value=last)
    if len(picked) != 2:
        st.info("Pick an end date.")
    else:
        start, end = map(pd.Timestamp, picked)
        days = revenue[revenue["order_date"].between(start, end)]
        total, orders = days["revenue"].sum(), int(days["revenue_orders"].sum())
        tiles = st.columns(4)
        tiles[0].metric("Revenue", money(total))
        tiles[1].metric("Orders", f"{orders:,}")
        tiles[2].metric("Average order", f"R$ {total / orders:,.2f}" if orders else "-")
        tiles[3].metric("Canceled or unavailable", f"{int(days['orders_placed'].sum()) - orders:,}")

        monthly = (
            days.assign(month=days["order_date"].dt.to_period("M").dt.to_timestamp())
            .groupby("month", as_index=False)[["item_revenue", "freight_revenue"]]
            .sum()
            .rename(columns={"item_revenue": "Items", "freight_revenue": "Freight"})
        )
        stacked = monthly.melt("month", var_name="Part", value_name="Revenue")
        stacked["Order"] = stacked["Part"].map({"Items": 0, "Freight": 1})
        chart = (
            alt.Chart(stacked)
            .mark_bar(width={"band": 0.7})
            .encode(
                x=alt.X(
                    "yearmonth(month):O", title=None, axis=alt.Axis(format="%b %y", labelAngle=-45)
                ),
                y=alt.Y("Revenue:Q", title="Revenue (R$)", axis=alt.Axis(format="~s", tickCount=5)),
                color=alt.Color(
                    "Part:N",
                    scale=alt.Scale(domain=["Items", "Freight"], range=[BLUE, ORANGE]),
                    legend=alt.Legend(title=None, orient="top"),
                ),
                order="Order:Q",
                tooltip=[
                    alt.Tooltip("yearmonth(month):T", title="Month", format="%B %Y"),
                    "Part:N",
                    alt.Tooltip("Revenue:Q", title="R$", format=",.0f"),
                ],
            )
            .properties(height=320)
        )
        show(
            "Revenue by month",
            chart,
            monthly,
            "Items plus freight, by purchase date. Canceled and unavailable orders are excluded.",
        )

        categories = load("mart_category_revenue")
        months = categories["order_month"].between(start.replace(day=1), end)
        top = (
            categories[months]
            .groupby("category", as_index=False)[["item_revenue", "items_sold"]]
            .sum()
            .nlargest(10, "item_revenue")
        )
        top["category"] = top["category"].str.replace("_", " ")
        show(
            "Top 10 categories",
            bars(top, "item_revenue", "category", "Item revenue (R$)", "~s"),
            top,
            "Whole months, including the months the chosen dates start and end in.",
        )

with operations:
    delivery = load("mart_delivery_performance")
    states = st.multiselect("Customer states", sorted(delivery["customer_state"].unique()))
    if states:
        delivery = delivery[delivery["customer_state"].isin(states)]
    sums = delivery.drop(columns=["order_month", "customer_state"]).sum()
    tiles = st.columns(4)
    tiles[0].metric("Delivered orders", f"{int(sums['delivered_orders']):,}")
    tiles[1].metric("Late deliveries", f"{sums['late_orders'] / sums['timed_orders']:.1%}")
    tiles[2].metric(
        "Average delivery", f"{sums['total_delivery_days'] / sums['timed_orders']:.1f} days"
    )
    tiles[3].metric(
        "Average review", f"{sums['total_review_score'] / sums['reviewed_orders']:.2f} / 5"
    )

    def late_share(column: str, minimum: int) -> pd.DataFrame:
        grouped = delivery.groupby(column, as_index=False)[["late_orders", "timed_orders"]].sum()
        grouped = grouped[grouped["timed_orders"] >= minimum]
        return grouped.assign(late_share=grouped["late_orders"] / grouped["timed_orders"])

    by_month = late_share("order_month", 30)
    line = (
        alt.Chart(by_month)
        .mark_line(color=BLUE, strokeWidth=2, point=alt.OverlayMarkDef(size=64, color=BLUE))
        .encode(
            x=alt.X("order_month:T", title=None, axis=alt.Axis(format="%b %y")),
            y=alt.Y(
                "late_share:Q", title="Late deliveries", axis=alt.Axis(format=".0%", tickCount=5)
            ),
            tooltip=[
                alt.Tooltip("order_month:T", title="Month", format="%B %Y"),
                alt.Tooltip("late_share:Q", title="Late", format=".1%"),
                alt.Tooltip("timed_orders:Q", title="Deliveries", format=","),
            ],
        )
        .properties(height=300)
    )
    show(
        "Late deliveries by purchase month",
        line,
        by_month,
        "Late means delivered after the date promised to the customer. "
        "Months with fewer than 30 deliveries are left out.",
    )
    by_state = late_share("customer_state", 30)
    show(
        "Late deliveries by customer state",
        bars(by_state, "late_share", "customer_state", "Late deliveries", ".0%"),
        by_state.sort_values("late_share", ascending=False),
        "States with fewer than 30 deliveries are left out.",
    )

with marketing:
    st.info("Browsing data here is simulated. Only the purchases are real orders.")
    sessions = load("mart_channel_performance")
    if sessions.empty:
        st.write("No events yet. Run `python -m src.streaming.generate_events`.")
    else:
        channels = st.multiselect("Channels", sorted(sessions["channel"].unique()))
        if channels:
            sessions = sessions[sessions["channel"].isin(channels)]
        stages = {
            "All sessions": "sessions",
            "Viewed a product": "product_view_sessions",
            "Added to cart": "cart_sessions",
            "Started checkout": "checkout_sessions",
            "Purchased": "purchase_sessions",
        }
        funnel = pd.DataFrame(
            {"Stage": list(stages), "Sessions": [int(sessions[c].sum()) for c in stages.values()]}
        )
        funnel["Share"] = funnel["Sessions"] / funnel["Sessions"].iloc[0]
        show(
            "Session funnel",
            bars(funnel, "Sessions", "Stage", "Sessions", ",.0f", sort=list(stages)),
            funnel,
        )
        by_channel = sessions.groupby("channel", as_index=False)[
            ["sessions", "purchase_sessions", "revenue"]
        ].sum()
        by_channel["conversion"] = by_channel["purchase_sessions"] / by_channel["sessions"]
        show(
            "Revenue by channel",
            bars(by_channel, "revenue", "channel", "Revenue (R$)", "~s"),
            by_channel.sort_values("revenue", ascending=False),
            "The channel of each session is simulated.",
        )

with product:
    cohorts = load("mart_customer_cohorts")
    customers = cohorts[cohorts["months_since_first"] == 0]["active_customers"].sum()
    # Month 0 is always 100%, and tiny early cohorts are noise.
    repeat = cohorts[
        cohorts["months_since_first"].between(1, 12) & (cohorts["cohort_size"] >= 100)
    ].copy()
    repeat["share"] = repeat["active_customers"] / repeat["cohort_size"]
    st.metric("Customers", f"{int(customers):,}")
    heat = (
        alt.Chart(repeat)
        .mark_rect(cornerRadius=2)
        .encode(
            x=alt.X(
                "months_since_first:O",
                title="Months since first order",
                axis=alt.Axis(labelAngle=0),
                scale=alt.Scale(paddingInner=0.05),
            ),
            y=alt.Y(
                "yearmonth(cohort_month):O",
                title="First order",
                axis=alt.Axis(format="%b %y"),
                scale=alt.Scale(paddingInner=0.08),
            ),
            color=alt.Color(
                "share:Q",
                title="Bought again",
                scale=alt.Scale(range=HEAT, domainMin=0),
                legend=alt.Legend(format=".1%"),
            ),
            tooltip=[
                alt.Tooltip("yearmonth(cohort_month):T", title="First order", format="%B %Y"),
                alt.Tooltip("months_since_first:O", title="Months later"),
                alt.Tooltip("share:Q", title="Bought again", format=".2%"),
                alt.Tooltip("active_customers:Q", title="Customers", format=","),
            ],
        )
        .properties(height=520)
    )
    show(
        "Customers who buy again",
        heat,
        repeat,
        "Share of each month's new customers who ordered again. Blank means nobody did, "
        "or the month is after the data ends.",
    )

from pathlib import Path
import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="E-Commerce Analytics Dashboard (2017–2018)",
    layout="wide",
)

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR / "data" / "main_data.csv"
if not DATA_PATH.exists():
    DATA_PATH = Path(__file__).resolve().parent / "data" / "main_data.csv"


@st.cache_data
def load_data(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path)
    for col in [
        "order_purchase_timestamp",
        "order_delivered_customer_date",
        "order_estimated_delivery_date",
    ]:
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors="coerce")

    if "order_year_month" not in df.columns and "order_purchase_timestamp" in df.columns:
        df["order_year_month"] = df["order_purchase_timestamp"].dt.to_period("M").astype(str)

    if "total_item_value" not in df.columns and {"price", "freight_value"}.issubset(df.columns):
        df["total_item_value"] = df["price"] + df["freight_value"]

    df["product_category_name_english"] = df["product_category_name_english"].fillna("unknown")
    return df


if not DATA_PATH.exists():
    st.error(
        f"File data tidak ditemukan di: {DATA_PATH}. "
        "Pastikan main_data.csv berada di folder proyek_analisis_data/data/."
    )
    st.stop()

df = load_data(DATA_PATH)

# Sidebar filters
st.sidebar.header("Filter Data")

months = sorted(df["order_year_month"].dropna().unique().tolist())
selected_months = st.sidebar.multiselect(
    "Periode Bulan (YYYY-MM)",
    options=months,
    default=months,
)

delivery_options = sorted(df["delivery_status"].dropna().unique().tolist())
selected_delivery = st.sidebar.multiselect(
    "Status Pengiriman",
    options=delivery_options,
    default=delivery_options,
)

categories = sorted(df["product_category_name_english"].dropna().unique().tolist())
selected_categories = st.sidebar.multiselect(
    "Kategori Produk (Opsional — kosongkan untuk semua)",
    options=categories,
    default=[],
)

top_n = st.sidebar.slider("Jumlah Kategori Top / Bottom", min_value=3, max_value=10, value=5)

filtered_df = df[
    df["order_year_month"].isin(selected_months)
    & df["delivery_status"].isin(selected_delivery)
].copy()

if selected_categories:
    filtered_df = filtered_df[
        filtered_df["product_category_name_english"].isin(selected_categories)
    ].copy()

# Header
st.title("E-Commerce Performance Dashboard (2017–2018)")
st.caption(
    "Analisis berbasis pesanan berstatus delivered dengan tanggal terima valid "
    "(konsolidasi dari main_data.csv)."
)

if filtered_df.empty:
    st.warning("Tidak ada data yang cocok dengan kombinasi filter saat ini.")
    st.stop()

# KPI Cards (order-level deduplication untuk metrik ulasan & ketepatan waktu)
orders_unique = filtered_df.drop_duplicates("order_id")

total_revenue = filtered_df["price"].sum()
total_with_freight = (
    filtered_df["total_item_value"].sum()
    if "total_item_value" in filtered_df.columns
    else total_revenue
)
total_orders = filtered_df["order_id"].nunique()
avg_review = orders_unique["review_score"].mean()
late_orders = (orders_unique["delivery_status"] == "Late (> Estimated)").sum()
late_rate = (late_orders / len(orders_unique) * 100) if len(orders_unique) > 0 else 0.0

k1, k2, k3, k4 = st.columns(4)
k1.metric("Total Revenue (Price)", f"{total_revenue:,.2f}")
k2.metric("Unique Delivered Orders", f"{total_orders:,}")
k3.metric("Avg Review Score", f"{avg_review:.2f}" if pd.notna(avg_review) else "N/A")
k4.metric("Late Delivery Rate", f"{late_rate:.2f}%")

st.divider()

# ==============================================================================
# Pertanyaan 1: Pendapatan per Kategori & Tren Pesanan Bulanan
# ==============================================================================
st.subheader("1. Kinerja Kategori Produk & Tren Pesanan Bulanan")

cat_perf = (
    filtered_df.groupby("product_category_name_english", as_index=False)
    .agg(
        total_revenue=("price", "sum"),
        total_with_freight=("total_item_value", "sum"),
        unique_orders=("order_id", "nunique"),
        total_items=("product_id", "count"),
        avg_price=("price", "mean"),
    )
    .sort_values("total_revenue", ascending=False)
)

top_cat = cat_perf.head(top_n).sort_values("total_revenue", ascending=True)
bot_cat = cat_perf.tail(top_n).sort_values("total_revenue", ascending=True)

monthly_ord = (
    filtered_df.groupby("order_year_month", as_index=False)
    .agg(
        unique_orders=("order_id", "nunique"),
        item_revenue=("price", "sum"),
    )
    .sort_values("order_year_month")
)

plt.style.use("seaborn-v0_8-whitegrid")
fig_q1, axes_q1 = plt.subplots(1, 3, figsize=(20, 5.5))

bars_top = axes_q1[0].barh(
    top_cat["product_category_name_english"],
    top_cat["total_revenue"],
    color="#2b6cb0",
)
axes_q1[0].set_title(f"Top {top_n} Kategori Pendapatan (price)", fontsize=11, fontweight="bold")
axes_q1[0].set_xlabel("Total Pendapatan Produk")
axes_q1[0].set_xlim(0, top_cat["total_revenue"].max() * 1.24)
for b in bars_top:
    w = b.get_width()
    axes_q1[0].text(
        w + top_cat["total_revenue"].max() * 0.015,
        b.get_y() + b.get_height() / 2,
        f"{w:,.0f}",
        va="center",
        fontsize=8.5,
    )

bars_bot = axes_q1[1].barh(
    bot_cat["product_category_name_english"],
    bot_cat["total_revenue"],
    color="#c53030",
)
axes_q1[1].set_title(f"Bottom {top_n} Kategori Pendapatan (price)", fontsize=11, fontweight="bold")
axes_q1[1].set_xlabel("Total Pendapatan Produk")
axes_q1[1].set_xlim(0, bot_cat["total_revenue"].max() * 1.28)
for b in bars_bot:
    w = b.get_width()
    axes_q1[1].text(
        w + bot_cat["total_revenue"].max() * 0.02,
        b.get_y() + b.get_height() / 2,
        f"{w:,.2f}",
        va="center",
        fontsize=8.5,
    )

axes_q1[2].plot(
    monthly_ord["order_year_month"],
    monthly_ord["unique_orders"],
    marker="o",
    color="#2f855a",
    linewidth=2,
)
axes_q1[2].set_title("Tren Pesanan Unik Bulanan", fontsize=11, fontweight="bold")
axes_q1[2].set_xlabel("Periode Bulan (YYYY-MM)")
axes_q1[2].set_ylabel("Jumlah Pesanan Unik")
axes_q1[2].tick_params(axis="x", rotation=45, labelsize=8)
axes_q1[2].set_ylim(0, monthly_ord["unique_orders"].max() * 1.22)

if not monthly_ord.empty:
    peak = monthly_ord.loc[monthly_ord["unique_orders"].idxmax()]
    axes_q1[2].annotate(
        f"Puncak: {int(peak['unique_orders']):,}\n({peak['order_year_month']})",
        xy=(peak["order_year_month"], peak["unique_orders"]),
        xytext=(0, 10),
        textcoords="offset points",
        ha="center",
        fontsize=8,
        fontweight="bold",
        color="#1c4532",
    )

plt.tight_layout()
st.pyplot(fig_q1, width="stretch")
plt.close(fig_q1)

with st.expander("Lihat Tabel Ringkasan Kategori (Q1)"):
    st.dataframe(cat_perf.head(20), width="stretch")

st.divider()

# ==============================================================================
# Pertanyaan 2: Ketepatan Pengiriman vs Review Score
# ==============================================================================
st.subheader("2. Dampak Ketepatan Pengiriman terhadap Review Score")

q2_orders = orders_unique.dropna(subset=["review_score"]).copy()

if q2_orders.empty:
    st.info("Tidak ada data review_score pada filter yang dipilih.")
else:
    q2_summary = (
        q2_orders.groupby("delivery_status", as_index=False)
        .agg(
            total_orders=("order_id", "count"),
            mean_review_score=("review_score", "mean"),
            median_review_score=("review_score", "median"),
            pct_low_score_1_2=("review_score", lambda s: round((s <= 2).mean() * 100, 2)),
            pct_score_5=("review_score", lambda s: round((s == 5).mean() * 100, 2)),
        )
    )
    score_dist = (
        pd.crosstab(q2_orders["delivery_status"], q2_orders["review_score"], normalize="index")
        * 100
    )

    fig_q2, axes_q2 = plt.subplots(1, 2, figsize=(14, 4.8))

    colors_q2 = [
        "#c53030" if "Late" in s else "#2b6cb0"
        for s in q2_summary["delivery_status"]
    ]
    bars_q2 = axes_q2[0].bar(
        q2_summary["delivery_status"],
        q2_summary["mean_review_score"],
        color=colors_q2,
        width=0.48,
    )
    axes_q2[0].set_title("Rata-rata Review Score per Status Pengiriman", fontsize=11, fontweight="bold")
    axes_q2[0].set_ylabel("Rata-rata Skor (1–5)")
    axes_q2[0].set_ylim(0, 5.5)
    for b in bars_q2:
        h = b.get_height()
        axes_q2[0].text(
            b.get_x() + b.get_width() / 2,
            h + 0.12,
            f"{h:.2f}",
            ha="center",
            fontsize=10,
            fontweight="bold",
        )

    score_dist.plot(kind="bar", stacked=True, ax=axes_q2[1], colormap="RdYlGn")
    axes_q2[1].set_title("Proporsi Distribusi Skor Ulasan (%)", fontsize=11, fontweight="bold")
    axes_q2[1].set_xlabel("Status Pengiriman")
    axes_q2[1].set_ylabel("Persentase Pesanan (%)")
    axes_q2[1].tick_params(axis="x", rotation=0, labelsize=8.5)
    axes_q2[1].legend(title="Skor", bbox_to_anchor=(1.02, 1), loc="upper left")

    plt.tight_layout()
    st.pyplot(fig_q2, width="stretch")
    plt.close(fig_q2)

    with st.expander("Lihat Tabel Ringkasan Ketepatan Pengiriman (Q2)"):
        st.dataframe(q2_summary, width="stretch")

st.divider()
st.caption(f"Total nilai termasuk ongkir (freight) pada filter aktif: {total_with_freight:,.2f}")
"""
app.py  —  Study Recruitment Visualiser
A Streamlit web app for non-technical users.

Run locally:
    pip install streamlit pandas matplotlib openpyxl
    streamlit run app.py

Deploy free:
    https://streamlit.io/cloud  (connect your GitHub repo)
"""

import io
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import streamlit as st

# ── Page config ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Study Recruitment Visualiser",
    page_icon="🔬",
    layout="wide",
)

# ── Custom CSS ─────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@300;400;500;600&family=DM+Serif+Display&display=swap');

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
}
h1, h2, h3 {
    font-family: 'DM Serif Display', serif;
}

/* Header banner */
.hero {
    background: linear-gradient(135deg, #0d3b5e 0%, #1a6b8a 60%, #22a5b5 100%);
    border-radius: 16px;
    padding: 2.5rem 2.8rem;
    margin-bottom: 2rem;
    color: white;
}
.hero h1 { color: white; margin: 0 0 0.4rem 0; font-size: 2.2rem; }
.hero p  { color: rgba(255,255,255,0.82); margin: 0; font-size: 1.05rem; }

/* Metric cards */
.metric-row { display: flex; gap: 1rem; margin-bottom: 1.5rem; flex-wrap: wrap; }
.metric-card {
    background: #f7fbfd;
    border: 1px solid #d0eaf5;
    border-radius: 12px;
    padding: 1rem 1.4rem;
    flex: 1;
    min-width: 130px;
}
.metric-card .val {
    font-size: 2rem; font-weight: 600; color: #0d3b5e; line-height: 1;
}
.metric-card .lbl {
    font-size: 0.78rem; color: #6c8fa0; margin-top: 0.25rem; font-weight: 500; text-transform: uppercase; letter-spacing: 0.05em;
}

/* Upload zone */
.upload-hint {
    background: #f0f8ff;
    border: 2px dashed #22a5b5;
    border-radius: 12px;
    padding: 1.2rem 1.5rem;
    text-align: center;
    color: #0d3b5e;
    font-size: 0.95rem;
    margin-bottom: 1rem;
}

/* Section divider */
.section-label {
    font-family: 'DM Serif Display', serif;
    color: #0d3b5e;
    font-size: 1.35rem;
    margin: 1.8rem 0 0.8rem 0;
    border-bottom: 2px solid #d0eaf5;
    padding-bottom: 0.4rem;
}

/* Download button */
.stDownloadButton > button {
    background: #0d3b5e !important;
    color: white !important;
    border-radius: 8px !important;
    font-weight: 500 !important;
    border: none !important;
}
.stDownloadButton > button:hover {
    background: #1a6b8a !important;
}
</style>
""", unsafe_allow_html=True)

# ── Hero banner ────────────────────────────────────────────────────────────────
st.markdown("""
<div class="hero">
  <h1>🔬 Study Recruitment Visualiser</h1>
  <p>Upload your study Excel file to explore recruitment trends over time.</p>
</div>
""", unsafe_allow_html=True)

# ── Sidebar ────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### ⚙️ Settings")
    col_name = st.text_input(
        "Date column name",
        value="RANDOMIZED_AT_RAW",
        help="The column containing enrolment dates in your Excel file."
    )
    date_fmt = st.text_input(
        "Date format",
        value="%d %b %Y %H:%M:%S",
        help="Python strptime format. Default handles '27 MAY 2025 09:58:48'."
    )
    st.markdown("---")
    st.markdown("**Chart options**")
    show_points = st.checkbox("Show daily data points on box plot", value=True)
    bar_color   = st.color_picker("Bar chart colour",  "#2E86AB")
    box_color   = st.color_picker("Box fill colour",   "#D6EAF8")
    dot_color   = st.color_picker("Data point colour", "#1A5276")
    median_color= st.color_picker("Median line colour","#E74C3C")
    st.markdown("---")
    st.caption("Built with Streamlit · designed for clinical study teams")


# ── File upload ────────────────────────────────────────────────────────────────
st.markdown('<div class="upload-hint">📂 Upload your Excel file (.xlsx) — no data leaves your browser session</div>', unsafe_allow_html=True)
uploaded = st.file_uploader("", type=["xlsx"], label_visibility="collapsed")

if not uploaded:
    st.info("Waiting for a file upload…")
    st.stop()

# ── Parse data ─────────────────────────────────────────────────────────────────
@st.cache_data(show_spinner="Reading file…")
def load_data(file_bytes, col, fmt):
    df = pd.read_excel(io.BytesIO(file_bytes))
    if col not in df.columns:
        return None, f"Column **'{col}'** not found. Columns in file: {list(df.columns)}"
    df["date_parsed"] = pd.to_datetime(df[col], format=fmt, errors="coerce")
    n_bad = df["date_parsed"].isna().sum()
    df = df.dropna(subset=["date_parsed"])
    df["date_only"]     = df["date_parsed"].dt.normalize()
    df["month_period"]  = df["date_parsed"].dt.to_period("M")
    return df, n_bad

file_bytes = uploaded.read()
df, parse_issue = load_data(file_bytes, col_name, date_fmt)

if df is None:
    st.error(parse_issue)
    st.stop()
if isinstance(parse_issue, int) and parse_issue > 0:
    st.warning(f"{parse_issue} row(s) had unreadable dates and were excluded.")

# ── Summary metrics ────────────────────────────────────────────────────────────
total      = len(df)
n_months   = df["month_period"].nunique()
n_days     = df["date_only"].nunique()
daily_med  = df.groupby("date_only").size().median()
date_range = f"{df['date_parsed'].min().strftime('%d %b %Y')} – {df['date_parsed'].max().strftime('%d %b %Y')}"

st.markdown(f"""
<div class="metric-row">
  <div class="metric-card"><div class="val">{total:,}</div><div class="lbl">Total participants</div></div>
  <div class="metric-card"><div class="val">{n_months}</div><div class="lbl">Months of recruitment</div></div>
  <div class="metric-card"><div class="val">{n_days}</div><div class="lbl">Active recruitment days</div></div>
  <div class="metric-card"><div class="val">{daily_med:.1f}</div><div class="lbl">Median per day</div></div>
  <div class="metric-card" style="flex:2;min-width:220px"><div class="val" style="font-size:1.1rem;padding-top:0.4rem">{date_range}</div><div class="lbl">Study period</div></div>
</div>
""", unsafe_allow_html=True)

# ── Shared helper: build monthly structures ────────────────────────────────────
def monthly_counts(df):
    counts = df.groupby("month_period").size()
    full   = pd.period_range(counts.index.min(), counts.index.max(), freq="M")
    return counts.reindex(full, fill_value=0)

def monthly_daily_data(df):
    daily    = df.groupby("date_only").size().rename("count").reset_index()
    daily["month_period"] = daily["date_only"].dt.to_period("M")
    full     = pd.period_range(df["month_period"].min(), df["month_period"].max(), freq="M")
    months, data = [], []
    for p in full:
        subset = daily[daily["month_period"] == p]["count"].values
        months.append(p.strftime("%b\n%Y"))
        data.append(subset if len(subset) else np.array([0]))
    return months, data

# ── Tab layout ─────────────────────────────────────────────────────────────────
tab1, tab2, tab3 = st.tabs(["📊 Monthly Bar Chart", "📦 Box & Whisker Plot", "📋 Data Table"])

# ───────────────────────────── TAB 1: Bar chart ────────────────────────────────
with tab1:
    st.markdown('<div class="section-label">Participants recruited per month</div>', unsafe_allow_html=True)

    counts = monthly_counts(df)
    labels = [p.strftime("%b\n%Y") for p in counts.index]
    values = counts.values
    n = len(labels)

    fig1, ax1 = plt.subplots(figsize=(max(10, n * 0.7), 5.5))
    bars = ax1.bar(labels, values, color=bar_color, edgecolor="white", linewidth=0.6)
    for bar, val in zip(bars, values):
        if val > 0:
            ax1.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.15,
                     str(val), ha="center", va="bottom", fontsize=8, color="#333")
    ax1.set_xlabel("Month", fontsize=11, labelpad=8)
    ax1.set_ylabel("Participants recruited", fontsize=11, labelpad=8)
    ax1.set_title("Patient Recruitment by Month", fontsize=13, fontweight="bold", pad=12)
    ax1.yaxis.set_major_locator(plt.MaxNLocator(integer=True))
    ax1.set_ylim(0, max(values) * 1.18 + 1)
    ax1.spines[["top", "right"]].set_visible(False)
    ax1.grid(axis="y", linestyle="--", alpha=0.35)
    ax1.text(0.99, 0.97, f"Total: {int(values.sum()):,}", transform=ax1.transAxes,
             ha="right", va="top", fontsize=10, color="#555")
    plt.tight_layout()
    st.pyplot(fig1)

    buf1 = io.BytesIO()
    fig1.savefig(buf1, format="png", dpi=150, bbox_inches="tight")
    st.download_button("⬇️ Download bar chart (PNG)", buf1.getvalue(),
                       file_name="recruitment_bar_chart.png", mime="image/png")

# ───────────────────────────── TAB 2: Box plot ────────────────────────────────
with tab2:
    st.markdown('<div class="section-label">Daily recruitment distribution per month</div>', unsafe_allow_html=True)
    st.caption("Each dot = one calendar day. The box shows the interquartile range; the line is the median.")

    months_bp, data_bp = monthly_daily_data(df)
    n2 = len(months_bp)

    fig2, ax2 = plt.subplots(figsize=(max(10, n2 * 0.9), 6))

    bp = ax2.boxplot(
        data_bp,
        positions=range(1, n2 + 1),
        widths=0.45,
        patch_artist=True,
        showfliers=True,
        flierprops=dict(marker="o", markersize=4,
                        markerfacecolor=dot_color, markeredgecolor=dot_color, alpha=0.35),
        medianprops=dict(color=median_color, linewidth=2.5),
        boxprops=dict(facecolor=box_color, color="#2E86AB", linewidth=1.5),
        whiskerprops=dict(color="#2E86AB", linewidth=1.5, linestyle="--"),
        capprops=dict(color="#2E86AB", linewidth=2),
    )

    if show_points:
        np.random.seed(42)
        for i, vals in enumerate(data_bp, start=1):
            xj = i + np.random.uniform(-0.18, 0.18, size=len(vals))
            ax2.scatter(xj, vals, s=38, color=dot_color, alpha=0.65, zorder=3, linewidths=0)

    ax2.set_xticks(range(1, n2 + 1))
    ax2.set_xticklabels(months_bp, fontsize=9)
    ax2.set_xlabel("Month", fontsize=11, labelpad=8)
    ax2.set_ylabel("Participants enrolled (per day)", fontsize=11, labelpad=8)
    ax2.set_title("Daily Recruitment Distribution by Month", fontsize=13, fontweight="bold", pad=12)
    ax2.yaxis.set_major_locator(plt.MaxNLocator(integer=True))
    ax2.set_xlim(0.4, n2 + 0.6)
    ax2.set_ylim(bottom=0)
    ax2.spines[["top", "right"]].set_visible(False)
    ax2.grid(axis="y", linestyle="--", alpha=0.35, zorder=0)

    legend_handles = [
        mpatches.Patch(facecolor=box_color, edgecolor="#2E86AB", label="IQR (box)"),
        plt.Line2D([0], [0], color=median_color, linewidth=2.5, label="Median"),
        plt.Line2D([0], [0], color="#2E86AB", linewidth=1.5, linestyle="--", label="Whiskers (1.5×IQR)"),
    ]
    if show_points:
        legend_handles.append(
            plt.Line2D([0], [0], marker="o", color="w",
                       markerfacecolor=dot_color, markersize=7, alpha=0.8, label="Daily count")
        )
    ax2.legend(handles=legend_handles, loc="upper right", framealpha=0.85, fontsize=9)
    ax2.text(0.01, 0.97, f"Total enrolled: {total:,}", transform=ax2.transAxes,
             ha="left", va="top", fontsize=10, color="#555")

    plt.tight_layout()
    st.pyplot(fig2)

    buf2 = io.BytesIO()
    fig2.savefig(buf2, format="png", dpi=150, bbox_inches="tight")
    st.download_button("⬇️ Download box plot (PNG)", buf2.getvalue(),
                       file_name="recruitment_boxplot.png", mime="image/png")

# ───────────────────────────── TAB 3: Data table ──────────────────────────────
with tab3:
    st.markdown('<div class="section-label">Monthly summary table</div>', unsafe_allow_html=True)

    daily_all = df.groupby("date_only").size().rename("count").reset_index()
    daily_all["month_period"] = daily_all["date_only"].dt.to_period("M")
    summary = (
        daily_all.groupby("month_period")["count"]
        .agg(
            Total="sum",
            Active_Days="count",
            Min="min",
            Median=lambda x: round(x.median(), 1),
            Max="max",
        )
        .reset_index()
    )
    summary["month_period"] = summary["month_period"].dt.strftime("%b %Y")
    summary.columns = ["Month", "Total Recruited", "Active Days", "Min/Day", "Median/Day", "Max/Day"]
    st.dataframe(summary, use_container_width=True, hide_index=True)

    csv = summary.to_csv(index=False).encode()
    st.download_button("⬇️ Download summary (CSV)", csv,
                       file_name="recruitment_summary.csv", mime="text/csv")

import pandas as pd
import plotly.express as px
import streamlit as st
from scipy import stats

st.set_page_config(page_title="Sales analysis", page_icon="📊", layout="wide")

@st.cache_data
def load():
    return pd.read_csv("sales.csv.gz", parse_dates=["Date"], dtype={"InvoiceNo": str})

def show(fig):
    fig.update_layout(margin=dict(l=10, r=10, t=50, b=10))
    st.plotly_chart(fig, width="stretch")

data = load()
st.sidebar.header("Filters")
countries = st.sidebar.multiselect("Country", sorted(data.Country.unique()), placeholder="All countries")
first, last = data.Date.min().date(), data.Date.max().date()
picked = st.sidebar.date_input("Date range", (first, last), min_value=first, max_value=last)
df = data[data.Country.isin(countries)] if countries else data
if len(picked) == 2:
    df = df[df.Date.dt.date.between(*picked)]

st.title("Online retail sales analysis")
st.caption("UK-based online retailer, December 2010 to 9 December 2011. Cancellations, returns and postage are excluded.")
if df.empty:
    st.warning("No sales match these filters. Choose other countries or dates.")
    st.stop()

orders = df.groupby("InvoiceNo").agg(value=("Revenue", "sum"), units=("Quantity", "sum"),
                                     lines=("Revenue", "size"), date=("Date", "first"),
                                     country=("Country", "first"))
for col, (label, value) in zip(st.columns(5), [
        ("Revenue", f"£{df.Revenue.sum()/1e6:.1f}M"), ("Orders", f"{len(orders):,}"),
        ("Identified customers", f"{df.CustomerID.nunique():,}"),
        ("Mean order value", f"£{orders.value.mean():,.0f}"),
        ("Median order value", f"£{orders.value.median():,.0f}")]):
    col.metric(label, value, border=True)

overview, statistics, customers = st.tabs(["Sales overview", "Statistics", "Customers"])

with overview:
    monthly = df.groupby(df.Date.dt.to_period("M").astype(str)).Revenue.sum().rename_axis("Month").reset_index()
    show(px.line(monthly, x="Month", y="Revenue", markers=True, title="Monthly revenue (£), December 2011 covers 9 days only"))
    left, right = st.columns(2)
    with left:
        top = df.groupby("Description").Revenue.sum().nlargest(10).sort_values().reset_index()
        show(px.bar(top, x="Revenue", y="Description", orientation="h", title="Top 10 products (£)"))
    with right:
        heat = df.pivot_table(index=df.Date.dt.day_name(), columns=df.Date.dt.hour,
                              values="Revenue", aggfunc="sum")
        heat = heat.reindex([d for d in ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday",
                                         "Saturday", "Sunday"] if d in heat.index])
        show(px.imshow(heat, aspect="auto", color_continuous_scale="Teal",
                       title="Revenue by day and hour (£)", labels=dict(x="Hour", y="", color="£")))

with statistics:
    st.subheader("Descriptive statistics per order")
    table = orders[["value", "units", "lines"]].describe().T
    table["median"] = table["50%"]
    table["skew"] = orders[["value", "units", "lines"]].skew()
    table.index = ["Order value (£)", "Units", "Product lines"]
    st.dataframe(table.round(2), width="stretch")
    left, right = st.columns(2)
    with left:
        cut = orders.value.quantile(0.95)
        show(px.histogram(orders[orders.value <= cut], x="value", nbins=50,
                          title="Order value distribution (lowest 95%)", labels={"value": "£"}))
    with right:
        corr = orders[["value", "units", "lines"]].corr(method="spearman")
        show(px.imshow(corr, text_auto=".2f", zmin=-1, zmax=1, color_continuous_scale="RdBu",
                       title="Spearman correlation"))
    st.subheader("Do UK and overseas order values differ?")
    uk = orders[orders.country == "United Kingdom"].value
    other = orders[orders.country != "United Kingdom"].value
    if len(uk) >= 20 and len(other) >= 20:
        u, p = stats.mannwhitneyu(uk, other)
        effect = 1 - 2 * u / (len(uk) * len(other))
        a, b, c = st.columns(3)
        a.metric("UK median", f"£{uk.median():,.0f}")
        b.metric("Overseas median", f"£{other.median():,.0f}")
        c.metric("p-value", "< 0.001" if p < 0.001 else f"{p:.3f}")
        verdict = "a statistically significant difference" if p < 0.05 else "no significant difference"
        st.info(f"Mann-Whitney U test (order values are skewed): {verdict} at the 5% level. "
                f"Rank-biserial effect size: {effect:+.2f} (positive means overseas orders tend to be larger). "
                "Repeat customers make orders not fully independent, so read the p-value with care.")
    else:
        st.info("The test needs at least 20 UK and 20 overseas orders. Widen the filters.")

with customers:
    known = df.dropna(subset=["CustomerID"])
    if known.CustomerID.nunique() < 10:
        st.info("Customer segments need at least 10 identified customers. Widen the filters.")
    else:
        end = known.Date.max() + pd.Timedelta(days=1)
        rfm = known.groupby("CustomerID").agg(last=("Date", "max"), Frequency=("InvoiceNo", "nunique"),
                                              Monetary=("Revenue", "sum"))
        rfm["Recency"] = (end - rfm["last"]).dt.days
        recent = rfm.Recency <= rfm.Recency.median()
        valuable = rfm.Monetary >= rfm.Monetary.median()
        rfm["Segment"] = "Low value, inactive"
        rfm.loc[recent & ~valuable, "Segment"] = "Low value, recent"
        rfm.loc[~recent & valuable, "Segment"] = "High value, at risk"
        rfm.loc[recent & valuable, "Segment"] = "High value, recent"
        seg = rfm.groupby("Segment").agg(Customers=("Monetary", "size"), Revenue=("Monetary", "sum")).reset_index()
        left, right = st.columns(2)
        with left:
            show(px.bar(seg, x="Segment", y="Customers", title="Customers per segment"))
        with right:
            show(px.pie(seg, names="Segment", values="Revenue", hole=0.55, title="Revenue share by segment"))
        share = rfm.Monetary.nlargest(max(1, len(rfm) // 5)).sum() / rfm.Monetary.sum()
        st.info(f"The top 20% of identified customers bring in {share:.0%} of identified-customer revenue.")
        best = rfm[["Recency", "Frequency", "Monetary", "Segment"]].sort_values("Monetary", ascending=False)
        st.download_button("Download customer segments", best.to_csv(), "segments.csv")
        st.dataframe(best.head(20), width="stretch")

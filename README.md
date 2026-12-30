# Online retail sales analysis

Streamlit dashboard answering: how are sales trending, what sells, do UK and overseas orders differ, and which customers matter most?

**Methods:** data cleaning, descriptive statistics, Spearman correlation, Mann-Whitney U test with effect size, RFM-based customer segmentation (median splits on recency and spend).

**Data:** UCI "Online Retail" (Daqing Chen, CC BY 4.0), historical, December 2010 to December 2011.

**Tools:** Python, pandas, SciPy, Plotly, Streamlit

## Run
    pip install -r requirements.txt
    streamlit run app.py

`python prepare_data.py` rebuilds `sales.csv.gz`.

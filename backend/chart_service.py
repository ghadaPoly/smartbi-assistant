import plotly.express as px
import pandas as pd


def auto_chart(df: pd.DataFrame):
    if df.empty or len(df.columns) < 2:
        return None
    numeric_cols = df.select_dtypes(include="number").columns.tolist()
    date_cols = [c for c in df.columns if "date" in c.lower()]

    if date_cols and numeric_cols:
        fig = px.line(df, x=date_cols[0], y=numeric_cols[0])
    elif numeric_cols:
        cat_cols = [c for c in df.columns if c not in numeric_cols]
        if not cat_cols:
            return None
        fig = px.bar(df, x=cat_cols[0], y=numeric_cols[0])
    else:
        return None
    return fig
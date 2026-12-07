import random

import pandas as pd
import streamlit as st

st.set_page_config(page_title="${{ values.name }}", layout="wide")
st.title("${{ values.name }}")
st.caption("Backstage streamlit-app sablonundan uretildi, Tekton ile build/deploy edildi (k3d).")

bolgeler = ["Marmara", "Ege", "Ic Anadolu", "Akdeniz"]
n = st.slider("Kayit sayisi", 10, 1000, 100)
seed = st.number_input("Seed", value=42)
random.seed(seed)
df = pd.DataFrame(
    {"bolge": [random.choice(bolgeler) for _ in range(n)],
     "tutar": [round(random.uniform(10, 500), 2) for _ in range(n)]}
)
ozet = df.groupby("bolge", as_index=False)["tutar"].sum().sort_values("tutar", ascending=False)

c1, c2 = st.columns(2)
c1.metric("Toplam satis", f"{df.tutar.sum():,.0f} TL")
c2.metric("Ortalama", f"{df.tutar.mean():,.2f} TL")
st.bar_chart(ozet, x="bolge", y="tutar")
st.dataframe(df, use_container_width=True)

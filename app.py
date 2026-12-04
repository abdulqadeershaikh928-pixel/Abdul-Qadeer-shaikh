import pandas as pd
import streamlit as st

# ====== SIRF YE EK LINE BADLEIN ======
# Google Sheet > File > Share > Publish to web > CSV link yahan paste karein
SHEET_CSV_URL = "https://docs.google.com/spreadsheets/d/e/2PACX-1vRcvwOMHCTiywOwvSsr6W-YHqN6HXRjp9IwJFPTF5-7ME71O8AHiWtQOCtH6Y1RBkb4jz1XO1ugeKhj/pub?output=csv"
# =====================================

st.set_page_config(page_title="WH Skill Matrix", layout="wide")
st.title("Warehouse Skill Matrix")

SKILLS = ["Class A", "Class B", "Class C", "Counting", "Handover/Return", "System Txn"]


@st.cache_data(ttl=300)  # har 5 minute baad sheet dobara parhta hai
def load():
    df = pd.read_csv(SHEET_CSV_URL)
    df.columns = [c.strip() for c in df.columns]
    df = df.dropna(subset=["Name"])
    df["DOJ"] = pd.to_datetime(df["Date of Joining"], format="%d-%b-%Y", errors="coerce")
    df["Days"] = (pd.Timestamp.today().normalize() - df["DOJ"]).dt.days
    return df


def level(d):
    if pd.isna(d):
        return "?"
    return "L0 New" if d <= 3 else "L1 Training" if d <= 10 else "L3 Skilled"


def home_class(team):
    t = str(team).upper()
    if t.startswith("A CLASS"):
        return "Class A"
    if "B CLASS" in t:
        return "Class B"
    if "C CLASS" in t:
        return "Class C"
    return None


try:
    df = load()
except Exception as e:
    st.error("Sheet nahi khuli. SHEET_CSV_URL check karein (Publish to web > CSV).")
    st.stop()

df["Level"] = df["Days"].apply(level)
df["Home Class"] = df["Team"].apply(home_class)

# Ratings sheet ke extra columns se aati hain (0-4). Na hon to team ki class se default.
for s in SKILLS:
    if s not in df.columns:
        df[s] = None
    default = df.apply(
        lambda r: 3 if (s == r["Home Class"] and r["Level"] == "L3 Skilled")
        else 2 if (s == r["Home Class"] and r["Level"] == "L1 Training")
        else 1 if s == r["Home Class"] else 0, axis=1)
    df[s] = pd.to_numeric(df[s], errors="coerce").fillna(default).astype(int)

# ---- KPIs ----
c = st.columns(4)
c[0].metric("Total workers", len(df))
c[1].metric("New (L0)", (df.Level == "L0 New").sum())
c[2].metric("Training (L1)", (df.Level == "L1 Training").sum())
c[3].metric("Skilled (L3)", (df.Level == "L3 Skilled").sum())

# ---- Class coverage ----
st.subheader("Class coverage (kam az kam 2 independent worker)")
cc = st.columns(3)
for i, s in enumerate(SKILLS[:3]):
    n = int((df[s] >= 3).sum())
    cc[i].metric(s, f"{n} independent", delta="OK" if n >= 2 else "Backup chahiye",
                 delta_color="normal" if n >= 2 else "inverse")

left, right = st.columns(2)
left.subheader("Team-wise workers")
left.bar_chart(df["Team"].value_counts())
right.subheader("Level-wise workers")
right.bar_chart(df["Level"].value_counts())

# ---- Matrix ----
st.subheader("Skill matrix")
f1, f2, f3 = st.columns(3)
q = f1.text_input("Search naam / code")
team = f2.selectbox("Team", ["Sab"] + sorted(df["Team"].dropna().unique()))
lv = f3.selectbox("Level", ["Sab"] + sorted(df["Level"].unique()))
v = df.copy()
if q:
    v = v[v["Name"].str.contains(q, case=False) | v.iloc[:, 1].astype(str).str.contains(q)]
if team != "Sab":
    v = v[v["Team"] == team]
if lv != "Sab":
    v = v[v["Level"] == lv]
cols = [v.columns[1], "Name", "Team", "Designation", "Days", "Level"] + SKILLS
st.dataframe(
    v[cols].style.background_gradient(subset=SKILLS, cmap="RdYlGn", vmin=0, vmax=4),
    use_container_width=True, hide_index=True)
st.caption("Ratings: 0 nahi aata, 1 observation, 2 supervision, 3 independent, 4 trainer. "
           "Ratings badalne ke liye Google Sheet mein columns ke naam wahi rakh kar number bharein.")

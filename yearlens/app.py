
import streamlit as st
import pandas as pd

st.set_page_config(
    page_title="YearLens - AI Year Review",
    page_icon="📅",
    layout="wide"
)

st.title("📅 YearLens")
st.subheader("Your year, understood.")

st.write(
    "Upload your journal notes or calendar records "
    "to discover patterns, turning points, and opportunities for growth."
)

st.divider()

st.header("📂 Upload your year data")

uploaded_file = st.file_uploader(
    "Upload a CSV file",
    type=["csv"]
)

journal_notes = st.text_area(
    "Or write/paste some journal notes",
    placeholder="Example: March was busy because I had two project deadlines..."
)

if uploaded_file is not None:
    try:
        df = pd.read_csv(uploaded_file)

        st.success("CSV uploaded successfully!")

        st.subheader("Preview of your data")
        st.dataframe(df.head(10), use_container_width=True)

        st.write(f"Number of rows: {len(df)}")
        st.write(f"Number of columns: {len(df.columns)}")

    except Exception as e:
        st.error(f"Could not read the CSV file: {e}")

if journal_notes.strip():
    st.subheader("Your journal notes")
    st.write(journal_notes)

st.divider()

st.info(
    "Next, we will connect the GenAI engine to analyze your data "
    "and generate evidence-backed yearly insights."
)

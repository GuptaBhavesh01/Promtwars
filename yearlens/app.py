import os
from pathlib import Path

import pandas as pd
import streamlit as st

from data_loader import load_csv_bytes, load_journal_text
from reflection_engine import generate_reflection


st.set_page_config(
    page_title="Your Year — AI Reflection",
    page_icon="📘",
    layout="wide",
)

st.title("📘 Your Year")
st.subheader("AI Reflection Engine")
st.write(
    "Discover recurring themes, workload patterns, positive periods, "
    "and potential turning points grounded in your records."
)

if "year_records" not in st.session_state:
    st.session_state.year_records = []
if "year_report" not in st.session_state:
    st.session_state.year_report = None
if "year_errors" not in st.session_state:
    st.session_state.year_errors = []


def add_records(records):
    existing = {
        (r["source_name"], r["text"], r["date"])
        for r in st.session_state.year_records
    }
    for record in records:
        key = (
            record["source_name"],
            record["text"],
            record["date"],
        )
        if key not in existing:
            st.session_state.year_records.append(record)
            existing.add(key)


with st.sidebar:
    st.header("1. Upload your year")

    uploads = st.file_uploader(
        "Upload CSV files",
        type=["csv"],
        accept_multiple_files=True,
        help="Supported text columns: text, note, content, description.",
    )

    journal_text = st.text_area(
        "Or paste journal notes",
        placeholder="One journal entry per line...",
        height=140,
    )

    if st.button("Add uploaded records", use_container_width=True):
        added = 0
        try:
            for uploaded in uploads or []:
                records = load_csv_bytes(
                    uploaded.getvalue(), uploaded.name
                )
                add_records(records)
                added += len(records)

            if journal_text.strip():
                records = load_journal_text(
                    journal_text, "pasted_journal"
                )
                add_records(records)
                added += len(records)

            st.success(f"Processed {added} records.")
        except ValueError as exc:
            st.error(str(exc))

    if st.button("Load prepared demo", use_container_width=True):
        path = Path(__file__).parent / "data" / "sample_year.csv"
        records = load_csv_bytes(path.read_bytes(), "sample_year.csv")
        add_records(records)
        st.session_state.year_report = None
        st.success("Demo data loaded.")

    st.divider()
    st.header("2. Privacy")

    st.caption(
        "Records marked private are excluded from AI analysis. "
        "Unmarked records may be sent to the configured OpenAI API "
        "when you request a reflection."
    )

    st.header("3. Analysis settings")
    model = st.text_input(
        "OpenAI model",
        value=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
    )

    st.caption(
        "Use only data you are authorized to process. Review your "
        "organization's privacy and retention requirements before "
        "using real records."
    )


records = st.session_state.year_records
visible_records = [r for r in records if not r.get("private", False)]
private_count = len(records) - len(visible_records)

col1, col2, col3 = st.columns(3)
col1.metric("Total records", len(records))
col2.metric("Eligible for AI", len(visible_records))
col3.metric("Private / excluded", private_count)

with st.expander("Review uploaded records"):
    if records:
        display = pd.DataFrame(records)
        st.dataframe(
            display.drop(columns=["text"], errors="ignore"),
            use_container_width=True,
        )
        for record in records:
            with st.expander(
                f"{record['date'] or 'Undated'} · "
                f"{record['source_type']} · {record['id']}"
            ):
                st.write(record["text"])
                st.caption(
                    "Private — excluded from analysis"
                    if record.get("private", False)
                    else "Eligible for analysis"
                )
    else:
        st.info("Upload data or load the prepared demo.")

st.divider()
st.header("AI reflection")

if st.button(
    "Analyze my year",
    type="primary",
    disabled=not visible_records,
):
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        try:
            api_key = st.secrets.get("OPENAI_API_KEY", "")
        except Exception:
            api_key = ""

    if not api_key:
        st.error(
            "OpenAI API key not found. Configure OPENAI_API_KEY "
            "in your environment or Streamlit secrets."
        )
    else:
        with st.spinner("Analyzing records and validating evidence..."):
            try:
                report = generate_reflection(
                    visible_records,
                    api_key=api_key,
                    model=model.strip(),
                )
                st.session_state.year_report = report
                st.success("Reflection generated.")
            except Exception as exc:
                st.session_state.year_report = None

                st.error(
                    f"Analysis failed: {type(exc).__name__}"
                )

                # Show API error details, but never show the API key.
                error_code = getattr(exc, "code", None)
                status_code = getattr(exc, "status_code", None)

                if error_code:
                    st.write(f"Error code: {error_code}")

                if status_code:
                    st.write(f"HTTP status: {status_code}")

                # OpenAI API exceptions usually provide a safe message.
                message = getattr(exc, "message", None)
                if message:
                    st.code(str(message)[:1500])
                else:
                    st.write(
                        "Check your terminal for the full traceback."
                    )


report = st.session_state.year_report

if report is not None:
    st.subheader("Your year at a glance")
    st.write(report.overview)

    sections = [
        ("Recurring themes", report.themes),
        ("Important events", report.important_events),
        ("Workload changes", report.workload_patterns),
        ("Positive periods", report.positive_periods),
        ("Potential turning points", report.potential_turning_points),
        ("Blind spots", report.blind_spots),
    ]

    records_by_id = {r["id"]: r for r in visible_records}

    for section_title, insights in sections:
        st.subheader(section_title)

        if not insights:
            st.info("No sufficiently supported findings in this category.")
            continue

        for insight in insights:
            with st.container(border=True):
                st.markdown(f"**{insight.title}**")
                st.write(insight.explanation)
                st.caption(
                    f"Confidence: {insight.confidence.capitalize()}"
                )
                st.markdown("**Why the AI thinks this**")
                for evidence_id in insight.evidence_ids:
                    record = records_by_id[evidence_id]
                    date = record["date"] or "Date unknown"
                    st.markdown(
                        f"- `{evidence_id}` · {date} · "
                        f"{record['source_type']}"
                    )
                    st.write(record["text"])

                st.markdown("**Uncertainty**")
                st.write(insight.uncertainty)

                feedback_key = f"feedback_{insight.title}"
                feedback = st.radio(
                    "Does this insight feel accurate?",
                    ["Not reviewed", "Accurate", "Partly accurate",
                     "Not accurate", "Needs more evidence"],
                    key=feedback_key,
                    horizontal=True,
                )
                if feedback != "Not reviewed":
                    st.caption(
                        "Feedback is held in this session only. "
                        "Persistent feedback storage is not yet configured."
                    )

    st.subheader("Limitations")
    if report.limitations:
        for limitation in report.limitations:
            st.write(f"- {limitation}")
    else:
        st.write("No additional limitations were returned.")

    st.download_button(
        "Export reflection as JSON",
        data=report.model_dump_json(indent=2),
        file_name="year_reflection.json",
        mime="application/json",
    )

st.divider()
if st.button("Clear session data"):
    for key in ("year_records", "year_report", "year_errors"):
        st.session_state.pop(key, None)
    st.rerun()
import pandas as pd
from io import BytesIO, StringIO
from uuid import uuid4


MAX_FILE_BYTES = 5 * 1024 * 1024
MAX_RECORDS = 500
MAX_TEXT_CHARS = 4000


def parse_private(value):
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {
        "true", "1", "yes", "private"
    }


def normalize_dataframe(df, source_name="upload"):
    if len(df) > MAX_RECORDS:
        raise ValueError(f"{source_name}: maximum {MAX_RECORDS} rows allowed.")

    # Accept common column names from different upload formats.
    columns = {str(c).strip().lower(): c for c in df.columns}
    text_col = next(
        (columns[c] for c in ("text", "note", "content", "description")
         if c in columns),
        None,
    )
    date_col = next(
        (columns[c] for c in ("date", "timestamp", "created_at")
         if c in columns),
        None,
    )
    type_col = columns.get("source_type")
    private_col = columns.get("private")

    if text_col is None:
        raise ValueError(
            f"{source_name}: add a text, note, content, or description column."
        )

    records = []
    for _, row in df.iterrows():
        text = str(row[text_col]).strip()
        if not text or text.lower() in {"nan", "none"}:
            continue
        if len(text) > MAX_TEXT_CHARS:
            raise ValueError(
                f"{source_name}: a record exceeds {MAX_TEXT_CHARS} characters."
            )

        raw_date = row[date_col] if date_col else None
        parsed_date = pd.to_datetime(raw_date, errors="coerce")
        date = (
            parsed_date.date().isoformat()
            if pd.notna(parsed_date)
            else None
        )

        source_type = (
            str(row[type_col]).strip()
            if type_col and pd.notna(row[type_col])
            else "upload"
        )
        private = (
            parse_private(row[private_col])
            if private_col and pd.notna(row[private_col])
            else False
        )

        records.append({
            "id": f"rec_{uuid4().hex[:12]}",
            "date": date,
            "source_type": source_type,
            "text": text,
            "private": private,
            "source_name": source_name,
        })

    return records


def load_csv_bytes(file_bytes, source_name="upload.csv"):
    if len(file_bytes) > MAX_FILE_BYTES:
        raise ValueError("CSV file must be 5 MB or smaller.")

    try:
        df = pd.read_csv(BytesIO(file_bytes))
    except Exception as exc:
        raise ValueError(f"Could not read {source_name} as CSV.") from exc

    return normalize_dataframe(df, source_name)


def load_journal_text(text, source_name="journal notes"):
    if len(text.encode("utf-8")) > MAX_FILE_BYTES:
        raise ValueError("Journal notes must be 5 MB or smaller.")

    # Each non-empty line becomes a separate record.
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    df = pd.DataFrame({"text": lines})
    return normalize_dataframe(df, source_name) 
"""
Text cleaning utilities for Student Feedback Analyzer (Module 2).

- Normalizes text (lowercase, strip punctuation/symbols/emoji)
- Removes stopwords (NLTK if available; fallback list otherwise; optional extra_stopwords.txt)
- Drops rows that have no meaningful feedback after cleaning
"""

import os
import re
import unicodedata
import pandas as pd

# ------------------------------------------------------------------
# Stopwords loading
# ------------------------------------------------------------------
try:
    import nltk
    from nltk.corpus import stopwords

    # Ensure the corpus is present; download quietly if missing (dev-friendly)
    try:
        _ = stopwords.words("english")
    except LookupError:
        nltk.download("stopwords", quiet=True)

    STOPWORDS = set(w.lower() for w in stopwords.words("english"))
except Exception:
    # Lightweight fallback list (Lambda-safe if NLTK data omitted)
    STOPWORDS = {
        "a","an","the","and","or","is","are","was","were","to","of","in","on","for","with",
        "it","this","that","at","as","be","by","from","but","if","so","not","my","our",
        "your","their","me","we","you"
    }


def load_extra_stopwords(path: str = "extra_stopwords.txt") -> set:
    """
    Load additional stopwords (one word per line) from project file.
    Lines starting with # are ignored.
    """
    if not os.path.exists(path):
        return set()
    extra = set()
    with open(path, encoding="utf-8") as f:
        for line in f:
            w = line.strip().lower()
            if w and not w.startswith("#"):
                extra.add(w)
    return extra


# Merge any extra project stopwords
STOPWORDS |= load_extra_stopwords()

# Tokens that mean "no content" after cleaning
NO_CONTENT_TOKENS = {"", "na", "n/a", "nan", "none", "null"}

# Regex to strip punctuation / symbols / emoji-ish chars (keep word chars + whitespace)
_non_alnum = re.compile(r"[^\w\s]+", flags=re.UNICODE)


def clean_text(text) -> str:
    """
    Clean a single feedback text string.
    Returns cleaned text (may be empty string if nothing useful remains).
    """
    # Handle NaN / None safely
    if text is None or (isinstance(text, float) and pd.isna(text)):
        return ""

    # Force to string and strip outer whitespace
    text = str(text).strip()

    # Normalize unicode (reduces some mojibake like ÃŸ etc.)
    text = unicodedata.normalize("NFKD", text)

    # Remove punctuation / symbols / emoji
    text = _non_alnum.sub(" ", text)

    # Lowercase
    text = text.lower()

    # Remove stopwords
    tokens = [t for t in text.split() if t not in STOPWORDS]

    return " ".join(tokens)


def clean_feedback_csv(
    input_path: str,
    output_path: str,
    drop_empty: bool = True,
    min_len: int = 1,
) -> str:
    """
    Clean a CSV with a 'feedback_text' column.
    Writes cleaned CSV to output_path.
    Returns output_path.

    Parameters
    ----------
    drop_empty : bool
        If True, drop rows where cleaned feedback_text is empty or a known null token.
    min_len : int
        Minimum character length (after cleaning) required to keep a row.
    """
    df = pd.read_csv(input_path)

    if "feedback_text" not in df.columns:
        raise ValueError("feedback_text column not found in CSV")

    # Apply cleaning
    df["feedback_text"] = df["feedback_text"].apply(clean_text)

    if drop_empty:
        # Build mask of rows to drop
        stripped = df["feedback_text"].str.strip()
        mask_null_token = stripped.isin(NO_CONTENT_TOKENS)
        mask_short = stripped.str.len() < min_len
        mask_drop = mask_null_token | mask_short

        before = len(df)
        df = df[~mask_drop].copy()
        removed = before - len(df)
        if removed:
            print(f"Dropped {removed} empty/invalid feedback row(s).")

    df.to_csv(output_path, index=False, encoding="utf-8")
    return output_path


# Quick CLI test usage
if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Clean a feedback CSV.")
    parser.add_argument("input", help="Path to input CSV.")
    parser.add_argument("output", help="Path to write cleaned CSV.")
    parser.add_argument("--keep-empty", action="store_true", help="Do NOT drop empty feedback rows.")
    args = parser.parse_args()

    clean_feedback_csv(
        args.input,
        args.output,
        drop_empty=not args.keep_empty,
    )
    print(f"Cleaned CSV written to {args.output}")

import pandas as pd
import spacy
from textblob import TextBlob

nlp = spacy.load("en_core_web_sm")

def analyze_sentiment(text):
    blob = TextBlob(text)
    polarity = blob.sentiment.polarity
    if polarity > 0.1:
        return "Positive", polarity
    elif polarity < -0.1:
        return "Negative", polarity
    return "Neutral", polarity

def extract_keywords(text):
    doc = nlp(str(text))
    keywords = {ent.text for ent in doc.ents}
    if not keywords:
        keywords = {
            token.lemma_
            for token in doc
            if token.pos_ in {"NOUN", "PROPN", "ADJ"} and not token.is_stop
        }
    return ", ".join(keywords)

def annotate_feedback(df):
    results = []
    for _, row in df.iterrows():
        feedback = str(row.get("feedback_text", "")).strip()
        if not feedback:
            continue
        sentiment, score = analyze_sentiment(feedback)
        keywords = extract_keywords(feedback)
        results.append({
            "feedback_id": row.get("feedback_id", ""),
            "student_id": row.get("student_id", ""),
            "course": row.get("course", ""),
            "department": row.get("department", ""),
            "feedback_text": feedback,
            "sentiment": sentiment,
            "score": score,
            "keywords": keywords,
            "timestamp": row.get("timestamp", ""),
        })
    return pd.DataFrame(results)

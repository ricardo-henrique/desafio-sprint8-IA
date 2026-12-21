import re
from dataclasses import dataclass


@dataclass(frozen=True)
class RetrievedChunk:
    chunk_id: str
    document_id: str
    norm_identifier: str
    title: str
    canonical_url: str
    text: str
    article_label: str | None
    score: float


def normalize_lexical(text: str) -> str:
    text = text.lower()
    text = re.sub(r"[^\w\sà-ÿ]+", " ", text, flags=re.UNICODE)
    return " ".join(text.split())


def split_knowledge_text(text: str) -> list[str]:
    normalized = text.strip()
    if not normalized:
        return []

    paragraphs = re.split(r"\n\s*\n", normalized)
    chunks: list[str] = []
    for paragraph in paragraphs:
        paragraph = " ".join(paragraph.split())
        if len(paragraph) <= 1400:
            if paragraph:
                chunks.append(paragraph)
            continue

        for offset in range(0, len(paragraph), 1400):
            chunk = paragraph[offset : offset + 1400]
            if chunk:
                chunks.append(chunk)

    return chunks


def lexical_score(query: str, candidate: str) -> float:
    query_tokens = set(normalize_lexical(query).split())
    candidate_tokens = set(normalize_lexical(candidate).split())
    if not query_tokens:
        return 0.0

    stop_words = {
        "a",
        "o",
        "as",
        "os",
        "e",
        "de",
        "da",
        "do",
        "das",
        "dos",
        "em",
        "para",
        "por",
        "que",
        "se",
        "com",
        "na",
        "no",
    }
    query_tokens -= stop_words
    if not query_tokens:
        return 0.0
    return len(query_tokens & candidate_tokens) / len(query_tokens)

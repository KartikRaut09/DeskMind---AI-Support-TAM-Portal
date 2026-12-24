import re

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.data import load_knowledge_base

HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$")


def _section_title(headings):
    return " > ".join(title for _, title in headings)


def _chunk_document(document):
    chunks = []
    headings = []
    body_lines = []

    def flush():
        content = "\n".join(body_lines).strip()
        section = _section_title(headings) or document["filename"]
        if content:
            heading_text = "\n".join(f"{'#' * level} {title}" for level, title in headings)
            chunk_content = f"{heading_text}\n\n{content}".strip() if heading_text else content
            chunks.append(
                {
                    "path": document["path"],
                    "section": section,
                    "content": chunk_content,
                }
            )
        body_lines.clear()

    for line in document["content"].splitlines():
        heading = HEADING_RE.match(line)
        if heading:
            flush()
            level = len(heading.group(1))
            title = heading.group(2).strip()
            headings[:] = [(lvl, title_text) for lvl, title_text in headings if lvl < level]
            headings.append((level, title))
            continue

        if line.strip() == "---":
            flush()
            continue

        body_lines.append(line)

    flush()
    return chunks


def chunk_knowledge_base(documents=None):
    kb_documents = documents if documents is not None else load_knowledge_base()
    chunks = []

    for document in kb_documents:
        chunks.extend(_chunk_document(document))

    return chunks


def build_kb_index(documents=None):
    chunks = chunk_knowledge_base(documents)
    texts = [chunk["content"] for chunk in chunks]
    vectorizer = TfidfVectorizer(lowercase=True)
    matrix = vectorizer.fit_transform(texts) if texts else None
    return chunks, vectorizer, matrix


def retrieve_kb(query, top_k=3, cache_client=None):
    if not query or not query.strip() or top_k <= 0:
        return []

    from app.cache import cache as default_cache

    active_cache = cache_client if cache_client is not None else default_cache
    cache_key_payload = f"{top_k}:{query}"
    cached = active_cache.get_json("kb", cache_key_payload)
    if cached is not None:
        return cached

    chunks, vectorizer, matrix = build_kb_index()
    if not chunks:
        return []

    query_vector = vectorizer.transform([query])
    scores = cosine_similarity(query_vector, matrix).ravel()

    results = []
    for chunk, score in zip(chunks, scores):
        if score <= 0:
            continue
        results.append({**chunk, "score": float(score)})

    results.sort(key=lambda result: (-result["score"], result["path"], result["section"]))
    top_results = results[:top_k]
    active_cache.set_json("kb", cache_key_payload, top_results)
    return top_results

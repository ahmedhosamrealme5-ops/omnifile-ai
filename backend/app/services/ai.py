"""AI document assistant.

Design: a provider abstraction. If OMNIFILE_AI_API_KEY (+ optional base URL/model)
is set, requests go to an OpenAI-compatible chat endpoint. Without a key, a local
extractive engine handles summarization and question answering honestly (no LLM),
and translation reports itself unavailable instead of pretending.
"""
import os
import re
from collections import Counter

STOP = set("""the a an and or but of to in on for with is are was were be been it its this that these those
as at by from not no you your we our they their he she his her i me my him them us do does did have has had
will would can could should may might than then so such if when while where which who whom what how all any
each more most other some only own same very just over under again further once here there about into
في من على إلى عن أن إن كان كانت التي الذي هذا هذه ذلك تلك مع هو هي ما لا لم لن قد أو و ثم كل بعد قبل عند
""".split())

WORD_RE = re.compile(r"[\w\u0600-\u06FF]+", re.UNICODE)


def _sentences(text: str):
    parts = re.split(r"(?<=[.!؟?。\n])\s+", text)
    return [s.strip() for s in parts if len(s.strip()) > 20]


def _score(sentences):
    freq = Counter()
    for s in sentences:
        for w in WORD_RE.findall(s.lower()):
            if w not in STOP and len(w) > 2:
                freq[w] += 1
    if not freq:
        return [0.0] * len(sentences)
    mx = max(freq.values())
    scores = []
    for s in sentences:
        words = [w for w in WORD_RE.findall(s.lower()) if w in freq]
        scores.append(sum(freq[w] for w in words) / (mx * (len(words) or 1)))
    return scores


def summarize(text: str, length: str = "medium") -> dict:
    sentences = _sentences(text)
    if not sentences:
        return {"summary": "", "engine": "local-extractive",
                "note": "No usable text found in the document."}
    n = {"short": max(1, len(sentences) // 10),
         "medium": max(2, len(sentences) // 5),
         "detailed": max(4, len(sentences) // 2)}.get(length, 3)
    n = min(n, len(sentences))
    scores = _score(sentences)
    top = sorted(sorted(range(len(sentences)), key=lambda i: -scores[i])[:n])
    return {"summary": "\n".join(sentences[i] for i in top),
            "engine": "local-extractive",
            "note": "Extractive summary (key sentences). Runs fully offline; no data leaves the server."}


def answer(text: str, pages: list, question: str) -> dict:
    qwords = {w.lower() for w in WORD_RE.findall(question) if w.lower() not in STOP and len(w) > 2}
    if not qwords:
        return {"answer": "", "sources": [], "engine": "local-search",
                "note": "Could not extract keywords from the question."}
    hits = []
    for p in pages:
        for s in _sentences(p["text"]):
            sw = {w.lower() for w in WORD_RE.findall(s)}
            overlap = len(qwords & sw)
            if overlap:
                hits.append((overlap, p["page"], s))
    hits.sort(key=lambda h: -h[0])
    if not hits:
        return {"answer": "", "sources": [], "engine": "local-search",
                "note": "No passage in the document matched the question. I never invent content."}
    return {
        "answer": hits[0][2],
        "sources": [{"page": h[1], "excerpt": h[2]} for h in hits[:3]],
        "engine": "local-search",
        "note": "Best-matching passages from the document (offline search, not a language model).",
    }


def ai_configured() -> bool:
    return bool(os.environ.get("OMNIFILE_AI_API_KEY"))


def translate(text: str, source: str, target: str) -> dict:
    """Only runs when an API key is configured; otherwise reports honestly."""
    if not ai_configured():
        return {"ok": False,
                "error": "Translation needs an AI provider API key (set OMNIFILE_AI_API_KEY on the server). "
                         "No key is configured, so nothing was sent anywhere."}
    import json
    import urllib.request
    base = os.environ.get("OMNIFILE_AI_BASE_URL", "https://api.openai.com/v1")
    model = os.environ.get("OMNIFILE_AI_MODEL", "gpt-4o-mini")
    req = urllib.request.Request(
        base.rstrip("/") + "/chat/completions",
        data=json.dumps({"model": model, "messages": [
            {"role": "system", "content": f"Translate from {source} to {target}. Output only the translation."},
            {"role": "user", "content": text[:8000]}]}).encode(),
        headers={"Authorization": "Bearer " + os.environ["OMNIFILE_AI_API_KEY"],
                 "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = json.loads(r.read())
    return {"ok": True, "translation": data["choices"][0]["message"]["content"],
            "engine": model, "note": "Text was sent to the configured external AI provider."}

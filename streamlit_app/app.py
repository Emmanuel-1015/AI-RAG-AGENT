"""Research Desk, a local workspace for reading and questioning papers."""

import html
import time

import markdown
import streamlit as st

from api import APIError, chat, delete_document, documents, health, study, upload
from theme import CSS

st.set_page_config(page_title="Research Desk", layout="wide", initial_sidebar_state="expanded")
st.markdown(CSS, unsafe_allow_html=True)


def _init() -> None:
    defaults = {
        "messages": [],
        "seen_docs": [],
        "scope_ids": [],
        "summary": None,
        "flashcards": None,
        "flash_nonce": 0,
        "quiz": None,
        "quiz_nonce": 0,
        "quiz_checked": False,
        "quiz_picks": {},
        "conflicts": None,
        "notice": None,
    }
    for key, value in defaults.items():
        st.session_state.setdefault(key, value)


def _status(force: bool = False):
    now = time.time()
    cached = st.session_state.get("status_cache")
    if cached and not force and now - cached["at"] < 8:
        return cached["health"], cached["docs"], cached["error"]
    info, docs, error = None, [], None
    try:
        info = health()
        docs = documents()
    except APIError as exc:
        error = str(exc)
    st.session_state["status_cache"] = {"at": now, "health": info, "docs": docs, "error": error}
    return info, docs, error


def _with_visible_citations(text: str, citations: list[dict] | None) -> tuple[str, list[tuple[str, str]], list[dict]]:
    """Replace internal ids in the answer, and keep every passage for the cards below it."""
    original = text or ""
    updated = original
    pills: list[tuple[str, str]] = []
    ranked = sorted(
        [item for item in (citations or []) if item.get("chunk_id")],
        key=lambda item: len(item["chunk_id"]),
        reverse=True,
    )
    for index, item in enumerate(ranked):
        chunk_id = item["chunk_id"]
        if chunk_id not in updated:
            continue
        token = f"CITEHOLDER{index}END"
        label = f"{item.get('filename') or 'Document'}, page {int(item.get('page') or 0)}"
        updated = updated.replace(f"[{chunk_id}]", token)
        updated = updated.replace(f"({chunk_id})", token)
        updated = updated.replace(f"`{chunk_id}`", token)
        updated = updated.replace(chunk_id, token)
        pills.append((token, label))
    shown: list[dict] = []
    for item in citations or []:
        copy = dict(item)
        chunk_id = copy.get("chunk_id") or ""
        if copy.get("cited") or (chunk_id and chunk_id in original):
            copy["cited"] = True
        shown.append(copy)
    shown.sort(key=lambda item: not item.get("cited"))
    return updated, pills, shown


def _render_md(text: str, citations: list[dict] | None = None, heading: str | None = None) -> str:
    visible, pills, shown = _with_visible_citations(text, citations)
    rendered = markdown.markdown(html.escape(visible), extensions=["extra", "nl2br"])
    for token, label in pills:
        rendered = rendered.replace(
            token,
            f'<span class="inline-cite">{html.escape(label)}</span>',
        )
    cards = ""
    if heading and shown:
        cards = (
            f'<p class="passages-title">{html.escape(heading)}</p>'
            + "".join(_citation_html(item) for item in shown)
        )
    return f'<div class="answer-card prose">{rendered}</div>{cards}'


def _user_html(text: str) -> str:
    body = "<br>".join(html.escape(line) for line in text.splitlines())
    return f'<div class="user-card">{body}</div>'


def _citation_html(citation: dict) -> str:
    cited = bool(citation.get("cited"))
    tag = "Cited" if cited else "Retrieved"
    tag_class = "tag cited" if cited else "tag"
    card_class = "cite used" if cited else "cite"
    text = html.escape(citation.get("text") or "")
    return (
        f'<article class="{card_class}">'
        "<header>"
        f'<span class="page">Page {int(citation.get("page") or 0)}</span>'
        f'<span class="file">{html.escape(citation.get("filename") or "")}</span>'
        f'<span class="{tag_class}">{tag}</span>'
        "</header>"
        f"<p>{text}</p>"
        "</article>"
    )


def _citations(items: list[dict], heading: str) -> None:
    if not items:
        return
    ordered = sorted(items, key=lambda item: not item.get("cited"))
    st.markdown(f"**{heading}**")
    st.markdown("".join(_citation_html(item) for item in ordered), unsafe_allow_html=True)


def _sync_scope(docs: list[dict]) -> list[str]:
    ids = [item["id"] for item in docs]
    seen = list(st.session_state["seen_docs"])
    added = [doc_id for doc_id in ids if doc_id not in seen]
    removed = [doc_id for doc_id in seen if doc_id not in ids]
    if added or removed or "scope_ids" not in st.session_state:
        current = [doc_id for doc_id in st.session_state["scope_ids"] if doc_id in ids]
        for doc_id in added:
            if doc_id not in current:
                current.append(doc_id)
        st.session_state["scope_ids"] = current
    st.session_state["seen_docs"] = ids
    return ids


def _selected(docs: list[dict]) -> list[str]:
    labels = {item["id"]: item for item in docs}
    ids = _sync_scope(docs)
    if not ids:
        st.caption("Upload a PDF in the Library tab to choose a scope.")
        return []
    return st.multiselect(
        "Documents in scope",
        options=ids,
        format_func=lambda doc_id: (
            f"{labels[doc_id]['filename']}  ·  {labels[doc_id]['page_count']} pages"
        ),
        key="scope_ids",
    )


def _guard_scope(selected: list[str]) -> bool:
    if selected:
        return True
    st.warning("Choose at least one document in the scope panel.")
    return False


def _run_study(path: str, selected: list[str], focus: str):
    try:
        with st.spinner("Reading the selected papers. A local 7B model can take a minute or two."):
            return study(path, selected, focus)
    except APIError as exc:
        st.error(str(exc))
        return None


def _hero(docs: list[dict]) -> None:
    pages = sum(int(item["page_count"]) for item in docs)
    chunks = sum(int(item["chunk_count"]) for item in docs)
    st.markdown(
        f"""
        <section class="rd-hero">
          <p class="rd-kicker">Local research assistant</p>
          <h1>Research Desk</h1>
          <p class="rd-lede">Upload papers, ask questions across them, and read the exact passage behind every answer.</p>
          <div class="rd-stats">
            <div><strong>{len(docs)}</strong><span>Documents</span></div>
            <div><strong>{pages}</strong><span>Pages</span></div>
            <div><strong>{chunks}</strong><span>Passages</span></div>
          </div>
        </section>
        """,
        unsafe_allow_html=True,
    )


def _pills(info: dict | None, error: str | None) -> None:
    if error:
        st.markdown(f'<span class="pill wait">API unavailable</span>', unsafe_allow_html=True)
        return
    if not info:
        return
    if not info["ollama"]:
        st.markdown('<span class="pill wait">Ollama is offline</span>', unsafe_allow_html=True)
    elif not info["chat_model_ready"] or not info["embed_model_ready"]:
        missing = []
        if not info["embed_model_ready"]:
            missing.append(info["embed_model"])
        if not info["chat_model_ready"]:
            missing.append(info["chat_model"])
        st.markdown(
            f'<span class="pill wait">Pull {html.escape(", ".join(missing))}</span>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            f'<span class="pill ready">{html.escape(info["chat_model"])} ready</span>',
            unsafe_allow_html=True,
        )


def _sidebar(docs: list[dict], info, error) -> list[str]:
    with st.sidebar:
        st.markdown('<p class="side-title">Scope</p>', unsafe_allow_html=True)
        st.caption("Questions and study tools read only the documents checked here.")
        selected = _selected(docs)
        st.markdown('<p class="side-title">Model</p>', unsafe_allow_html=True)
        _pills(info, error)
        if st.button("Check again", type="secondary"):
            _status(force=True)
            st.rerun()
        return selected


def _library(docs: list[dict]) -> None:
    notice = st.session_state.pop("notice", None)
    if notice:
        level, text = notice
        getattr(st, level)(text)
    st.markdown("### Library")
    st.caption("Text-based PDFs only. A scanned page has no text layer, so it cannot be indexed.")
    uploads = st.file_uploader(
        "Upload PDFs",
        type=["pdf"],
        accept_multiple_files=True,
        label_visibility="collapsed",
    )
    if st.button("Add to library", type="primary", disabled=not uploads):
        payload = [(item.name, item.getvalue()) for item in uploads]
        try:
            with st.spinner("Extracting text and building the search index."):
                upload(payload)
        except APIError as exc:
            st.session_state["notice"] = ("error", str(exc))
        else:
            count = len(payload)
            noun = "document" if count == 1 else "documents"
            st.session_state["notice"] = ("success", f"Added {count} {noun}.")
        _status(force=True)
        st.rerun()
    if not docs:
        st.markdown(
            """
            <div class="empty">
              <h3>The library is empty</h3>
              <p>Add one or more research PDFs. Each page is split into passages that the chat can cite.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return
    for item in docs:
        left, right = st.columns([8, 1.3])
        with left:
            st.markdown(
                f"""
                <article class="doc-card">
                  <h3>{html.escape(item["filename"])}</h3>
                  <p class="meta">{item["page_count"]} pages · {item["chunk_count"]} passages</p>
                </article>
                """,
                unsafe_allow_html=True,
            )
        with right:
            if st.button("Remove", key=f"del-{item['id']}", type="secondary"):
                try:
                    delete_document(item["id"])
                except APIError as exc:
                    st.session_state["notice"] = ("error", str(exc))
                else:
                    st.session_state["notice"] = ("success", f"Removed {item['filename']}.")
                _status(force=True)
                st.rerun()


def _chat(selected: list[str]) -> None:
    st.markdown("### Chat")
    if not st.session_state["messages"]:
        st.markdown(
            """
            <div class="empty">
              <h3>Ask across the papers in scope</h3>
              <p>The reply stays tied to the retrieved passages, with the file name and page beside each one.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    for message in st.session_state["messages"]:
        if message["role"] == "user":
            st.markdown(_user_html(message["content"]), unsafe_allow_html=True)
        else:
            content = message.get("content") or ""
            citations = message.get("citations") or []
            if content.strip() == "Topic not stated in the uploaded documents":
                citations = []
            st.markdown(
                _render_md(content, citations, "Passages used" if citations else None),
                unsafe_allow_html=True,
            )
    with st.form("ask", clear_on_submit=True):
        question = st.text_area(
            "Question",
            placeholder="What do these papers conclude, and where do they disagree?",
            height=90,
            label_visibility="collapsed",
        )
        submitted = st.form_submit_button("Ask", type="primary")
    if not submitted:
        return
    if not question.strip():
        st.warning("Enter a question.")
        return
    if not _guard_scope(selected):
        return
    try:
        with st.spinner("Searching the papers and drafting a cited answer."):
            result = chat(question.strip(), selected)
    except APIError as exc:
        st.error(str(exc))
        return
    st.session_state["messages"].append({"role": "user", "content": question.strip()})
    st.session_state["messages"].append(
        {"role": "assistant", "content": result["answer"], "citations": result["citations"]}
    )
    st.rerun()


def _summary(selected: list[str]) -> None:
    st.markdown("### Summary")
    st.caption("A spread of passages is sent to the model, unless you name a topic.")
    focus = st.text_input("Optional focus", placeholder="Leave blank to cover the papers, or name a topic.")
    if st.button("Write summary", type="primary") and _guard_scope(selected):
        st.session_state["summary"] = _run_study("/summary", selected, focus)
    result = st.session_state["summary"]
    if not result:
        return
    st.markdown(
        _render_md(result["summary"], result["citations"], "Passages used"),
        unsafe_allow_html=True,
    )


def _flashcards(selected: list[str]) -> None:
    st.markdown("### Flashcards")
    focus = st.text_input(
        "Optional focus",
        placeholder="Leave blank to cover the papers, or name a topic.",
        key="card-focus",
    )
    if st.button("Make flashcards", type="primary") and _guard_scope(selected):
        result = _run_study("/flashcards", selected, focus)
        if result is not None:
            st.session_state["flashcards"] = result
            st.session_state["flash_nonce"] += 1
    result = st.session_state["flashcards"]
    if not result:
        return
    cards = result["cards"]
    if not cards:
        st.warning("The model did not return flashcards. Try again, or narrow the focus.")
        if result.get("raw"):
            st.markdown(_render_md(result["raw"]), unsafe_allow_html=True)
        return
    nonce = st.session_state["flash_nonce"]
    for index, card in enumerate(cards, start=1):
        st.markdown(f"**Card {index}**")
        source = [card["citation"]] if card.get("citation") else []
        st.markdown(_render_md(card["question"], source), unsafe_allow_html=True)
        if st.toggle("Show answer", key=f"card-{nonce}-{index}"):
            st.markdown(_render_md(card["answer"], source, "Source"), unsafe_allow_html=True)


def _quiz(selected: list[str]) -> None:
    st.markdown("### Quiz")
    focus = st.text_input(
        "Optional focus",
        placeholder="Leave blank to cover the papers, or name a topic.",
        key="quiz-focus",
    )
    if st.button("Make quiz", type="primary") and _guard_scope(selected):
        result = _run_study("/quiz", selected, focus)
        if result is not None:
            st.session_state["quiz"] = result
            st.session_state["quiz_nonce"] += 1
            st.session_state["quiz_checked"] = False
            st.session_state["quiz_picks"] = {}
    result = st.session_state["quiz"]
    if not result:
        return
    questions = result["questions"]
    if not questions:
        st.warning("The model did not return a quiz. Try again, or narrow the focus.")
        if result.get("raw"):
            st.markdown(_render_md(result["raw"]), unsafe_allow_html=True)
        return
    nonce = st.session_state["quiz_nonce"]
    picks: dict[int, int | None] = {}
    with st.form(f"quiz-{nonce}"):
        for index, question in enumerate(questions):
            options = [f"{letter}. {choice}" for letter, choice in zip("ABCD", question["choices"])]
            choice = st.radio(f"{index + 1}. {question['question']}", options, index=None, key=f"q-{nonce}-{index}")
            picks[index] = options.index(choice) if choice in options else None
        checked = st.form_submit_button("Check answers", type="primary")
    if checked:
        st.session_state["quiz_checked"] = True
        st.session_state["quiz_picks"] = picks
    if not st.session_state["quiz_checked"]:
        return
    saved = st.session_state["quiz_picks"]
    correct = 0
    for index, question in enumerate(questions):
        pick = saved.get(index)
        if pick == question["correct_index"]:
            correct += 1
    st.markdown(
        f'<div class="score-card"><strong>{correct} of {len(questions)}</strong><p class="quiet">answered from the cited passages</p></div>',
        unsafe_allow_html=True,
    )
    for index, question in enumerate(questions):
        pick = saved.get(index)
        expected = question["correct_index"]
        if pick == expected:
            st.success(f"{index + 1}. Correct")
        elif pick is None:
            st.warning(f"{index + 1}. Unanswered. The answer is { 'ABCD'[expected] }.")
        else:
            st.error(f"{index + 1}. Not quite. The answer is {'ABCD'[expected]}.")
        if question.get("citation"):
            _citations([question["citation"]], "Source")


def _contradictions(selected: list[str]) -> None:
    st.markdown("### Contradictions")
    st.caption("The model reports only claims that cannot both be true, each tied to a passage.")
    focus = st.text_input(
        "Optional focus",
        placeholder="Leave blank to compare the sampled passages, or name a claim to check.",
        key="conflict-focus",
    )
    if st.button("Find contradictions", type="primary") and _guard_scope(selected):
        st.session_state["conflicts"] = _run_study("/contradictions", selected, focus)
    result = st.session_state["conflicts"]
    if not result:
        return
    st.markdown(_render_md(result["summary"], result["citations"]), unsafe_allow_html=True)
    for conflict in result["conflicts"]:
        left, right = st.columns(2)
        with left:
            _claim("Claim", conflict["claim_a"], conflict.get("citation_a"))
        with right:
            _claim("Conflicts with", conflict["claim_b"], conflict.get("citation_b"))
    _citations(result["citations"], "Passages compared")


def _claim(title: str, text: str, citation: dict | None) -> None:
    visible, pills, _shown = _with_visible_citations(text, [citation] if citation else [])
    for token, label in pills:
        visible = visible.replace(token, label)
    source = ""
    if citation:
        source = (
            f'<p class="who">{html.escape(citation["filename"])} · page {int(citation["page"])}</p>'
        )
    st.markdown(
        f'<article class="claim"><h4>{html.escape(title)}</h4><p>{html.escape(visible)}</p>{source}</article>',
        unsafe_allow_html=True,
    )


def main() -> None:
    _init()
    info, docs, error = _status()
    _hero(docs)
    if error:
        st.error(error)
    selected = _sidebar(docs, info, error)
    library, ask, summary, cards, quiz, conflicts = st.tabs(
        ["Library", "Chat", "Summary", "Flashcards", "Quiz", "Contradictions"]
    )
    with library:
        _library(docs)
    with ask:
        _chat(selected)
    with summary:
        _summary(selected)
    with cards:
        _flashcards(selected)
    with quiz:
        _quiz(selected)
    with conflicts:
        _contradictions(selected)
    st.markdown(
        '<p class="rd-footer">Answers stay on this computer. Page numbers come from the stored passages, not from the model.</p>',
        unsafe_allow_html=True,
    )


main()

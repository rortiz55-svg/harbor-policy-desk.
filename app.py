"""Harbor staff workspace."""
import os
import time
import streamlit as st
import openai
from pipeline import BOOKS, PolicyIndex, guard, load

st.set_page_config(page_title="Harbor | Policy desk", page_icon="⚓", layout="wide")
st.html("""<style>
[data-testid="stMainBlockContainer"]{max-width:1060px;padding-top:3rem}
[data-testid="stSidebar"]{background:#edf5f3}
.hero{background:linear-gradient(110deg,#102f42,#126860);color:white;border-radius:20px;
padding:32px 36px;position:relative;overflow:hidden}
.hero strong{letter-spacing:3px;font-size:11px;color:#a7e9da}
.hero h1{color:white;font-size:clamp(28px,4vw,42px);letter-spacing:-1px;padding:12px 0}
.hero svg{position:absolute;right:-30px;bottom:-16px;width:30%;opacity:.38}
.hero div{position:relative;max-width:75%;line-height:1.5}
.stButton button{border-radius:12px;min-height:48px}
@media(prefers-color-scheme:dark){[data-testid="stSidebar"]{background:inherit}}
</style>""")
state = st.session_state
books = load()
available = list(dict.fromkeys(s.book for s in books))
with st.sidebar:
    st.subheader("⚓ Harbor")
    st.caption("RECOVERY CENTER   /   STAFF")
    st.divider()
    tags = st.multiselect("Department filter", list(BOOKS.values()), placeholder="All departments")
    selected = st.multiselect("Policy handbooks", available, default=available)
    sections = tuple(s for s in books if s.book in selected and (not tags or BOOKS[s.book] in tags))
    clear = st.button("Clear conversation", use_container_width=True)
    if state.get("scope") != sections or clear:
        state.scope = sections
        state.turns = []
    st.caption("Changing the selection starts a new conversation.")
    st.divider()
    st.markdown("**Classroom demo**")
    st.write("Fictional policies only. Never enter names, records or personal details. Questions go to OpenAI.")
    st.caption("For administrative use only. No clinical guidance.")
key = os.getenv("OPENAI_API_KEY")
if not key:
    try:
        key = st.secrets.get("OPENAI_API_KEY")
    except FileNotFoundError:
        key = None


@st.cache_resource(ttl=3600, max_entries=16, show_spinner=False)
def build(scope, _client):
    """Share only the static policy vectors for identical selections."""
    return PolicyIndex(_client, scope)


def show_turn(turn):
    """Show an answer and its ranked evidence."""
    question, answer, hits, elapsed = turn
    with st.chat_message("user"):
        st.text(question)
    with st.chat_message("assistant", avatar="⚓"):
        st.text(answer)
        with st.expander(f"View {len(hits)} sources  ·  {elapsed:.1f} s"):
            for i, (section, score) in enumerate(hits, 1):
                st.markdown(f"**[{i}] {section.book} · {section.title}**")
                st.write(section.body)
                st.caption(f"Cosine similarity {score:.3f} · Ranking signal only")


st.html("""<section class="hero"><svg viewBox="0 0 240 160" fill="none" stroke="#c4f4d9">
<circle cx="145" cy="63" r="34" fill="#ffda96" stroke="none"/>""" +
        "".join(f'<path d="M0 {y} Q60 {y-48} 120 {y} T240 {y}"/>' for y in range(92,180,8)) +
        """</svg><strong>HARBOR &nbsp; / &nbsp; OPERATIONS</strong><h1>Policy desk</h1>
        <div>Find an answer in the recovery center’s staff handbooks and check the source before you act.</div></section>""")
index = None
if len(available) < len(BOOKS):
    st.warning("Some handbooks could not be read. Check the Markdown files.")
if not sections:
    st.warning("Select a handbook and a matching department in the sidebar.")
elif not key:
    st.info("Library preview · Add OPENAI_API_KEY in Streamlit secrets to enable search and chat.")
else:
    try:
        client = openai.OpenAI(api_key=key, timeout=20, max_retries=1)
        with st.spinner("Preparing policy search…"):
            index = build(sections, client)
    except openai.AuthenticationError:
        st.error("Check OPENAI_API_KEY in Streamlit secrets.")
    except openai.RateLimitError:
        st.error("Index unavailable. Check API quota or try again later.")
    except (openai.OpenAIError, ValueError):
        st.error("Index unavailable. Check connectivity and embedding access, then retry.")
    if index is None and st.button("Retry indexing"):
        st.rerun()
count = len(set(s.book for s in sections))
st.caption(f"{count} handbooks   /   {len(sections)} sections   /   " +
           ("Indexed · ready" if index else "Not indexed"))
chat, library, stats = st.tabs(["Ask Harbor", "Policy library", "Session insights"])
with library:
    for book in available:
        active = [s for s in sections if s.book == book]
        with st.expander(f"{book}  ·  {BOOKS[book]}  ·  {len(active)} selected"):
            for s in books:
                if s.book == book:
                    st.markdown("**" + s.title + "**")
                    st.write(s.body)
with chat:
    question = None
    if not state.turns:
        st.subheader("Start with a staff question")
        examples = {"Admissions":"What should visitors bring to intake?",
                    "Visits":"When can families visit on weekends?",
                    "Benefits":"Who handles pending authorization?",
                    "Access":"How do I request an interpreter?"}
        choices = [q for b, q in examples.items() if any(s.book == b for s in sections)]
        for col, q in zip(st.columns(max(1,len(choices))), choices):
            if col.button(q, disabled=index is None, use_container_width=True):
                question = q
    for turn in state.turns:
        show_turn(turn)
    typed = st.chat_input("Ask a general policy question…", disabled=index is None, max_chars=450)
    question = typed or question
    if question:
        warning = guard(question)
        if warning:
            st.warning(warning)
        else:
            try:
                start = time.monotonic()
                with st.spinner("Checking the selected handbooks…"):
                    answer, hits = index.answer(client, question, [t[0] for t in state.turns])
                state.turns.append((question, answer, hits, time.monotonic()-start))
                st.rerun()
            except openai.APITimeoutError:
                st.error("The request timed out. Please retry.")
            except openai.RateLimitError:
                st.error("API limit reached. Retry later or check billing.")
            except (openai.OpenAIError, ValueError, IndexError):
                st.error("Answer unavailable. Check model access and connectivity, then retry.")
    st.caption("Start a new topic by clearing the conversation. The last two questions inform follow-ups.")
with stats:
    a, b, c = st.columns(3)
    a.metric("Completed requests", len(state.turns))
    b.metric("Sections indexed", len(sections) if index else 0)
    c.metric("Mean response time", f"{sum(t[3] for t in state.turns)/len(state.turns):.1f} s" if state.turns else "—")
    st.caption("This conversation only. Timing includes query embedding and generation. Refreshing may reset the session.")

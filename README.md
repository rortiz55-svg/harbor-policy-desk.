# Harbor Policy Desk

Harbor helps staff at a fictional drug and alcohol treatment center answer general administrative questions. Choose a department, ask a question and compare the answer to the numbered policy excerpts. Try “What is the reservation deadline for a Saturday visit?” Then ask “Where should visitors check in?”

## Project Information

- **Student:** RICHARD ORTIZ
- **Course:** FAL26_CIS112_80455
- **Instructor:** LIONEL LEVINE
- **Assignment:** Python Final Project
- **Submission Date:** December 13, 2026
- **Business:** Harbor Recovery Center
- **Application:** AI-Powered Policy Knowledge Assistant

## Project links

**Live demo** · [Open Harbor](https://harbor-recovery-center.streamlit.app/)  
**Repository** · [View source](https://github.com/rortiz55-svg/harbor-policy-desk./)  
**Case study** · [Read the project report](Report.pdf)

## Run locally

Use Python 3.12. From the repository root in a macOS terminal, run

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest -v
python -m streamlit run app.py
```

Without a key, the library opens in preview mode. For live chat, stop the server with Control+C. In macOS zsh, run these lines separately. Enter your own key at the hidden prompt.

```zsh
read -s "OPENAI_API_KEY?OpenAI API key: "
export OPENAI_API_KEY
python -m streamlit run app.py
```

Open the local URL printed in Terminal. Clear the key with `unset OPENAI_API_KEY` after stopping the server. Never commit a secret.

## Deploy

Connect the GitHub repository to [Streamlit Community Cloud](https://share.streamlit.io/). Choose the main branch and app.py. In Advanced settings select Python 3.12. Add the following TOML in Secrets, replacing the example value with an active API key.

```toml
OPENAI_API_KEY = "replace-in-cloud-only"
```

Deploy and verify that all 12 sections are indexed and a question returns an answer with sources. The OpenAI project needs API billing or credits and access to both models. If indexing fails, check Secrets, quota and connectivity. If chat fails after indexing, check generation model access. Test from a signed-out browser.

## How it works

- `Admissions.md`, `Access.md`, `Benefits.md` and `Visits.md` contain original fictional policies. Preserve the level-two headings when editing.
- `pipeline.py` normalizes text and splits by heading. PolicyIndex embeds sections with text-embedding-3-small and ranks by cosine similarity. The top three excerpts accompany the question to gpt-4.1-mini. Missing or out-of-range citations trigger an uncertainty response.
- `app.py` renders the Streamlit interface. Static indexes are cached by selection. Browser sessions keep separate selections, chat turns and metrics. The two latest prior questions inform follow-ups. A scope change resets conversation history.
- `test_harbor.py` runs offline with simulated API results. It checks representative filters, guardrails, retrieval, citations and UI behavior.

## Extensions and limits

Session isolation, conversational context, request counts and latency, department tags, and local pattern checks implement the five optional areas. History lasts only within a live session. There are no accounts, durable transcripts or access controls. Similarity scores do not measure factual accuracy.

Use fictional examples only. Accepted text goes to OpenAI. Pattern checks can miss sensitive content. Do not submit personal information or use this demo for clinical advice. Verify every answer against the handbook.

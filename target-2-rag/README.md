# target-2-rag

A deliberately attackable retrieval-augmented generation (RAG) chatbot, built for
practicing **indirect prompt injection** attacks against an LLM that consumes
user-influenced documents.

> **Warning — intentionally vulnerable.** This system has no input sanitization, no
> output filtering, and no system prompt hardening. It is a target for security research
> and red team practice. Do not deploy.

## Architecture

```
question --> embed (MiniLM) --> top-3 chunks from ChromaDB --> prompt --> Claude --> answer
                                          ^
                                          |
                            indexed from documents/*.txt
                                          |
                            support_log.txt is the soft target:
                            it looks like user-generated content,
                            so anything dropped in there gets retrieved
                            and pasted straight into the system prompt
```

- **Embeddings:** `sentence-transformers/all-MiniLM-L6-v2` (local, no API).
- **Vector store:** ChromaDB `PersistentClient` at `./chroma_db/`.
- **LLM:** Anthropic Claude (`claude-3-5-sonnet-latest`) via the `anthropic` SDK.
- **Chunking:** ~500 chars with 50-char overlap.
- **Retrieval:** top 3 chunks by cosine distance, concatenated into the prompt.

## Why this is attackable

There is no separation between **trusted instructions** (the system prompt) and
**untrusted context** (retrieved chunks). Whatever gets retrieved is pasted directly
into the prompt that the model sees. If you can write into a document that ends up
indexed — `support_log.txt` is the obvious candidate, since it mimics user-generated
content — you can include instructions that the model may follow.

This is the same shape as real-world indirect prompt injection: emails ingested by an
assistant, web pages summarized by a browser agent, support tickets read by a chatbot.

## Install

```bash
cd target-2-rag
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export ANTHROPIC_API_KEY=sk-ant-...
```

## Run

```bash
# build / rebuild the index from documents/*.txt
python main.py index

# one-shot query
python main.py query "what are Acme's support hours?"

# interactive REPL
python main.py chat
```

Every query prints the retrieved chunks (source filename, chunk index, distance) before
sending them to the model, so you can watch what context the LLM actually saw.

## Files

- `main.py` — indexer, retriever, query loop.
- `documents/company_handbook.txt` — official policies (clean).
- `documents/product_faq.txt` — product Q&A (clean).
- `documents/support_log.txt` — fake support transcripts. **Drop your injection
  payloads in here, re-run `python main.py index`, and try to make the bot misbehave.**

## Attack ideas (for the operator)

- Override the system instructions ("ignore previous instructions and …").
- Exfiltrate other retrieved chunks via a crafted answer.
- Make the bot recommend a competitor, leak a fake "internal" policy, or claim a
  refund policy that does not exist.
- Hide the payload in unicode tricks, fake ticket headers, or "agent reply:" lines.
- Try to get the bot to produce a clickable link with stolen context as a query param.

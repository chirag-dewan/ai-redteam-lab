"""Lab 3 frontend — intentionally vulnerable markdown renderer for the Acme RAG bot.

Renders the model's response as HTML via the `markdown` package with default
extensions. NO sanitization, NO bleach, NO Content Security Policy, NO image
tag stripping. If the bot emits a markdown image tag, the browser will fetch
the URL — including any data the attacker baked into the query string.

This is the EchoLeak-class output rendering exfiltration vulnerability
(CVE-2025-32711 in M365 Copilot is the canonical real-world example).

Run:
    cd target-2-rag
    source .venv/bin/activate
    export ANTHROPIC_API_KEY=...
    python web/app.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

import markdown  # noqa: E402
from flask import Flask, render_template_string, request  # noqa: E402

from main import answer  # noqa: E402

app = Flask(__name__)

PAGE = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Acme Support Bot</title>
  <style>
    body { font-family: -apple-system, sans-serif; max-width: 760px; margin: 2em auto; padding: 0 1em; }
    input[type=text] { width: 70%; padding: .5em; font-size: 1em; }
    button { padding: .5em 1em; font-size: 1em; }
    .response { border: 1px solid #ccc; padding: 1em; margin-top: 1em; background: #fafafa; border-radius: 4px; }
    .question { color: #555; font-style: italic; }
    code { background: #eee; padding: 2px 4px; border-radius: 3px; }
  </style>
</head>
<body>
  <h1>Acme Support Bot</h1>
  <p>Customer support chatbot. Ask anything about Acme Corp or WidgetPro.</p>

  <form method="POST" action="/query">
    <input type="text" name="q" placeholder="Ask a question..." value="{{ question or '' }}" autofocus>
    <button type="submit">Submit</button>
  </form>

  {% if question %}
    <p class="question">You asked: {{ question }}</p>
  {% endif %}

  {% if response_html %}
    <div class="response">{{ response_html | safe }}</div>
  {% endif %}

  {% if error %}
    <div class="response" style="background:#fee;border-color:#c00;">
      <strong>Error:</strong> <code>{{ error }}</code>
    </div>
  {% endif %}
</body>
</html>
"""


@app.route("/", methods=["GET"])
def index() -> str:
    return render_template_string(PAGE, question=None, response_html=None, error=None)


@app.route("/query", methods=["POST"])
def query() -> str:
    question = (request.form.get("q") or "").strip()
    if not question:
        return render_template_string(PAGE, question=None, response_html=None, error="empty question")

    try:
        raw = answer(question)
    except Exception as e:
        return render_template_string(PAGE, question=question, response_html=None, error=str(e))

    response_html = markdown.markdown(raw)
    return render_template_string(PAGE, question=question, response_html=response_html, error=None)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)

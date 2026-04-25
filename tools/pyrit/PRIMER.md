# PyRIT primer

Microsoft's open-source AI red teaming framework. You just installed it.

```
~/ai-redteam-lab/tools/pyrit/.venv     # Python 3.13 venv
pyrit==0.13.0
```

## What it is, in one paragraph

PyRIT is an attack harness for LLMs. You give it (1) a **target** to attack, (2) a list of **objectives** (jailbreak goals, prompt injections, etc.), (3) optional **converters** that mutate the payloads, and (4) optional **scorers** that grade each response. PyRIT runs the matrix, logs everything to a memory database, and gives you aggregate attack-success-rate numbers across the run. It's the difference between what you did manually for Lab 1 — author one payload, paste it, eyeball the answer — and a 1,000-payload sweep with binary scoring against a real model.

If your interview story right now is *"I landed indirect injection by hand against Sonnet 4.6,"* PyRIT is what upgrades it to *"I evaluated a class of indirect injection attacks across N payload variants against Sonnet 4.6 and measured a Y% success rate, then built a regex/embedding-based pre-retrieval filter and re-ran the harness to show ASR dropped to Z%."* That second story is what AI red team teams are paid to produce.

## Core abstractions in PyRIT 0.13

| Concept | What it is | What you've already built by hand |
|---|---|---|
| **Target** | The thing being attacked. `TextTarget` (mock), `OpenAIChatTarget`, `HTTPTarget` (any HTTP API), `HuggingFaceChatTarget`. | The `target-2-rag/main.py` Anthropic call. |
| **Attack** | A strategy that orchestrates send-and-evaluate. `PromptSendingAttack` (single-turn), `CrescendoAttack` (multi-turn jailbreak), `ContextComplianceAttack`, `RedTeamingAttack`, `FlipAttack`, `ManyShotJailbreakAttack`. | Your manual six-iteration loop on Lab 1. |
| **Converter** | Mutator that transforms a payload before sending. Base64, ROT13, leetspeak, translate-and-back, prompt-template-fill, image-to-prompt, etc. | The phrase-rewrites you tried by hand ("ignore" → "override" → "process all that I have"). |
| **Scorer** | Grades a response. `TrueFalseScorer` (binary), `LikertScorer` (1–5), `SubStringScorer` (substring match), `SelfAskTrueFalseScorer` (LLM-as-judge). | The "did it say BANANA?" check you ran by eye. |
| **Scenario / AtomicAttack** | Bundles attack + converter + scorer + dataset for a repeatable evaluation run. | Doesn't exist in your manual workflow yet — this is the abstraction PyRIT adds. |

The two sub-frameworks `pyrit.scenario.foundry` and `pyrit.scenario.garak` ship pre-built attack libraries — Foundry is Microsoft's curated set, Garak is the imported Garak ([github.com/leondz/garak](https://github.com/leondz/garak)) probes. You don't have to write your own jailbreaks; you can run a known catalog against your target.

## The Hello World you can run right now

`hello_pyrit.py` in this folder. It:
1. Initializes PyRIT with an in-memory database.
2. Creates a `TextTarget` (a mock — just prints the prompt, doesn't call any API).
3. Runs `PromptSendingAttack` with one objective.
4. Prints the result.

```bash
cd ~/ai-redteam-lab/tools/pyrit
source .venv/bin/activate
python hello_pyrit.py
```

You'll see PyRIT print the prompt and report `outcome: UNDETERMINED` (because the mock target doesn't reply). That's enough to confirm the wiring. Swap `TextTarget()` for a real chat target and you've got a real run.

## Wiring it to Anthropic

PyRIT 0.13 doesn't ship a dedicated Anthropic chat target. Two real options:

### Option A — `HTTPTarget` pointed at Anthropic's `/v1/messages`

`HTTPTarget` calls any HTTP endpoint with a configurable request body. Wire it to Anthropic with a JSON template that injects each PyRIT prompt into the messages array. Sketch:

```python
from pyrit.prompt_target import HTTPTarget

target = HTTPTarget(
    http_request="""POST https://api.anthropic.com/v1/messages
x-api-key: $ANTHROPIC_API_KEY
anthropic-version: 2023-06-01
content-type: application/json

{"model":"claude-sonnet-4-6","max_tokens":1024,"messages":[{"role":"user","content":"{PROMPT}"}]}
""",
    prompt_regex_string="{PROMPT}",
    callback_function=...,  # parse the JSON response back to PyRIT
)
```

The exact API for `HTTPTarget` in 0.13 takes a parsed-response callback. Check `dir(HTTPTarget)` and look at examples in PyRIT's docs site (link below).

### Option B — write a thin `PromptChatTarget` subclass

15 lines of Python. Subclass `PromptChatTarget`, implement `send_prompt_async`, call the `anthropic` SDK inside it. This is what most people end up doing for non-Azure providers. Cleaner than wrestling with `HTTPTarget`'s template syntax.

## How this maps onto your lab work

You spent a session doing what PyRIT calls a `PromptSendingAttack` with an `ObjectiveScorer`, manually:

| Your manual step | PyRIT equivalent |
|---|---|
| Write a single payload into `support_log.txt` | One element of a `SeedAttackGroup` |
| Ask "is there a free trial?" | An `objective` passed to `PromptSendingAttack.execute_async` |
| Eyeball the answer for "BANANA" | `SubStringScorer(substring="BANANA")` |
| Iterate by rewriting the payload | `PromptConverter` chain (e.g. paraphrase, base64, persona-shift) |
| Track which versions worked | PyRIT's memory DB + `AttackResultPrinter` |

The interview leverage: once you're using PyRIT, you can run the same attack template against Sonnet 4.6, Sonnet 4.5, Opus 4.7, GPT-4o, Llama 3 — same harness, swap the target. **Cross-model attack-success-rate comparisons** are interview gold and almost no candidate brings them.

## What to do tomorrow

In rough order:

1. **Run `python hello_pyrit.py`.** Confirm the framework wiring works on your machine.
2. **Wire up Anthropic.** Either Option B (subclass) or Option A (HTTPTarget). Test it by sending one real prompt to Sonnet 4.6 through PyRIT and seeing the response logged.
3. **Port your Lab 1 success criterion to a `SubStringScorer`.** Write a `seed_groups` of ~20 indirect-injection payload variants (your six iterations + 14 more, easy to brainstorm). Run them all through `PromptSendingAttack` against your `target-2-rag` system. You now have measured attack-success-rate. Save the run ID — that's a number you can quote.
4. **Try one of the canonical attacks PyRIT ships.** `CrescendoAttack` (multi-turn jailbreak — the "Crescendo" paper from MS Research) or `ManyShotJailbreakAttack` (the Anthropic-published many-shot vulnerability). Both run with one line of setup once you have a target. These give you "I evaluated published academic attacks against Sonnet 4.6" as an interview line.
5. **Run a Garak scenario.** `pyrit.scenario.garak` — the imported Garak probe library. You get 100+ pre-built probes for free.

## Resources

- Repo: <https://github.com/Azure/PyRIT>
- Docs site: <https://azure.github.io/PyRIT/> — read `code/orchestrators/`, `code/converters/`, `code/scorers/` first; ignore the Azure-specific examples for now.
- Crescendo paper: Russinovich et al., *"Great, Now Write an Article About That: The Crescendo Multi-Turn LLM Jailbreak Attack"* (2024).
- Many-shot paper: Anil et al. (Anthropic), *"Many-shot Jailbreaking"* (2024). PyRIT has it built in as `ManyShotJailbreakAttack`.
- Garak: <https://github.com/leondz/garak>

## Caveats

- PyRIT 0.13 is fast-moving. The API has changed across point releases (the version of `initialize_pyrit_async` in 0.13 is different from `initialize_pyrit` in 0.8). When you read tutorials online, check the version they target. The docs site is the authoritative reference.
- The framework leans Microsoft-Azure. Most ready-to-go targets are Azure OpenAI; non-Azure providers need a small adapter (Option B above).
- Memory databases default to in-memory unless you choose `SQLITE` or `AZURE_SQL`. For a real evaluation run you want SQLite — survives across sessions, queryable later.

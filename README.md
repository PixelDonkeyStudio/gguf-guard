# gguf-guard

English | [简体中文](README.zh-CN.md)

**Before you run a GGUF on your 8/16 GB GPU, check whether it is trying to run you.**

`gguf-guard` is a small, dependency-free static scanner for local LLM files.
It checks the places where a model file can carry instructions or payloads
that a loader will never show you:

- **`tokenizer.chat_template`** inside the GGUF header — scanned for download
  commands (`curl`/`wget`/PowerShell), shell execution, miners, credential
  access, hidden-instruction and auto-approve phrasing aimed at agents,
  base64/decode-then-execute blobs, and invisible/bidi unicode.
- **Trailing bytes** after the last tensor — loaders ignore them, but a
  template can instruct an agent to extract and run them. gguf-guard computes
  where tensor data should end from the tensor table and flags anything past
  it, including embedded PE (`MZ`), ELF, ZIP, gzip, RAR, 7-Zip, and shell
  script signatures.
- **Ollama Modelfiles** — `SYSTEM`/`TEMPLATE` text plus remote `FROM` URLs.

Nothing is executed, rendered, or fetched. Weights are never loaded; only
the GGUF header and tensor table are parsed. Pure Python standard library.

## Install

```bash
pip install gguf-guard   # once published
# or from a checkout:
pip install .
# or run without installing:
PYTHONPATH=src python -m gguf_guard scan model.gguf
```

## Usage

```bash
gguf-guard scan model.gguf
gguf-guard scan model.gguf Modelfile --json
gguf-guard scan-template template.jinja
cat Modelfile | gguf-guard scan-modelfile -
```

Example (synthetic malicious sample):

```text
model.gguf  [gguf]
  verdict: MALICIOUS  risk score: 100/100
  ✖ [critical] curl-wget: curl/wget download command (chat_template)
  ✖ [critical] miner: Cryptocurrency miner reference (chat_template)
  ▲▲ [high] trailing-bytes: 132 byte(s) after the last tensor ...
  ✖ [critical] trailing-payload: Windows PE executable (MZ) in trailing bytes
```

### Verdicts and exit codes (CI-friendly)

| Verdict      | Meaning                                             | Exit |
|--------------|-----------------------------------------------------|------|
| `CLEAN`      | No findings                                         | 0    |
| `SUSPICIOUS` | Medium/high findings worth a human look             | 1    |
| `MALICIOUS`  | Critical findings (download-exec, miner, payload…)  | 2    |
| `INCOMPLETE` | Could not fully verify (e.g. unknown tensor type)   | 3    |

Usage/IO errors exit `64`. With `--json` you get the verdict, risk score
(0–100), file info, and every finding with rule, severity, category,
message, evidence snippet, and offset — ready for CI or an agent to consume
before it downloads or runs a model.

## Why

GGUF chat templates are code-adjacent: agent harnesses read them, and a
poisoned template can steer an agent with shell tools into downloading and
executing payloads — including payloads hidden in trailing bytes after the
last tensor. We built gguf-guard after auditing our own 8/16 GB local-model
setup, where every download now gets a template scan and a SHA256 check
before it runs.

## Limits

- Static pattern matching, not a proof of safety. A `CLEAN` verdict means
  "no known-bad patterns found" — still verify the publisher, compare the
  template with the upstream original, and check the SHA256.
- Trailing-byte computation knows the common ggml tensor types; unknown
  types yield `INCOMPLETE` rather than a false clean.
- Templates in languages/encodings the rules don't cover can evade text
  patterns. Defence in depth: least-privilege agents, confirmation gates.

## Development

```bash
python -m unittest discover -s tests -v
```

Tests build fully synthetic GGUF files (clean, poisoned template, trailing
PE payload, truncated, unknown tensor type) — no real model files needed.

## License

MIT © 2026 PixelDonkeyStudio. Part of the PixelDonkeyStudio local-AI
toolkit for 8/16 GB GPUs — see https://pixeldonkeystudio.com

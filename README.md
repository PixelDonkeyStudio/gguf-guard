# gguf-guard

English | [简体中文](README.zh-CN.md)

[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](pyproject.toml)
[![Dependencies: none](https://img.shields.io/badge/dependencies-none-brightgreen.svg)](#install)
[![Tests: 19 passing](https://img.shields.io/badge/tests-19%20passing-brightgreen.svg)](#development)

**Before you run a GGUF on your 8/16 GB GPU, check whether it is trying to run you.**

![gguf-guard terminal demo](assets/demo.svg)

```bash
pip install . && gguf-guard scan model.gguf
```

One command. Zero dependencies. Nothing executed, rendered, or fetched —
weights are never loaded, only the GGUF header and tensor table are parsed.
Verdicts are CI-friendly: `CLEAN` 0 · `SUSPICIOUS` 1 · `MALICIOUS` 2 ·
`INCOMPLETE` 3, with `--json` for agents and pipelines.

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


## More from PixelDonkeyStudio

Free tools for the 8/16 GB local-AI sweet spot — measured on real hardware,
not estimated:

- **[gguf-guard](https://github.com/PixelDonkeyStudio/gguf-guard)** — scan a GGUF before you run it (chat_template, trailing bytes, Modelfile)
- **[local-donkey-skills](https://github.com/PixelDonkeyStudio/local-donkey-skills)** — six agent skills for 8/16 GB local AI
- **[Local LLM Fit Checker](https://huggingface.co/spaces/PixelDonkeyStudio/local-llm-fit-checker)** — will it fit your GPU? + GGUF template scan in the browser
- **[gguf-guard on Hugging Face](https://huggingface.co/spaces/PixelDonkeyStudio/gguf-guard)** — paste-and-scan, nothing uploaded
- **[Local Donkey Team](https://pixeldonkeystudio.gumroad.com/l/amyjyh)** — the $19 playbook: run a full local AI work crew on one 16 GB GPU
- **[pixeldonkeystudio.com](https://pixeldonkeystudio.com)** — tools, templates, games & design

## License

MIT © 2026 PixelDonkeyStudio. Part of the PixelDonkeyStudio local-AI
toolkit for 8/16 GB GPUs — see https://pixeldonkeystudio.com

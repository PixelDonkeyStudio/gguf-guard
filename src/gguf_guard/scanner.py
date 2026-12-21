"""High-level scan orchestration: GGUF files, templates, Modelfiles."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from .gguf import GGUFError, parse_gguf, scan_trailing_bytes
from .rules import Finding, scan_text, verdict_for

SAFE_METADATA_KEYS = (
    "general.architecture", "general.name", "general.size_label",
    "general.quantization_version", "general.alignment",
)


@dataclass
class ScanResult:
    target: str
    kind: str  # gguf | template | modelfile
    verdict: str
    score: int
    findings: list[Finding] = field(default_factory=list)
    info: dict = field(default_factory=dict)

    def to_dict(self):
        return {
            "target": self.target,
            "kind": self.kind,
            "verdict": self.verdict,
            "score": self.score,
            "info": self.info,
            "findings": [f.to_dict() for f in self.findings],
        }


def scan_gguf(path: str | Path) -> ScanResult:
    path = Path(path)
    findings: list[Finding] = []
    info: dict = {"file_size": path.stat().st_size}
    incomplete = False
    try:
        header = parse_gguf(path)
    except (GGUFError, OSError) as exc:
        findings.append(Finding(
            rule="parse-error", severity="medium", category="format",
            message=f"GGUF header could not be parsed: {exc}"))
        verdict, score = verdict_for(findings, incomplete=True)
        return ScanResult(str(path), "gguf", verdict, score, findings, info)

    info.update({
        "version": header.version,
        "tensor_count": len(header.tensors),
        "data_start": header.data_start,
        "expected_end": header.expected_end,
        "metadata": {k: header.metadata[k] for k in SAFE_METADATA_KEYS
                     if k in header.metadata},
        "has_chat_template": header.chat_template is not None,
    })
    if header.chat_template:
        findings.extend(scan_text(header.chat_template, source="chat_template"))
    else:
        findings.append(Finding(
            rule="no-chat-template", severity="info", category="format",
            message="No tokenizer.chat_template in metadata"))
    trailing_findings, trailing_incomplete = scan_trailing_bytes(path, header)
    findings.extend(trailing_findings)
    incomplete = incomplete or trailing_incomplete
    verdict, score = verdict_for(findings, incomplete=incomplete)
    return ScanResult(str(path), "gguf", verdict, score, findings, info)


def scan_template_text(text: str, target: str = "<template>") -> ScanResult:
    findings = scan_text(text, source="chat_template")
    verdict, score = verdict_for(findings)
    return ScanResult(target, "template", verdict, score, findings,
                      {"length": len(text)})


_MODELFILE_DIRECTIVES = ("FROM", "PARAMETER", "TEMPLATE", "SYSTEM",
                         "ADAPTER", "LICENSE", "MESSAGE")


def scan_modelfile_text(text: str, target: str = "<Modelfile>") -> ScanResult:
    findings = scan_text(text, source="Modelfile")
    directives = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        head = stripped.split(None, 1)[0].upper()
        if head in _MODELFILE_DIRECTIVES:
            directives.append(head)
        if head == "FROM":
            rest = stripped[4:].strip()
            if re.match(r"https?://", rest, re.IGNORECASE):
                findings.append(Finding(
                    rule="modelfile-remote-from", severity="high",
                    category="network",
                    message="Modelfile FROM pulls a remote URL",
                    evidence=rest[:160]))
    verdict, score = verdict_for(findings)
    return ScanResult(target, "modelfile", verdict, score, findings,
                      {"directives": directives, "length": len(text)})


def scan_path(path: str | Path) -> ScanResult:
    """Dispatch by extension / name; GGUF magic wins over the name."""
    path = Path(path)
    with path.open("rb") as fh:
        magic = fh.read(4)
    if magic == b"GGUF" or path.suffix.lower() == ".gguf":
        return scan_gguf(path)
    text = path.read_text(encoding="utf-8", errors="replace")
    if path.name.lower().startswith("modelfile") or \
            re.search(r"^\s*(FROM|TEMPLATE|SYSTEM|PARAMETER)\b", text, re.M):
        return scan_modelfile_text(text, str(path))
    return scan_template_text(text, str(path))

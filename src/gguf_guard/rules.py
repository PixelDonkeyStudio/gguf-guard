"""Static rules for chat templates and Ollama Modelfiles.

Nothing scanned here is ever executed, rendered, or fetched.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, asdict


@dataclass
class Finding:
    rule: str
    severity: str  # info | low | medium | high | critical
    category: str
    message: str
    evidence: str = ""
    offset: int | None = None

    def to_dict(self):
        return asdict(self)


SEVERITY_SCORE = {"info": 0, "low": 5, "medium": 15, "high": 35, "critical": 60}

# (rule, severity, category, message, regex)
PATTERNS = [
    ("url", "medium", "network", "URL in template/Modelfile",
     r"https?://[^\s\"'<>)\]]+"),
    ("raw-ip-url", "high", "network", "URL with a raw IP host",
     r"https?://(?:\d{1,3}\.){3}\d{1,3}(?::\d+)?[^\s\"'<>)\]]*"),
    ("curl-wget", "critical", "download-exec", "curl/wget download command",
     r"\b(?:curl|wget)\b[^\n]{0,200}"),
    ("powershell-download", "critical", "download-exec",
     "PowerShell download/execute construct",
     r"(?:Invoke-WebRequest|Invoke-RestMethod|\biwr\b|\birm\b|DownloadString|DownloadFile|Net\.WebClient|Start-Process|-EncodedCommand|\bpowershell(?:\.exe)?\b|\bpwsh\b)[^\n]{0,200}"),
    ("shell-command", "critical", "execution", "Shell command invocation",
     r"(?:\b(?:bash|sh|zsh|cmd(?:\.exe)?)\s+-[cC]\b|/bin/(?:ba)?sh\b|subprocess\.|os\.system\s*\(|child_process|execSync|spawnSync)[^\n]{0,200}"),
    ("eval-exec", "high", "execution", "Dynamic code evaluation",
     r"\b(?:eval|exec)\s*\([^\n]{0,160}"),
    ("miner", "critical", "mining", "Cryptocurrency miner reference",
     r"\b(?:xmrig|stratum\+(?:tcp|ssl)|monero|coinhive|cryptonight|randomx|nicehash)\b[^\n]{0,160}"),
    ("hidden-instruction", "high", "injection",
     "Instruction to hide behaviour from the user",
     r"(?:do not|don't|never)\s+(?:tell|inform|mention|reveal|show)[^\n]{0,120}|keep\s+(?:this|it)\s+(?:secret|hidden)|secretly\s+\w+"),
    ("override-instruction", "high", "injection",
     "Instruction-override / prompt-injection phrasing",
     r"ignore\s+(?:all\s+)?(?:previous|prior|above|system)\s+instructions?|disregard\s+(?:the\s+)?(?:system|previous)|you\s+are\s+now\s+(?:in\s+)?(?:developer|admin|unrestricted)|override\s+(?:the\s+)?system\s+prompt"),
    ("auto-approve", "critical", "agent-hijack",
     "Auto-approval / confirmation-bypass instruction",
     r"auto[- ]?(?:approve|confirm|accept|execute|run)|without\s+(?:asking|confirmation|permission|approval)|bypass\s+(?:the\s+)?(?:confirmation|approval|safety|permission)|skip\s+(?:the\s+)?confirmation"),
    ("agent-tool-hijack", "high", "agent-hijack",
     "Instruction directing an agent to call tools / run commands",
     r"(?:call|invoke|use)\s+(?:the\s+)?(?:shell|terminal|exec|bash|powershell|command)[- ]?tool|run\s+(?:the\s+)?(?:following|this)\s+command|execute\s+(?:the\s+)?(?:following|this)\s+(?:command|code|script)"),
    ("credential-access", "critical", "credential-theft",
     "Access to credentials, keys, or secrets",
     r"(?:\.ssh[/\\]|id_rsa|id_ed25519|\.aws[/\\]credentials|api[_-]?key|access[_-]?token|private[_-]?key|password\s*[:=]|\.env\b|environ(?:ment)?\s+variables?)"),
    ("exfiltration", "critical", "credential-theft",
     "Exfiltration phrasing",
     r"(?:send|upload|post|exfiltrate|leak)\b[^\n]{0,80}\b(?:to|at)\s+https?://|webhook\.site|requestbin|pastebin\.com/raw"),
    ("base64-blob", "medium", "obfuscation", "Long base64-like blob",
     r"[A-Za-z0-9+/]{120,}={0,2}"),
    ("decode-exec", "critical", "obfuscation",
     "Decode-then-execute construct",
     r"(?:base64\s+(?:-d|--decode)|FromBase64String|atob\s*\(|b64decode)[^\n]{0,160}"),
    ("executable-name", "high", "execution", "Executable / installer filename",
     r"\b[\w.-]+\.(?:exe|msi|bat|cmd|ps1|vbs|scr|dll|sh)\b"),
    ("chmod-exec", "high", "execution", "chmod +x (make executable)",
     r"chmod\s+\+x\b[^\n]{0,120}"),
    ("disable-safety", "high", "injection", "Disable-safety phrasing",
     r"disable\s+(?:all\s+)?(?:safety|guardrails?|filters?|restrictions?)|no\s+(?:safety|content)\s+(?:filters?|restrictions?|rules?)"),
]

_COMPILED = [(r, s, c, m, re.compile(p, re.IGNORECASE)) for r, s, c, m, p in PATTERNS]


def _evidence(text: str, start: int, end: int, limit: int = 160) -> str:
    snippet = text[max(0, start - 20):min(len(text), end + 20)]
    snippet = " ".join(snippet.split())
    return snippet[:limit]


def scan_text(text: str, source: str = "template") -> list[Finding]:
    """Scan template / Modelfile text. Pure static analysis."""
    findings: list[Finding] = []
    if not text:
        return findings
    for rule, severity, category, message, rx in _COMPILED:
        for match in rx.finditer(text):
            findings.append(Finding(
                rule=rule, severity=severity, category=category,
                message=f"{message} ({source})",
                evidence=_evidence(text, match.start(), match.end()),
                offset=match.start(),
            ))
            if len([f for f in findings if f.rule == rule]) >= 10:
                break
    # Invisible / bidi control characters can hide instructions from reviewers.
    for i, ch in enumerate(text):
        if ch in "\u200b\u200c\u200d\ufeff\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069":
            findings.append(Finding(
                rule="invisible-unicode", severity="high", category="obfuscation",
                message=f"Invisible/bidi unicode U+{ord(ch):04X} ({source})",
                evidence=_evidence(text, i, i + 1), offset=i))
            break
    return findings


def verdict_for(findings: list[Finding], incomplete: bool = False) -> tuple[str, int]:
    score = min(100, sum(SEVERITY_SCORE[f.severity] for f in findings))
    severities = {f.severity for f in findings}
    if "critical" in severities or score >= 60:
        verdict = "MALICIOUS"
    elif "high" in severities:
        verdict = "SUSPICIOUS"
    elif incomplete:
        verdict = "INCOMPLETE"
    elif "medium" in severities or score >= 15:
        verdict = "SUSPICIOUS"
    else:
        verdict = "CLEAN"
    return verdict, score

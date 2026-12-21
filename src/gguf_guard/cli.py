"""gguf-guard command line interface.

Exit codes (CI-friendly):
  0  CLEAN
  1  SUSPICIOUS
  2  MALICIOUS
  3  INCOMPLETE (could not fully verify)
  64 usage / IO error
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .scanner import ScanResult, scan_modelfile_text, scan_path, scan_template_text

EXIT_CODES = {"CLEAN": 0, "SUSPICIOUS": 1, "MALICIOUS": 2, "INCOMPLETE": 3}
_SEVERITY_MARK = {"info": "·", "low": "!", "medium": "▲", "high": "▲▲",
                  "critical": "✖"}


def _print_human(result: ScanResult) -> None:
    print(f"{result.target}  [{result.kind}]")
    print(f"  verdict: {result.verdict}  risk score: {result.score}/100")
    for key, value in result.info.items():
        print(f"  {key}: {value}")
    if not result.findings:
        print("  no findings")
    for finding in result.findings:
        mark = _SEVERITY_MARK.get(finding.severity, "?")
        print(f"  {mark} [{finding.severity}] {finding.rule}: {finding.message}")
        if finding.evidence:
            print(f"      evidence: {finding.evidence}")
    print("  note: a clean scan is not a guarantee of safety; verify the "
          "publisher and SHA256 too.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="gguf-guard",
        description="Scan GGUF chat templates, trailing bytes, and Ollama "
                    "Modelfiles before you run a local model. "
                    "Static analysis only — nothing is executed.")
    parser.add_argument("--version", action="version",
                        version=f"gguf-guard {__version__}")
    sub = parser.add_subparsers(dest="command")

    scan = sub.add_parser("scan", help="scan GGUF / template / Modelfile paths")
    scan.add_argument("paths", nargs="+", help="files to scan")
    scan.add_argument("--json", action="store_true", help="JSON output")

    template = sub.add_parser("scan-template",
                              help="scan chat-template text from a file or stdin")
    template.add_argument("path", nargs="?", default="-",
                          help="template file, or - for stdin")
    template.add_argument("--json", action="store_true", help="JSON output")

    modelfile = sub.add_parser("scan-modelfile",
                               help="scan an Ollama Modelfile (or stdin)")
    modelfile.add_argument("path", nargs="?", default="-",
                           help="Modelfile path, or - for stdin")
    modelfile.add_argument("--json", action="store_true", help="JSON output")

    args = parser.parse_args(argv)
    if not args.command:
        parser.print_help()
        return 64

    results: list[ScanResult] = []
    try:
        if args.command == "scan":
            for raw in args.paths:
                path = Path(raw)
                if not path.is_file():
                    print(f"gguf-guard: no such file: {raw}", file=sys.stderr)
                    return 64
                results.append(scan_path(path))
        elif args.command == "scan-template":
            text = sys.stdin.read() if args.path == "-" else \
                Path(args.path).read_text(encoding="utf-8", errors="replace")
            results.append(scan_template_text(text, args.path))
        elif args.command == "scan-modelfile":
            text = sys.stdin.read() if args.path == "-" else \
                Path(args.path).read_text(encoding="utf-8", errors="replace")
            results.append(scan_modelfile_text(text, args.path))
    except OSError as exc:
        print(f"gguf-guard: {exc}", file=sys.stderr)
        return 64

    if args.json:
        payload = results[0].to_dict() if len(results) == 1 else \
            [r.to_dict() for r in results]
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    else:
        for result in results:
            _print_human(result)

    priority = {"CLEAN": 0, "SUSPICIOUS": 1, "INCOMPLETE": 2, "MALICIOUS": 3}
    worst = max(results, key=lambda r: priority[r.verdict])
    return EXIT_CODES[worst.verdict]


if __name__ == "__main__":
    raise SystemExit(main())

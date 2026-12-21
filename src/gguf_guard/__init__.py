"""gguf-guard: static safety scanner for GGUF models and Modelfiles."""
from .scanner import ScanResult, scan_gguf, scan_modelfile_text, scan_path, scan_template_text

__version__ = "0.1.0"
__all__ = ["ScanResult", "scan_gguf", "scan_modelfile_text", "scan_path",
           "scan_template_text", "__version__"]

# Same filename, new file — verify the hash and chat_template before you trust it

[中文](README.zh-CN.md)

On 28 December 2026, Unsloth replaced 11 of its Qwen4-35B-A3B GGUF quantizations with new Dynamic v3.5 files. The names did not change, and the model card says "Redownload for the improvements". An old copy looks exactly like a new one.

## Which 11 files changed

UD-IQ1_S, UD-IQ1_M, UD-IQ2_XXS, UD-IQ2_XS, UD-IQ3_XXS, UD-IQ3_S, UD-Q2_K_XL, UD-Q3_K_XL, UD-Q4_K_XL, UD-Q6_K, UD-Q8_K_XL.

Not updated: UD-IQ2_S, UD-IQ2_M, UD-IQ4_XS, UD-IQ4_NL, UD-Q4_K_S, UD-Q4_K_M, the UD-Q5 files, UD-Q6_K_XL, Q8_0, BF16. Note the model card's own examples use UD-Q4_K_M, which did not change; pick UD-Q4_K_XL for the new 4-bit file.

Each quantization is split in two. In UD-Q3_K_XL, UD-Q4_K_XL and UD-Q8_K_XL only the first part changed; the second part (the engram, an n-gram lookup table) is still the old upload. UD-Q4_K_XL is a new 25.1 GB first part plus an unchanged 11.5 GB second part: 36.6 GB total.

## Vendor numbers (not our measurements)

Unsloth's own benchmarks against the official FP8 model, sizes excluding engram:

| Quant | Size (excl. engram) | FP8 score retained |
| --- | --- | --- |
| UD-IQ2_XS | 12.5 GB | 93.35% |
| UD-Q2_K_XL | 15.7 GB | 95.06% |
| UD-IQ3_S | 17.9 GB | 96.08% |
| UD-Q4_K_XL | 24.5 GB | 97.08% |
| UD-Q8_K_XL | 39.9 GB | 98.45% |

Caveat: the benchmarks used one shared BF16 engram, not the IQ4_NL engram in the default download, and the table's 24.5 GB is not the default download's 36.6 GB. We have not run the new files; treat these as vendor claims.

## Fit Checker table (file size only)

Size against VRAM/RAM tiers only. This does not claim comfortable running: KV cache, context length and engram placement all take more memory (the engram can sit on SSD, per Unsloth). We have not tested these files on 8GB or 16GB cards.

| Quant | File size (excl. engram) | 8GB tier | 16GB tier |
| --- | --- | --- | --- |
| UD-IQ2_XS | 12.5 GB | Does not fit | Fits by size, tight |
| UD-Q2_K_XL | 15.7 GB | Does not fit | Borderline, no KV headroom |
| UD-IQ3_S | 17.9 GB | Does not fit | Does not fit |
| UD-Q4_K_XL | 24.5 GB (36.6 GB default download) | Does not fit | Does not fit |
| UD-Q8_K_XL | 39.9 GB | Does not fit | Does not fit |

Bottom line: nothing here fits the 8GB tier; on 16GB only UD-IQ2_XS fits by size and UD-Q2_K_XL is borderline. MoE offload to system RAM is a different story and we have not measured its speed, so no verdict.

## After redownloading, verify before duty

The failure mode of a same-name swap: you think you have the new file but your cache still holds the old one, or a resumed download splices into a file with the right size and wrong bytes. Before wiring it to agent tools, do two things:

1. **SHA256 check** against the hash on the Hugging Face file page. The new UD-Q4_K_XL first part is `a890a0e126b81d9718d67d35f848c6e92d63d25e34984d4d2d663cedb40fd9ce`.
   ```
   sha256sum <your-model-folder>/UD-Q4_K_XL/Qwen4-35B-A3B-UD-Q4_K_XL-00001-of-00002.gguf
   ```
2. **Full chat_template scan**: parse the GGUF metadata and read the whole chat_template for hidden instructions, URLs or commands. Genuine weights with a poisoned template still bite, especially behind auto-confirm agent tools.

Redownload (reuse your folder; only changed files transfer):

```
hf download unsloth/Qwen4-35B-A3B-GGUF --include "UD-Q4_K_XL/*" --local-dir <your-model-folder>
```

Restart llama-server or your app afterwards; a running server keeps the old weights in memory. For Ollama, re-run `ollama create` — replacing files on disk does not update an existing model.

Note: gguf-guard is our template-scanning tool idea; this post does not claim it detects anything wrong with these files. This is an official refresh, not a poisoning. Hash and template checks are the general habit that protects against same-name confusion and corrupt resumes.

## Sources

- GeekByte (2026-12-28): https://geekbyte.com/post/unsloth-dynamic-3-5-qwen4-35b-a3b-gguf-redownload/
- Wccftech (2026-12-29): https://wccftech.com/unsloth-squeezes-alibabas-qwen4-35b-ai-into-just-16-gb-of-ram-delivering-near-fp8-performance-with-its-new-ggufs/

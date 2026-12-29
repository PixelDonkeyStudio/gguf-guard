# 同名文件已换新，先验 SHA256 和 chat_template 再上岗

[English](README.md)

2026 年 12 月 28 日，Unsloth 把 Qwen4-35B-A3B GGUF 的 11 个量化档换成了 Dynamic v3.5 新文件，文件名不变，模型卡写「Redownload for the improvements」。旧文件和新文件同名，看着一模一样。

## 换了哪 11 个

UD-IQ1_S、UD-IQ1_M、UD-IQ2_XXS、UD-IQ2_XS、UD-IQ3_XXS、UD-IQ3_S、UD-Q2_K_XL、UD-Q3_K_XL、UD-Q4_K_XL、UD-Q6_K、UD-Q8_K_XL。

没换的：UD-IQ2_S、UD-IQ2_M、UD-IQ4_XS、UD-IQ4_NL、UD-Q4_K_S、UD-Q4_K_M、UD-Q5 系列、UD-Q6_K_XL、Q8_0、BF16。注意模型卡示例用的 UD-Q4_K_M 没换，要新 4-bit 选 UD-Q4_K_XL。

每个量化分两片。UD-Q3_K_XL、UD-Q4_K_XL、UD-Q8_K_XL 只有第一片换了，第二片（engram，n-gram 查找表）还是旧的。UD-Q4_K_XL 新第一片 25.1 GB + 旧第二片 11.5 GB = 36.6 GB。

## 厂商自测数字（不是我们的实测）

Unsloth 自测，参照官方 FP8，大小不含 engram：

| 量化 | 大小（不含 engram） | 保留 FP8 分数 |
| --- | --- | --- |
| UD-IQ2_XS | 12.5 GB | 93.35% |
| UD-Q2_K_XL | 15.7 GB | 95.06% |
| UD-IQ3_S | 17.9 GB | 96.08% |
| UD-Q4_K_XL | 24.5 GB | 97.08% |
| UD-Q8_K_XL | 39.9 GB | 98.45% |

注意：基准测试用的是共享 BF16 engram，不是默认下载里的 IQ4_NL engram，表里的 24.5 GB 也不是默认下载的 36.6 GB。我们没跑过新文件，数字按厂商说法引用。

## Fit Checker 适配表（只按文件大小算）

只按文件大小对显存/内存档位，不宣称跑得舒服。KV cache、上下文长度、engram 放置都会再吃内存；engram 可放 SSD（厂商说法）。我们没在 8GB/16GB 卡上测过这些文件。

| 量化 | 文件大小（不含 engram） | 8GB 档 | 16GB 档 |
| --- | --- | --- | --- |
| UD-IQ2_XS | 12.5 GB | 装不下 | 大小装得下，余量紧 |
| UD-Q2_K_XL | 15.7 GB | 装不下 | 贴边，KV 无余量 |
| UD-IQ3_S | 17.9 GB | 装不下 | 装不下 |
| UD-Q4_K_XL | 24.5 GB（默认下载 36.6 GB） | 装不下 | 装不下 |
| UD-Q8_K_XL | 39.9 GB | 装不下 | 装不下 |

结论：8GB 档这批全装不下；16GB 档只有 UD-IQ2_XS 大小上够，UD-Q2_K_XL 贴边。MoE 卸载到系统内存是另一回事，速度我们没测，不下结论。

## 重下之后先验再上岗

同名换新最容易翻车的地方：你以为下了新的，其实缓存里还是旧的；或者续传拼接出大小对、字节错的坏文件。接 agent 工具之前做两步：

1. **SHA256 对账**：和 Hugging Face 文件页的哈希比对。例如 UD-Q4_K_XL 新第一片的 SHA256 是 `a890a0e126b81d9718d67d35f848c6e92d63d25e34984d4d2d663cedb40fd9ce`。
   ```
   sha256sum <your-model-folder>/UD-Q4_K_XL/Qwen4-35B-A3B-UD-Q4_K_XL-00001-of-00002.gguf
   ```
2. **chat_template 全文扫描**：解析 GGUF 元数据，把 chat_template 通读一遍，查隐藏指令、URL、命令。权重是正品，模板里藏东西照样中招，尤其接免确认的 agent 工具时。

重下命令（复用原文件夹，已更新的才传）：

```
hf download unsloth/Qwen4-35B-A3B-GGUF --include "UD-Q4_K_XL/*" --local-dir <your-model-folder>
```

下完重启 llama-server 或你的应用，运行中的服务内存里还是旧权重。Ollama 要重跑 `ollama create`，光换磁盘文件不更新已建模型。

说明：gguf-guard 是我们做模板扫描的工具思路，本文不宣称它能检测这批文件有问题——这批是官方换新，不是投毒。验哈希和模板是防同名混淆和续传损坏的通用习惯。

## 来源

- GeekByte（2026-12-28）：https://geekbyte.com/post/unsloth-dynamic-3-5-qwen4-35b-a3b-gguf-redownload/
- Wccftech（2026-12-29）：https://wccftech.com/unsloth-squeezes-alibabas-qwen4-35b-ai-into-just-16-gb-of-ram-delivering-near-fp8-performance-with-its-new-ggufs/

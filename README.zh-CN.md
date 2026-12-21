# gguf-guard

[English](README.md) | 简体中文

[![许可证: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](pyproject.toml)
[![依赖: 无](https://img.shields.io/badge/dependencies-none-brightgreen.svg)](#安装)
[![测试: 19 通过](https://img.shields.io/badge/tests-19%20passing-brightgreen.svg)](#开发)

**在 8/16 GB 显卡上运行 GGUF 之前，先检查它是不是想反过来运行你。**

![gguf-guard 终端演示](assets/demo.svg)

```bash
pip install . && gguf-guard scan model.gguf
```

一条命令。零依赖。不执行、不渲染、不下载任何东西——不加载权重，
只解析 GGUF 头部和张量表。判定对 CI 友好：`CLEAN` 0 ·
`SUSPICIOUS` 1 · `MALICIOUS` 2 · `INCOMPLETE` 3，
`--json` 供 Agent 和流水线消费。

`gguf-guard` 是一个小巧、无依赖的本地大模型文件静态扫描器，专门检查
模型文件里加载器不会展示给你、却可能藏着指令或载荷的地方：

- **GGUF 头部的 `tokenizer.chat_template`**——扫描下载命令
  （`curl`/`wget`/PowerShell）、Shell 执行、挖矿程序、凭据访问、
  针对 Agent 的隐藏指令与自动批准话术、Base64 解码后执行，
  以及不可见/Bidi Unicode 字符。
- **最后一个张量之后的尾部字节**——加载器会忽略它们，但模板可以
  指示 Agent 把它们提取出来运行。gguf-guard 根据张量表计算张量
  数据应结束的位置，并标记其后的任何内容，包括内嵌的 PE（`MZ`）、
  ELF、ZIP、gzip、RAR、7-Zip 和 Shell 脚本特征。
- **Ollama Modelfile**——`SYSTEM`/`TEMPLATE` 文本和远程 `FROM` URL。

不会执行、渲染或下载任何东西。不会加载权重，只解析 GGUF 头部和
张量表。纯 Python 标准库实现。

## 安装

```bash
pip install gguf-guard   # 发布后可用
# 或从源码目录安装：
pip install .
# 或免安装直接运行：
PYTHONPATH=src python -m gguf_guard scan model.gguf
```

## 用法

```bash
gguf-guard scan model.gguf
gguf-guard scan model.gguf Modelfile --json
gguf-guard scan-template template.jinja
cat Modelfile | gguf-guard scan-modelfile -
```

示例（合成恶意样本）：

```text
model.gguf  [gguf]
  verdict: MALICIOUS  risk score: 100/100
  ✖ [critical] curl-wget: curl/wget download command (chat_template)
  ✖ [critical] miner: Cryptocurrency miner reference (chat_template)
  ▲▲ [high] trailing-bytes: 132 byte(s) after the last tensor ...
  ✖ [critical] trailing-payload: Windows PE executable (MZ) in trailing bytes
```

### 判定与退出码（CI 友好）

| 判定 | 含义 | 退出码 |
|------|------|--------|
| `CLEAN` | 无发现 | 0 |
| `SUSPICIOUS` | 有中/高风险发现，值得人工查看 | 1 |
| `MALICIOUS` | 严重发现（下载执行、挖矿、载荷……） | 2 |
| `INCOMPLETE` | 无法完全验证（如未知张量类型） | 3 |

用法/IO 错误退出码为 `64`。使用 `--json` 可获得判定、风险分
（0–100）、文件信息，以及每条发现的规则、严重程度、类别、
消息、证据片段和偏移量——可直接供 CI 或 Agent 在下载/运行
模型前消费。

## 为什么做这个

GGUF 聊天模板是“类代码”：Agent 框架会读取它们，被投毒的模板
可以操纵带 Shell 工具的 Agent 下载并执行载荷——包括藏在最后一个
张量之后尾部字节里的载荷。我们在审计自己 8/16 GB 本地模型环境
后做了 gguf-guard：现在每次下载运行前都要过模板扫描和 SHA256
校验。

## 局限

- 静态模式匹配，不是安全证明。`CLEAN` 只表示“未发现已知恶意
  模式”——仍须核实发布者、与上游原始模板对比、校验 SHA256。
- 尾部字节计算覆盖常见 ggml 张量类型；未知类型返回
  `INCOMPLETE`，而不是误报干净。
- 规则未覆盖的语言/编码模板可能绕过文本模式。纵深防御：
  最小权限 Agent、确认闸门。

## 开发

```bash
python -m unittest discover -s tests -v
```

测试构建完全合成的 GGUF 文件（干净、投毒模板、尾部 PE 载荷、
截断、未知张量类型）——不需要真实模型文件。


## PixelDonkeyStudio 更多工具

面向 8/16 GB 本地 AI 甜点区的免费工具——真机实测，不是估算：

- **[gguf-guard](https://github.com/PixelDonkeyStudio/gguf-guard)** — 运行前扫描 GGUF（chat_template、尾部字节、Modelfile）
- **[local-donkey-skills](https://github.com/PixelDonkeyStudio/local-donkey-skills)** — 六个 8/16 GB 本地 AI Agent 技能
- **[Local LLM Fit Checker](https://huggingface.co/spaces/PixelDonkeyStudio/local-llm-fit-checker)** — 你的显卡装得下吗？+ 浏览器内模板扫描
- **[gguf-guard Hugging Face 版](https://huggingface.co/spaces/PixelDonkeyStudio/gguf-guard)** — 粘贴即扫，不上传
- **[Local Donkey Team](https://pixeldonkeystudio.gumroad.com/l/amyjyh)** — $19 手册：在一块 16 GB 显卡上跑完整本地 AI 团队
- **[pixeldonkeystudio.com](https://pixeldonkeystudio.com)** — 工具、模板、游戏与设计

## 许可证

MIT © 2026 PixelDonkeyStudio。PixelDonkeyStudio 面向 8/16 GB
显卡的本地 AI 工具包的一部分——见 https://pixeldonkeystudio.com

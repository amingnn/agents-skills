# 英语翻译解析 Skill 使用说明

这个仓库存放 Codex skill `correct-english-translation`。它用于读取同一份 `翻译.md` 中的英文原文和中文译文，生成两个学习文件：

- `翻译-复习.md`：速览最小错误单位；错误词条本身可跳转到解析稿。
- `翻译-解析.md`：按 Text 生成详细解析、正确理解、建议译文、文章总结、全局总结和评分。

生成文件开头不写 `# 翻译解析 - 翻译.md` 或 `# 翻译复习 - 翻译.md` 这类一级标题；解析稿直接从 `## 依据` 开始，复习稿直接从 `## 来源` 开始。

## 安装

将本仓库放到 Codex skills 目录下，或复制到：

```bash
~/.codex/skills/correct-english-translation
```

目录结构应包含：

```text
correct-english-translation/
├── SKILL.md
├── README.md
└── agents/
    └── openai.yaml
```

## 调用方式

在 Codex 中直接选择 `英语翻译解析`，或在消息中写：

```text
$correct-english-translation
```

也可以使用完整路径：

```text
[$correct-english-translation](/Users/aming/.codex/skills/correct-english-translation/SKILL.md)
```

## 输入文件

默认输入文件是当前目录下的 `翻译.md`。该文件同时包含：

- 英文原文
- 你的中文翻译

支持以下结构：

- 先放完整英文原文，再放整篇中文翻译。
- 每段英文原文后跟对应中文翻译。
- 每句英文原文后跟对应中文翻译。
- 使用 `Text 1`、`Text 2` 等标题分隔多篇文章。

如果当前目录找不到 `翻译.md`，skill 会询问你提供目录或文件路径。

## 推荐请求

```text
$correct-english-translation
读取当前目录的 翻译.md，解析我已经写完的 Text 1，生成或追加 翻译-复习.md 和 翻译-解析.md。
```

处理第二篇时：

```text
$correct-english-translation
我在 翻译.md 里追加了 Text 2，请只追加 Text 2 的复习和解析，不要改动 Text 1。
```

## 输出规则

当输入文件为 `翻译.md` 时，默认生成：

```text
翻译-复习.md
翻译-解析.md
```

如果文件已经存在：

- 默认追加新 Text。
- 不重写旧 Text 的文章总结、解析正文、锚点和复习条目。
- 可以更新 `翻译-解析.md` 顶部的全局总结。
- 只有你明确要求重新生成或修改旧 Text，才会改动旧内容。

## 复习表规则

复习表第一列使用最小错误单位作为链接文本，不把整句放进第一列。单词错误放单词，词组或固定搭配错误放词组本身；影响阅读的逻辑或结构问题放核心触发词、连接结构或关键短语。

不要把专有名词放进复习表，例如人名、书名、机构名、地点名、期刊名。意思基本接近的表达也不放进复习表，例如“处在濒临灭绝的风险中”和“面临灭绝风险”、“关键”和“至关重要的”。

复习表排序：

1. 没翻译出来的单词
2. 翻译错误的单词
3. 词组和固定搭配
4. 严重影响阅读的问题，按对阅读理解的影响从重到轻排列
5. 无法拆成单词、词组或固定搭配的句子、从句、长结构错误

如果句子级错误可以拆成单词、词组或固定搭配，就拆成最小错误单位，不把整句放进表格。只有无法拆成单词、词组或固定搭配的句子结构问题，才放在分隔行之后。

```markdown
| 错误词或词组 | 正确理解 | 我的理解 |
| --- | --- | --- |
| [`find`](翻译-解析.md#③%20if%20they%20find%20their%20habitat%20too%20comfortable) | 觉得 | 漏译 |
| [`too comfortable`](翻译-解析.md#③%20too%20comfortable) | 生活过于安逸 | 太舒服了 |
| ---句子/结构类错误--- | --- | --- |
| [`putting them on the list of vulnerable`](翻译-解析.md#④%20putting%20them%20on%20the%20list%20of%20vulnerable) | 使它们被列入“易危”物种名单 | 结构关系误判 |
| ------------------------------------------------------------- | --------------------------- | -------------------- |
```

## 解析页规则

解析页按 Text 和段/句组织：

```markdown
## Text 1 原文与解析

### E1-3 · 第 3 段
```

英文原句中的错误位置使用可点击高亮：

```markdown
[<mark>find</mark>](#③%20if%20they%20find%20their%20habitat%20too%20comfortable)
```

详细解析标题使用 Markdown 标题，不写 HTML `a` 标签：

```markdown
#### ③ if they find their habitat too comfortable

- **错误对象：** `find`
- **正确理解：** 觉得 / 发现
- **我的理解：** 漏译
- **解析：** ...
```

链接 hash 中的空格写成 `%20`，不要带 Markdown 反引号。

## 总结格式

全局总结和每篇 Text 总结使用加粗标签块，不使用表格，也不把每个维度写成标题。总结和正文分段之间用 `---` 分隔：

```markdown
## Text 1 总结与强化方向

总体：...

**词汇与熟词僻义**
表现：...
建议：...

**评分：72/100**

---
```

每个段/句小节中，“我的译文”要用 `**加粗**` 标出错误译文片段；每篇 Text 最后使用 `## Text N 整段建议译文`，直接放整段建议译文。

## 校验

可使用官方 skill 校验脚本：

```bash
uv run --no-python-downloads --with pyyaml ~/.codex/skills/.system/skill-creator/scripts/quick_validate.py /path/to/correct-english-translation
```

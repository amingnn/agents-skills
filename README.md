# 个人 Agent Skill Pack

这个仓库是我的个人 `Agent Skill Pack`，用于在不同电脑之间同步 Codex/Agent 技能。

默认安装位置：

```bash
~/.agents/skills
```

仓库结构保持平铺：每个一级目录都是一个可被 agent 发现的 skill，目录内的 `SKILL.md` 是技能入口。

```text
~/.agents/skills/
  using-superpowers/
    SKILL.md
  brainstorming/
    SKILL.md
  writing-plans/
    SKILL.md
  analyze-cet-score/
    SKILL.md
```

这样 GitHub 上看起来是一个清晰的技能包，agent 也能稳定扫描 `~/.agents/skills/*/SKILL.md`。

## 安装

在新电脑上安装：

```bash
git clone https://github.com/amingnn/agents-skills.git ~/.agents/skills
cd ~/.agents/skills
./install.sh
```

如果已经有技能目录，先备份原目录，或指定其他目标目录：

```bash
AGENTS_SKILLS_DIR="$HOME/.agents/skills" SKILLS_REPO_URL="https://github.com/amingnn/agents-skills.git" ./install.sh
```

## 更新

在任意电脑上同步最新技能：

```bash
cd ~/.agents/skills
git pull --ff-only
```

也可以直接运行：

```bash
~/.agents/skills/install.sh
```

## 技能分组

### Superpowers 工作流

| Skill | 用途 |
|---|---|
| `using-superpowers` | 技能调用入口规则：开始任务时先判断并调用相关技能。 |
| `brainstorming` | 把模糊需求整理成设计和规格。 |
| `writing-plans` | 根据规格写出可执行的实施计划。 |
| `executing-plans` | 按计划分步骤执行实现工作。 |
| `subagent-driven-development` | 用子代理按任务实现、检查和迭代。 |
| `test-driven-development` | 用 TDD 方式实现功能或修复问题。 |
| `systematic-debugging` | 系统化定位 bug 根因。 |
| `verification-before-completion` | 完成前强制验证，避免未验证就声称完成。 |
| `requesting-code-review` | 完成开发后请求代码审查。 |
| `receiving-code-review` | 处理代码审查反馈。 |
| `dispatching-parallel-agents` | 把独立任务分派给并行代理。 |
| `using-git-worktrees` | 为功能开发创建隔离 worktree。 |
| `finishing-a-development-branch` | 完成分支后整理集成方式。 |

### 调研和网页读取

| Skill | 用途 |
|---|---|
| `agent-reach` | 联网调研、搜索和信息收集。 |
| `web-reader` | 读取网页内容并提取可用信息。 |
| `defuddle` | 用 Defuddle 抽取干净 Markdown 网页内容。 |

### GitHub 和工程协作

| Skill | 用途 |
|---|---|
| `gh-address-comments` | 处理 GitHub PR review comments。 |
| `gh-fix-ci` | 调查并修复 GitHub Actions / PR checks 失败。 |
| `security-best-practices` | 做语言和框架相关的安全最佳实践检查。 |

### 个人技能

| Skill | 用途 |
|---|---|
| `analyze-cet-score` | 使用 CET 官方常模百分位表分析四级/六级成绩并生成报告。 |
| `correct-english-translation` | 修正英语阅读文章中文翻译初稿，适合 CET4 学习笔记。 |
| `sync-memory` | 在本机不同 Codex/ChatGPT 账号之间同步本地开发记忆。 |
| `caveman` | 使用极简压缩表达模式，减少对话 token 消耗。 |

### Obsidian 和知识管理

| Skill | 用途 |
|---|---|
| `obsidian-cli` | 使用 Obsidian CLI 读写和搜索笔记。 |
| `obsidian-markdown` | 创建和编辑 Obsidian Flavored Markdown。 |
| `obsidian-bases` | 创建和编辑 Obsidian Bases 文件。 |
| `json-canvas` | 创建和编辑 JSON Canvas 文件。 |

### 设计、图像和写作

| Skill | 用途 |
|---|---|
| `figma` | 读取 Figma 设计并辅助设计到代码转换。 |
| `imagegen` | 使用图像 API 生成或编辑图片。 |
| `writing-skills` | 编写、改进和验证新的 skills。 |

## 维护规则

- 新增或修改技能后，在这个仓库提交并推送到 GitHub。
- 不提交运行输出、缓存、`.DS_Store`、系统内置技能缓存。
- 技能脚本需要 Python 时使用 `uv run`，不要安装单独的 Python 环境。
- 目录保持平铺，避免把多个技能塞进一个父目录后影响 agent 扫描。

## 本地忽略内容

这些内容保留在本机，不进入仓库：

```text
.system/
codex-primary-runtime/
.repo-backups/
**/output/
**/__pycache__/
.DS_Store
```

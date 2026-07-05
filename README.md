# 个人 Agent Skill Pack

这个仓库是我的个人 `Agent Skill Pack`，用于在不同电脑之间同步 Codex/Agent 技能。

默认安装位置：

```bash
~/.agents/skills
```

## Skills

```text
Agent Skills
├── Superpowers Workflow
│   ├── using-superpowers
│   ├── brainstorming
│   ├── writing-plans
│   ├── executing-plans
│   ├── subagent-driven-development
│   ├── test-driven-development
│   ├── systematic-debugging
│   ├── verification-before-completion
│   ├── requesting-code-review
│   ├── receiving-code-review
│   ├── dispatching-parallel-agents
│   ├── using-git-worktrees
│   └── finishing-a-development-branch
├── Research & Web
│   ├── agent-reach
│   ├── web-reader
│   └── defuddle
├── GitHub & Review
│   ├── gh-address-comments
│   ├── gh-fix-ci
│   └── security-best-practices
├── Personal Skills
│   ├── analyze-cet-score
│   ├── correct-english-translation
│   ├── sync-memory
│   └── caveman
└── Obsidian / Docs / Utilities
    ├── obsidian-cli
    ├── obsidian-markdown
    ├── obsidian-bases
    ├── json-canvas
    ├── figma
    ├── imagegen
    └── writing-skills
```

实际仓库目录保持平铺：每个一级目录都是一个可被 agent 发现的 skill，目录内的 `SKILL.md` 是技能入口。

```text
~/.agents/skills/<skill-name>/SKILL.md
```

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

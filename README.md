# Agent Skills

这个仓库用于同步个人 Codex/Agent 技能，默认安装位置是：

```bash
~/.agents/skills
```

## 安装到新电脑

推荐直接把 GitHub 仓库克隆到标准位置：

```bash
git clone https://github.com/amingnn/agents-skills.git ~/.agents/skills
cd ~/.agents/skills
./install.sh
```

如果已经有技能目录，先备份原目录，或指定其他目标：

```bash
AGENTS_SKILLS_DIR="$HOME/.agents/skills" SKILLS_REPO_URL="https://github.com/amingnn/agents-skills.git" ./install.sh
```

## 更新技能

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

- 新增或修改技能后提交到这个仓库，再推送到 GitHub。
- 不提交运行输出、缓存、`.DS_Store`、系统内置技能缓存。
- 技能脚本需要 Python 时使用 `uv run`，不要安装单独的 Python 环境。

## 当前内容

仓库追踪 `~/.agents/skills` 下的非隐藏个人技能目录。`analyze-cet-score` 已从 `~/project/skills` 迁入。

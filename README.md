# 个人 Agent Skill Pack

这个仓库是我的个人 `Agent Skill Pack`，用于在不同电脑之间同步 Codex/Agent 技能。

默认安装位置：

```bash
~/.agents/skills
```

## Skills

当前启用的技能来自 [Matt Pocock 的 skills 仓库](https://github.com/mattpocock/skills/tree/558baad362af1352fb24c7998d758ba15ed8d581)，保留[原作者的 MIT 许可证](LICENSE.mattpocock)。

| 技能 | 用途 |
| --- | --- |
| [grill-with-docs](grill-with-docs/SKILL.md) | 澄清需求，维护术语表和架构决策记录 |
| [to-spec](to-spec/SKILL.md) | 将讨论整理为规格说明，发布到项目指定的任务跟踪系统 |
| [diagnosing-bugs](diagnosing-bugs/SKILL.md) | 复现并定位缺陷，验证修复 |
| [improve-codebase-architecture](improve-codebase-architecture/SKILL.md) | 分析项目架构，生成改进报告 |
| [retro](retro/SKILL.md) | 复盘开发过程，改进协作和工具配置 |

上述技能还会调用 [grilling](grilling/SKILL.md)、[domain-modeling](domain-modeling/SKILL.md)、[codebase-design](codebase-design/SKILL.md) 和 [writing-for-agents](writing-for-agents/SKILL.md)。

低频或阶段性使用的个人技能保存在 `.archive/` 中；由于它是隐藏目录，agent 默认不会扫描加载，可保留在仓库中同步且不占用上下文。

```text
Agent Skills
└── .archive/
    ├── analyze-cet-score
    └── correct-english-translation
```

启用的技能放在仓库根目录并保持平铺，目录内的 `SKILL.md` 是技能入口：

```text
~/.agents/skills/<skill-name>/SKILL.md
```

启用或归档技能：

```bash
cd ~/.agents/skills

# 启用
mv .archive/<skill-name> .

# 归档
mv <skill-name> .archive/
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

# ruan-ui-review

**v1.1.0** · 只读复核功能边界已确定的存量前端。

核心原则是“语义收束”。以用户任务为单位合并重复表达，让系统承担已经可以确定的执行细节，保留仍需用户决定的时机、对象、参数、授权和后果。结果以减少理解、决定、操作、导航、记忆和查找负担衡量，不以少几个按钮衡量。

## 何时使用

用户主动调用 `$ruan-ui-review` 后，可复核 Web、桌面或移动端已有前端的单个视图、完整任务、模块或整个前端。允许提出局部优化、跨页重组或整体重新组织，但必须保持既有业务能力、权限、业务规则和数据含义。

它不用于从零做页面、单纯视觉美化、普通代码审查或直接修复。复核业务项目时保持只读，最终交付可编辑的迭代需求，或明确说明零改动、待定或证据不足。

## 安装

正式成品位于 `install/ruan-ui-review/`。在仓库根目录运行。

```bash
python3 install/install.py
python3 install/install.py --check
```

默认安装到 `${CODEX_HOME:-$HOME/.codex}/skills/ruan-ui-review/`。也可以指定其他 Skills 父目录。

```bash
python3 install/install.py --skills-dir "$HOME/.agents/skills"
python3 install/install.py --skills-dir "$HOME/.agents/skills" --check
```

也可以直接复制 `install/ruan-ui-review/` 整个目录到支持本地 Skill 的宿主 Skills 目录。

## 调用示例

```text
$ruan-ui-review 看一下现在这个项目，重点复核订单录入到提交这条任务。只看移动端，保留首页品牌区。找出重复操作和可以重组的视图，生成可编辑的迭代需求。
```

只想口头看时可以明确说不落盘。

```text
$ruan-ui-review 只看这张截图和相关源码，先口头说，不写文件。
```

## 产物与交接

有明确改动时默认生成一份 `ui-review.md`，每条需求把现状证据、目标交互、消除项、保留项、收益与代价、验收放在一起，并使用稳定的 `UI-xxx` 编号。待定项不会混入实施项。零发现时默认不制造空需求包。

输出优先使用用户指定位置。未指定时选择与业务仓和下游 `AI dev docs` 资料仓隔离的位置。业务项目本身只读，除非用户明确指定把需求文档写进业务仓。

本 Skill 不自动调用下游。用户审阅并决定交付后，可以把最终需求交给 `$ruan-dev-skills`。`ruan-dev-skills` 负责资料归档和开发计划。`ruan-ui-review` 不启动归档、步骤编排或开发接力。

本机的 `$ruan-requirement-discovery` 只作为开发时的方法参考。`ruan-ui-review` 不要求用户重新进行一轮需求发现，也不初始化反馈池、需求台账或业务版本。

## 仓库结构

| 路径 | 用途 |
| --- | --- |
| `design/` | 两份正式设计与版本页 |
| `src/ruan-ui-review/` | 唯一开发源码 |
| `src/tests/` | 构建、安装和分发的确定性测试 |
| `evals/` | 行为评测定义 |
| `install/` | 正式可安装成品与安装器 |
| `reports/` | 版本验收记录 |
| `AGENTS.md` | AI 维护规范 |

## 本地验证

```bash
python3 -B src/build_release.py --build
python3 -B src/build_release.py --verify
python3 -B -m unittest discover -s src/tests -v
```

结构验证使用本机 `skill-creator` 的 `quick_validate.py`。行为评测、真实项目试用和与 `ruan-dev-skills` 的兼容性结论记录在 `reports/1.1.0.md`。v1.1.0 额外修复了消除项必须有现状证据、交接源不得包含资料仓及来源保留名、不可用资料仓路径的处理，以及需求短例不足的问题。

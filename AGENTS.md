# ruan-ui-review 维护约定

本仓库只维护一个 Skill。开发前先检查 Git 状态、目标版本设计、开发源和正式成品，避免依赖会话记忆判断仓库状态。

## 目录职责

- `design/` 保留正式设计依据。`design/versions/<MAJOR.MINOR.PATCH>.md` 用 frontmatter 记录 `version` 与 `status`。
- `src/ruan-ui-review/` 是唯一运行源码。入口保存触发、只读边界、任务级取证、双向审查、零改动、交付条件与自检。细节放直接链接的 `references/`。
- `src/tests/` 只放可重复的机械测试，不把行为评测伪装成单元测试。
- `evals/` 保存脱敏、可复用的行为评测定义和夹具说明。
- `install/ruan-ui-review/` 与 `install/.release.json` 由构建从 `src/` 生成，不直接编辑。
- `reports/` 保存版本验收记录。原始对话、临时项目、运行日志、个人路径和凭据不得提交。

## 版本与发布

最高 `approved` 的 `design/versions/*.md` 是当前目标版本。正式成品版本来自 `install/.release.json`。入口 `metadata.version`、版本页和成品清单必须一致。

标准顺序。

1. 读取目标版本和两份正式设计。
2. 在 `src/ruan-ui-review/` 实现。
3. 运行本机 `skill-creator` 的 `quick_validate.py`。
4. 运行确定性测试、行为评测、实际项目试用和下游兼容性验证。结构校验不能替代行为验收。
5. 验收通过后从 `src/` 构建 `install/`，再验证安装包。
6. 检查报告、README、Git 差异和公开仓内容后再提交、打标签和推送。

不得为了让测试通过而修改同级仓库、已安装上下游 Skill、真实业务项目或用户资料仓。

## 构建与安装

```bash
python3 -B src/build_release.py --build
python3 -B src/build_release.py --verify
python3 -B -m unittest discover -s src/tests -v
python3 install/install.py --check
```

默认校验器是 `${CODEX_HOME:-$HOME/.codex}/skills/.system/skill-creator/scripts/quick_validate.py`。可通过 `--validator` 指定其他实际存在的校验器。

## Git 与公开仓安全

- 保留用户已有改动，不重写历史，不 force push。
- `.env`、令牌、私钥、个人路径、原始聊天记录、临时评测项目和运行产物不得提交。
- 推送前检查 `git status`、`git diff --cached` 和 `git ls-files`。
- 正式标签使用 `v<版本>`。不要覆盖既有标签。
- `ai回复.md` 只用于本地追溯设计背景，明确忽略，不进入公开仓。

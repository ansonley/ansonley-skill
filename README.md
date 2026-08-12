# ansonley-skill

面向真实工作流的开源 Agent Skills 集合。所有可分发 Skill 都放在标准 `skills/` 目录下，可由主流 Agent Skill 安装器发现。

Open-source Agent Skills built for real workflows and distributed from the standard `skills/` container.

## Skills

| Skill | 用途 | 状态 |
|---|---|---|
| [`ansonley-job-hunter`](skills/ansonley-job-hunter/) | BOSS 直聘首次配置、职位策略、可选补充消息、批量熔断、偏好校对、零沟通模拟和可选飞书上报 | Alpha |

`Alpha` 表示本地状态合同、匿名化回归和空环境初始化已经验证，但 BOSS 页面、风控、第三方浏览器和飞书结构仍需在用户环境中运行时确认。

## 安装

推荐使用 Vercel Labs 的通用 [`skills`](https://github.com/vercel-labs/skills) CLI。它会识别当前 Agent，并把 Skill 安装到对应的项目目录。仓库发布包含下列目录调整后，使用：

```bash
npx skills add ansonley/ansonley-skill --skill ansonley-job-hunter
```

常用选项：

```bash
# 安装到用户级目录，供所有项目使用
npx skills add ansonley/ansonley-skill --skill ansonley-job-hunter --global

# 明确安装给 Codex
npx skills add ansonley/ansonley-skill --skill ansonley-job-hunter --agent codex

# 只查看仓库中可安装的 Skills
npx skills add ansonley/ansonley-skill --list
```

安装后开启一个新任务或重启宿主，让它重新发现 Skill。项目级安装时，Agent 任务的工作目录必须位于安装目录的项目范围内。

更新通过同一个 CLI 完成：

```bash
npx skills update ansonley-job-hunter
```

### Git 备用安装

没有 Node.js，或需要审计、固定和手动复制某个版本时，可以使用 Git：

```bash
git clone https://github.com/ansonley/ansonley-skill.git
cd ansonley-skill
mkdir -p "${CODEX_HOME:-$HOME/.codex}/skills"
cp -R skills/ansonley-job-hunter "${CODEX_HOME:-$HOME/.codex}/skills/"
```

如果目标目录已存在，先检查本地修改和运行数据，不要直接覆盖。要固定版本，先 checkout 发布 tag 或 commit，再复制 Skill 目录。

## 开始使用

对 Agent 说：

> 使用 ansonley-job-hunter 帮我完成首次配置。

Skill 会在当前工作目录创建独立的 `ansonley-job-hunter-workspace/`，读取用户明确提供的简历或信息，按可见进度完成配置，并在任何真实沟通前取得单独授权。

最小前置条件：

- 支持本地 Skills 和文件读写的 Agent；
- Python 3.10 或更高版本；随 Skill 提供的 Python 脚本只使用标准库；
- 一个可写项目目录；
- 真实 BOSS 流程还需要通过能力探针的可见浏览器，以及用户本人完成登录、验证码和异常验证。

Ego Lite 是当前首选浏览器，也可以在能力验证后使用 Codex 应用内浏览器、Codex Chrome Control、Computer Use 或 WorkBuddy `agent-browser`。没有可用浏览器时仍可选择只处理用户提供 JD 的离线模拟。飞书、Node.js 和 npm 都不是 Skill 运行时的强制依赖；Node.js 只用于推荐的安装方式。

## 安全边界

- 不收集或保存 BOSS 密码、Cookie、浏览器 profile、验证码或 token。
- 登录、验证码、软件安装、真实沟通、飞书写入和其他外部副作用都需要用户明确授权。
- 默认招呼与补充消息分别记录；补充消息没有在正确会话中得到发送后证据时，只能记为部分成功并立即停止批量。
- 运行数据只写入调用方工作目录，不写回已安装 Skill。
- 模拟只允许读取和本地产物，禁止点击沟通、发送消息或写飞书。

## 验证

仓库内所有测试只使用合成数据和临时目录：

```bash
python3 scripts/test_all.py
python3 scripts/test_all.py --isolated
```

- 默认模式运行每个 Skill 的结构校验、隐私扫描和合成回归。
- `--isolated` 额外从临时 Skill 安装副本、空 HOME、最小 PATH 和空应用探测根验证首次初始化。
- 测试不登录 BOSS、不发送消息、不写飞书、不安装 Ego Lite，也不读取浏览器 Cookie、profile 或用户简历。

GUI 软件从未安装到首次可用的完整测试，必须在可回滚的干净 macOS 虚拟机或备用 Mac 中进行；临时 HOME 无法隐藏系统 `/Applications`。

## 贡献

提交问题或 PR 前请先阅读 [`CONTRIBUTING.md`](CONTRIBUTING.md)。新增 Skill 必须位于 `skills/<skill-name>/`，包含有效 `SKILL.md`、必要的通用模板、合成测试和明确的外部写入授权边界。

不要在 Issue、PR、测试 fixture 或日志中上传简历、姓名、电话、邮箱、私有链接、Cookie、token、飞书标识或真实投递记录。安全问题请按 [`SECURITY.md`](SECURITY.md) 私下报告。

## 第三方与责任边界

本仓库与 BOSS 直聘、Ego Lite、飞书/Lark、Codex、Claude 或 WorkBuddy 没有隶属或官方背书关系。平台名称和商标归各自权利人所有。

MIT License 只覆盖本仓库原创的软件与文档，不重新分发或授权第三方应用、安装器、网站内容、账号数据或平台服务。使用者应遵守所在地法律、目标平台规则和账号授权范围；真实消息发送、账号登录、软件安装和外部数据写入必须由使用者明确授权。

## License

[MIT](LICENSE) © 2026 Ansonley

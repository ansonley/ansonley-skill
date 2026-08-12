# ansonley-skill

面向真实工作流的开源 Agent Skills 集合。每个一级目录都是可以独立安装、配置和测试的 Skill。

Open-source Agent Skills built for real workflows. Each first-level directory is independently installable and testable.

## Skills

| Skill | 用途 | 状态 |
|---|---|---|
| [`ansonley-job-hunter`](ansonley-job-hunter/) | BOSS 直聘首次配置、职位策略、可选补充消息、批量熔断、偏好校对、零沟通模拟和可选飞书上报 | Alpha |

`Alpha` 表示本地状态合同、匿名化回归和空环境初始化已经验证，但 BOSS 页面、风控、第三方浏览器和飞书结构仍需在用户环境中运行时确认。

## 安装单个 Skill

先克隆仓库：

```bash
git clone https://github.com/ansonley/ansonley-skill.git
cd ansonley-skill
```

再把需要的一级目录复制到 Agent 宿主支持的 Skills 目录。以 Codex 为例：

```bash
mkdir -p "${CODEX_HOME:-$HOME/.codex}/skills"
cp -R ansonley-job-hunter "${CODEX_HOME:-$HOME/.codex}/skills/"
```

如果目标目录已经存在，先检查本地运行数据和自定义改动，不要直接覆盖。Claude Code、WorkBuddy 或其他 Agent 使用各自文档规定的 Skills 目录。安装后通常需要开启一个新任务或重启宿主，让它重新发现 Skill。

然后对 Agent 说：

> 使用 ansonley-job-hunter 帮我完成首次配置。

完整的首次运行、Ego Lite 安装、浏览器降级和安全边界见 [`ansonley-job-hunter/README.md`](ansonley-job-hunter/README.md)。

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

提交问题或 PR 前请先阅读 [`CONTRIBUTING.md`](CONTRIBUTING.md)。新增 Skill 必须是一级目录，包含有效 `SKILL.md`、通用模板、合成测试和明确的外部写入授权边界。

不要在 Issue、PR、测试 fixture 或日志中上传简历、姓名、电话、邮箱、私有链接、Cookie、token、飞书标识或真实投递记录。安全问题请按 [`SECURITY.md`](SECURITY.md) 私下报告。

## 第三方与责任边界

本仓库与 BOSS 直聘、Ego Lite、飞书/Lark、Codex、Claude 或 WorkBuddy 没有隶属或官方背书关系。平台名称和商标归各自权利人所有。

MIT License 只覆盖本仓库原创的软件与文档，不重新分发或授权第三方应用、安装器、网站内容、账号数据或平台服务。使用者应遵守所在地法律、目标平台规则和账号授权范围；真实消息发送、账号登录、软件安装和外部数据写入必须由使用者明确授权。

## License

[MIT](LICENSE) © 2026 Ansonley

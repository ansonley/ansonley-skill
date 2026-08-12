# Contributing

感谢你改进这些 Agent Skills。这个仓库优先接受可复现、隐私安全、能在空环境中初始化的贡献。

## 开始之前

1. 对较大的新流程先开 Issue，说明用户目标、外部依赖、写入副作用和可验证完成标准。
2. 不要提交任何真实用户或账号数据。复现问题时使用最小合成 fixture。
3. 不要把某次成功使用的选择器、坐标、API 字段或平台文案写成永久事实；说明观察时间和失效处理。

## 新增 Skill

每个 Skill 使用标准 `skills/<skill-name>/` 目录：

```text
skills/
└── skill-name/
    ├── SKILL.md
    ├── agents/
    ├── assets/
    ├── references/
    ├── scripts/
    └── tests/
```

只有实际需要的目录才应创建。安装、贡献和版本说明写在仓库根目录，不要在 Skill 目录中增加 `README.md`、安装指南或 changelog。`SKILL.md` 的 YAML frontmatter 只包含：

```yaml
---
name: skill-name
description: What the Skill does and when an Agent should use it.
---
```

Skill 名称使用小写字母、数字和连字符，目录名必须与 `name` 一致。用户数据写入调用方工作目录，不写回 Skill 安装目录。

## 安全与隐私要求

- fixture 只能使用合成姓名、`example.com` URL 和无效标识。
- 不提交绝对用户目录、Cookie、token、OTP、密码、浏览器 profile、简历、投递记录或飞书资源 ID。
- 安装软件、登录账号、发送消息、创建远端资源、写第三方系统或产生费用之前必须获得用户明确授权。
- 模拟模式不得执行外部写入；失败时不得把未知或部分成功上报为完整成功。
- 对批量外部操作提供停止条件、准确恢复点和可审查的本地状态。

## 测试

提交前运行：

```bash
python3 scripts/test_all.py --isolated
```

如果修改了某个 Skill，还要运行其 `SKILL.md` 或 `references/testing.md` 中列出的定点测试。真实第三方环境无法自动验证时，在 PR 中写明未验证边界和人工验收步骤。

## Pull request

PR 应保持单一目的，并说明：

- 用户问题与改动结果；
- 外部副作用和授权边界是否变化；
- 执行过的测试；
- 尚未进行的真实环境验收；
- 是否新增依赖、配置字段或迁移要求。

提交即表示你同意按本仓库 MIT License 发布自己的贡献。

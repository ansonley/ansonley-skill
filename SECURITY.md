# Security Policy

## Supported versions

安全修复只保证合入当前 `main`。使用者应更新到最新提交并重新运行对应 Skill 的初始化与能力探针。

## Reporting a vulnerability

请使用 GitHub 仓库的 **Security → Report a vulnerability** 私下提交，不要创建公开 Issue。报告请包含：

- 受影响的 Skill、文件和版本/commit；
- 可复现步骤和最小合成输入；
- 是否涉及凭据泄露、未经授权的外部写入、错误成功上报或批量熔断失效；
- 建议的缓解措施（如有）。

不要在报告中附带真实密码、Cookie、token、简历、私有 URL 或第三方账号数据。必要时用不可用的合成值替代。

维护者会先确认收到报告，再评估影响和修复范围。修复公开前，请避免披露可直接利用的细节。

## Scope

本仓库安全范围包括 Skill 指令、随附脚本、模板、隐私边界和外部写入保护。BOSS、Ego Lite、飞书/Lark、Agent 宿主或其他第三方产品本身的问题应同时按其官方安全渠道报告。

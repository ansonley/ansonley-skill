# ansonley-job-hunter

`ansonley-job-hunter` 是一个面向 BOSS 直聘求职流程的开放 Skill。它负责首次配置、职位筛选、打招呼消息设置、可选飞书看板、用户触发的偏好校对，以及策略调整后的零沟通模拟。

它不会内置任何候选人的姓名、简历、作品链接、投递记录或账号信息。所有运行数据默认写入调用目录下的 `ansonley-job-hunter-workspace/`。

## 开始使用

把整个 `ansonley-job-hunter` 目录安装到 Agent 系统支持的 Skills 目录，然后对 Agent 说：

> 使用 ansonley-job-hunter 帮我完成首次配置。

Agent 会在当前工作目录初始化运行空间：

```bash
python3 <skill-root>/scripts/init_workspace.py
```

如果宿主系统指定了项目目录、沙箱目录或产物目录，Skill 会优先遵循宿主要求。也可以显式传入：

```bash
python3 <skill-root>/scripts/init_workspace.py --root <workspace>
```

首次配置会依次完成：

1. 检查可写运行目录和浏览器能力。
2. 读取简历，或通过问答建立候选人画像和搜索策略。
3. 询问 BOSS 默认打招呼消息是否已经编辑。
4. 询问是否需要在默认消息之后补发文字、作品链接或其他信息。
5. 按需协助设置不同岗位类型的补充消息；这不是必填项。
6. 选择本地记录加对话汇报，或可选接入飞书 Base。
7. 用零沟通模拟验证策略；只有用户逐条评价并批准后，策略才能进入真实运行。

## 最小前置条件

- 一个支持本地 Skills 和文件读写的 Agent；
- Python 3.10 或更高版本；所有随 Skill 提供的 Python 脚本只使用标准库，不需要 `pip install`；
- 一个可写的普通项目目录；
- 真实 BOSS 流程还需要一个通过能力探针的浏览器后端和用户本人完成的 BOSS 登录；
- 飞书、Node、npm、`agent-browser` 都不是核心初始化的强制依赖，只在用户选择对应功能时需要。

先运行无副作用检查：

```bash
python3 <skill-root>/scripts/check_prerequisites.py
```

它只报告 Python、平台、Ego Lite 官方安装脚本所需系统命令和可选浏览器候选，不安装软件，也不读取 Cookie、浏览器 profile 或凭据。

## 推荐浏览器：Ego Lite

Ego Lite 是当前首选路径。它为 Agent 提供独立任务空间，能够复用用户的登录状态，同时支持语义读取、真实点击、页面脚本、截图和用户接管。它目前只支持 macOS，包括 Intel 与 Apple Silicon。

### 方法一：从官网安装

1. 打开 [Ego Lite 官方下载页](https://lite.ego.app/download)。
2. 下载页通常会自动选择 Apple Silicon 或 Intel 版本；选错时可手动切换。
3. 安装并首次启动 Ego Lite。
4. 在首次引导中决定是否导入 Chrome 数据。导入内容可能包含 Cookie、登录会话、保存的密码、扩展和个人资料，必须由用户本人决定，Agent 不应代替用户默认同意。
5. 完成 GUI 引导。引导通常会把 `ego-browser` 注册到 `~/.local/bin`。

验证命令：

```bash
command -v ego-browser
ego-browser nodejs <<'EOF'
cliLog('ego-browser ready')
EOF
```

如果第一条命令找不到程序，可在当前终端临时补充 PATH：

```bash
export PATH="$HOME/.local/bin:$PATH"
command -v ego-browser
```

### 方法二：让 Agent 调用 Ego Lite 官方安装助手

部分 Agent 环境会随 `ego-browser` Skill 提供官方 `scripts/install.sh`。用户明确要求安装后，Agent 可以运行该 Skill 自带的安装脚本。脚本会按 CPU 架构下载官方 DMG，安装到系统或用户的 Applications 目录，处理 macOS quarantine 属性并启动应用。

安装软件、替换旧版本和导入浏览器数据都可能改变本机状态。Agent 必须先说明具体动作并取得用户授权；不要从非官方镜像下载，也不要把 Ego Lite 二进制复制进本 Skill。

## 自动探测与配置

本 Skill 不把“机器上装了 Chrome”误判成“Agent 能控制 Chrome”。配置分两层完成：

1. 本地脚本探测 Ego Lite、Chrome、WorkBuddy 和 `agent-browser` 是否存在。
2. 宿主 Agent 用自己的浏览器工具运行一次合成能力测试，再把实际通过项写入配置。

先运行只读探测：

```bash
python3 <skill-root>/scripts/detect_browser_backends.py
```

自动选择本机已就绪的首选候选，并写入运行配置：

```bash
python3 <skill-root>/scripts/configure_browser_backend.py \
  --config <workspace>/config/config.json \
  --backend auto \
  --verification-scope installed \
  --apply
```

这一步只会把后端记为 `candidate` 或 `host_probe_required`，不会直接开放真实投递。Agent 还必须验证导航、页面读取、输入、真实点击、对话框、用户接管和 BOSS 登录态。全部通过后，才可用 `authenticated` 范围登记为 `ready`：

```bash
python3 <skill-root>/scripts/configure_browser_backend.py \
  --config <workspace>/config/config.json \
  --backend <backend> \
  --verification-scope authenticated \
  --pass all \
  --apply
```

`--pass all` 只能在 Agent 实际完成全部能力探针后使用，不能根据文档或程序存在状态直接填写。配置文件只保存能力结果和说明，不保存 Cookie、密码、验证码或浏览器认证文件。

## 没有 Ego Lite 时的降级方案

有降级方案，但不是所有方案都与 Ego Lite 等价。

| 后端 | 登录方式 | 能否用于真实 BOSS 流程 | 主要限制 |
|---|---|---|---|
| Codex 应用内浏览器 | 用户在应用内浏览器中手动登录 | 可以，完成能力探针后 | 使用独立浏览器状态，不复用现有 Chrome 登录 |
| Codex Chrome 扩展 | 连接用户现有 Chrome 登录态 | 可以，完成能力探针后 | 不隔离于日常 Chrome；必须使用专用测试标签组并及时清理 |
| Computer Use 控制 Chrome | 用户在 Chrome 中手动登录 | 受限可用，作为末级兜底 | 会看到当前窗口与标签标题；没有稳定 DOM/CDP，速度慢且更易受页面变化影响 |
| WorkBuddy `agent-browser` | 在可见独立 Chromium 中手动登录，或使用安全的专用 profile | 条件可用，必须在用户机器上重新测试 | 通常不自动继承日常 Chrome 登录；不要把预览面板当成自动化工具 |
| 离线模拟 | 用户提供 JD 或职位导出 | 不能实时搜索或沟通 | 仍可完成策略筛选、完整 JD 汇总、用户评价和偏好迭代 |

### Codex 应用内浏览器

Codex 应用内浏览器有自己的持久浏览器状态。首次访问 BOSS 时，Agent 应把浏览器显示给用户，由用户本人完成登录、短信、二维码、验证码或异常验证；用户确认后再继续。它不会读取用户的 Chrome profile。官方说明见 [ChatGPT 桌面应用内置浏览器](https://help.openai.com/en/articles/20001277-using-the-built-in-browser-in-the-chatgpt-desktop-app)。

### Codex Chrome 扩展

当流程必须使用用户现有的 Chrome 登录态时，这是最接近 Ego Lite 的 Codex 降级路径。在 Codex 设置的 Computer use 页面安装或启用 Chrome 扩展，然后让 Agent 新建专用标签组，不要接管无关标签页。登录或验证码仍由用户完成。

如果原生浏览器对话框让扩展操作超时，Agent 应停止重复点击，改用专门的对话框处理接口、Computer Use，或把当前标签交还用户。

### Computer Use 控制 Chrome

可以。2026-08-11 的隔离测试中，Computer Use 已完成新建标签页、导航、读取可访问性树、输入、点击和确认原生对话框。它能够使用当前 Chrome 的登录状态，但并不具备 Ego Lite 的独立任务空间和稳定 DOM/CDP 能力。

因此它只适合作为末级兜底：先由用户打开一个干净的专用 Chrome profile 或窗口并关闭无关私密标签，再把控制权交给 Agent；降低单轮职位数量，每次关键操作后重新读取页面状态。任何真实 `立即沟通`、补发消息或其他外部写入仍需遵循 Skill 的 live 授权闸门。

### WorkBuddy

WorkBuddy 的浏览器预览面板只能展示页面，不能单独承担投递自动化。真正的降级路径是 WorkBuddy 的 `agent-browser` Skill，它会使用 `vercel-labs/agent-browser` 和独立 Chromium。首次加载通常会安装 CLI 与 Chromium；也可以按其说明运行：

```bash
npm install -g agent-browser
agent-browser install
```

然后用 `--headed` 打开可见浏览器，让用户手动登录。当前上游也支持 session、persistent profile 和 Chrome profile 复用，详见 [vercel-labs/agent-browser](https://github.com/vercel-labs/agent-browser)。认证状态文件可能包含会话 token，不得写入 Skill 仓库、聊天或可同步目录。

本机测试时 `agent-browser` 命令未安装，因此这一条只有本地 WorkBuddy Skill 文档与上游能力核对，不能标记为本轮运行通过。开源用户首次使用时必须执行同一组合成能力测试。

## 本轮隔离测试结果

测试页面只包含合成输入，不访问 BOSS、Cookie、浏览历史、登录凭据或真实职位。Computer Use 在切换测试标签时曾短暂捕获当前可见 Chrome 窗口；该画面没有写入 Skill、报告或测试文件。这也证明 Computer Use 不是隐私隔离后端，真实使用前必须先准备干净窗口。

| 路径 | 导航/读取 | 输入/点击 | 原生对话框 | 结论 |
|---|---|---|---|---|
| Ego Lite | 通过 | 通过 | 点击触发后出现超时，需恢复或用户接管 | 主路径；live 前仍需 BOSS 登录态探针 |
| Codex 应用内浏览器 | 通过 | 通过 | 通过，测试页被正常确认 | 可用降级 |
| Codex Chrome 扩展 | 通过 | 通过 | 扩展处理超时；Computer Use 可恢复 | 可用降级，但建议保留 Computer Use 恢复路径 |
| Computer Use + Chrome | 通过 | 通过 | 通过 | 末级可用降级 |
| WorkBuddy `agent-browser` | 未运行 | 未运行 | 未运行 | 当前机器命令未安装，首次使用必须补测 |

这些结果证明控制面能力，不证明 BOSS 的登录风控、反自动化策略、页面结构或沟通按钮长期稳定。

## 无浏览器时继续工作

如果所有浏览器后端都不可用，可以明确选择离线模拟：

```bash
python3 <skill-root>/scripts/configure_browser_backend.py \
  --config <workspace>/config/config.json \
  --backend offline-simulation \
  --verification-scope none \
  --apply
```

用户提供完整 JD 或职位导出后，Skill 仍可完成岗位判断、误投校对、策略版本化、预投递汇总和逐条评价，但不会实时读取 BOSS，也不会发起沟通。

## 真实沟通的成功判定

BOSS 的默认打招呼消息与后续补充消息是两次不同的外部写入。只有用户配置了补充消息时，才执行当前实测链路：岗位页真实点击 `立即沟通`，确认默认打招呼已发送，通过弹窗内真正可点击的 `继续沟通` 进入消息页，在刚建立的会话中向 contenteditable 输入区写入补充消息，发送后再从消息区确认内容出现。本批第一个真正新建的会话必须作为完整链路探针；探针通过后才继续批量。

如果用户只使用 BOSS 默认打招呼，看到默认消息已发送的可见证据后就完成该职位。此时不点 `继续沟通`，不进入消息页，也不检查消息输入区。

页面 class 和布局可能继续变化，因此 Skill 只把当前观察到的 `greet-boss-pop`、`btn-sure`、`chat-input` 和 `btn-send` 作为定位线索。真实运行必须重新读取可见文案、控件角色和交互结果，不能照抄历史坐标。

每个职位分别记录：

- 默认打招呼是否有可见成功证据；
- 补充消息是否在正确会话中得到发送后回显；
- 整体结果是 `complete`、`partial`、`failed`、`skipped` 还是 `needs_review`；
- 是否进入补发修复队列。

如果用户配置了补充消息，只有补充消息得到回显验证才能记为 `complete`。默认打招呼已发、项目链接或其他补充消息未验证时必须记为 `partial`，不能算成完整成功。

## 批量异常会先停再报

浏览器执行器每处理完一个职位、打开下一个职位之前，都必须更新 `<workspace>/state/current-batch.json` 并运行：

```bash
python3 <skill-root>/scripts/evaluate_batch_guard.py \
  --input <workspace>/state/current-batch.json \
  --config <workspace>/config/config.json \
  --output <workspace>/state/batch-decision.json
```

- 返回码 `0`：可以继续。
- 返回码 `2`：熔断已触发，保留现有结果并停止。
- 返回码 `1`：事件或安全配置不合法，同样停止。

配置补充消息时，首个新会话探针只要没有完整通过，就立即停止。之后若打招呼确认、跳转、会话身份、消息输入区或发送回显等关键假设失效，也在一次重新观察/重试后立即停止；登录失效、验证码、风控提示和本地记录与页面不一致同样立即停止。普通可恢复错误连续达到默认 3 次，或至少出现 2 个异常且本批异常率达到 30%，也会停止。停止后报告成功、部分成功、失败、跳过、待人工处理和准确恢复点，不自动恢复任务。

如果补发链路经过修复，先用一个获授权职位跑完整状态机并验证，再恢复剩余批次。

## 飞书看板的量纲约定

飞书仍是可选输出；没有飞书时本地台账和对话结果不受影响。启用 Base 时：

- 投递、已读、有效回复、简历请求/接受都是非负整数；
- 打开率、回复率和投递率必须写 0–1 小数，例如 31.58% 写 `0.3158`，不能写 `31.58`；
- 分母为 0 时写 `null`；
- 每日和近 7 日汇总从明细重新计算，不累加旧汇总行；
- 明细优先按稳定本地记录键或已保存的飞书 `record_id` 更新，不能默认只按职位 URL 合并；
- 写入后按业务键读回，必须唯一命中且计数、比例与本地结果一致，否则停止同步并保留本地事实源。

可以先在本地构建待写字段：

```bash
python3 <skill-root>/scripts/build_lark_summary.py \
  --input <workspace>/state/lark-summary-input.json \
  --config <workspace>/config/config.json \
  --output <workspace>/state/lark-summary-payload.json
```

真实飞书写入由宿主的 Feishu/Lark 能力完成，本脚本不保存 token，也不会自行访问 Base。

## 从旧工作区升级

`init_workspace.py` 为了保护用户数据不会覆盖已有配置。升级已有工作区时，对照 `assets/config.template.json` 把包含 `requireSupplementFlowCanary` 的 `execution.batchGuard`、`outputs.feishu.recordIdentity` 和 `outputs.feishu.metrics` 合并到现有 `config/config.json`，并把 schemaVersion 更新为 `1.2`。缺少这些安全字段时，新的 live 配置校验会失败，而不是沿用没有熔断和量纲保护的旧配置。

## 如何在已有环境的电脑上测试首次运行

先运行脚本级隔离测试：

```bash
python3 <skill-root>/scripts/run_isolated_smoke.py \
  --output <isolated-smoke-report.json>
```

它会把 Skill 复制到临时假 HOME 的 `.codex/skills/`，使用空 HOME/XDG/TMPDIR、最小 PATH 和空的合成 Applications 目录，从复制品完成：

- 默认工作区首次创建和二次不覆盖；
- 空配置是否正确阻止 onboarding；
- Ego Lite、Chrome、WorkBuddy、Node、agent-browser 都不存在时的降级判断；
- 全部 Python 脚本编译与完整合成回归；
- 结构和隐私扫描。

默认结束后删除它自己创建的临时目录。排查失败时可以加 `--keep` 保留临时根目录；检查完成后再删除。这个测试不访问网络、不启动浏览器、不安装软件、不登录 BOSS，也不写飞书。

它仍然不是完整的“新电脑”测试。隔离级别应这样选择：

| 环境 | 能验证 | 不能验证 |
|---|---|---|
| 临时空 HOME | Skill 副本、初始化、脚本、缺依赖和离线降级 | Agent GUI 自动发现、Ego Lite 真安装 |
| 新 macOS 用户 | 全新 Agent 配置、用户目录、首次对话和 per-user onboarding | `/Applications` 中 Ego Lite 是否从未安装 |
| 干净 macOS VM 或备用 Mac | Ego Lite 下载、安装、GUI 引导、CLI 注册和 Agent 宿主首次配置 | BOSS 页面长期稳定性 |

要验收 Ego Lite 的完整安装链路，必须使用可回滚的干净 macOS 虚拟机或备用 Mac。官方安装脚本会下载 DMG，写入 `/Applications` 或 `~/Applications`、处理 quarantine 并启动应用；不要为了测试在当前电脑卸载或覆盖已经可用的 Ego Lite。详细步骤见 [`references/testing.md`](references/testing.md)。

## 安全边界

- 不在聊天、配置或日志中收集 BOSS 密码、短信码、Cookie、token 或认证状态文件。
- 登录、验证码、身份核验和异常账号提示必须由用户接管。
- 模拟流程禁止点击 `立即沟通`、`继续沟通`、发送文本、写投递台账或同步飞书。
- live 运行前必须展示策略版本、搜索范围、单轮上限、补充消息和结果去向，并取得本轮明确授权。
- 即使浏览器后端显示 `ready`，运行时仍要重新观察当前页面，不能复用历史坐标或选择器。
- 补充消息未验证时不得标记完整成功；关键流程假设变化时不得带错继续批量执行。
- 飞书比例字段只接收 0–1 小数，写入后必须按唯一业务键读回验证。

## 维护测试

```bash
python3 <skill-root>/scripts/self_test.py
python3 <skill-root>/scripts/privacy_scan.py <skill-root>
```

测试使用临时目录与合成职位，不连接真实 BOSS、飞书或简历。

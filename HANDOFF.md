# 项目交接

工程协作规则见 [AGENTS.md](AGENTS.md)。系统配置与前端 UX 修复已合并到 `codex/enterprise-review-ui`，运行方法见 [README.md](README.md)，验收证据见 [TEST_TODO.md](TEST_TODO.md)。

## 当前状态

- 登录、注册、会话恢复、退出及健康检查使用 FastAPI 和 PostgreSQL。注册开关由后端执行。
- 左侧一级菜单依序为「工作台」「我的任务」「新建任务」「核对工作台」。有配置管理权限的账号另可进入「系统配置」。工作台、任务列表和核对入口只读取当前账号的营业执照任务，区分加载、空态与失败重试。业务详情使用 `/tasks/:taskId/license`，原材料演示详情仍使用 `/tasks/:taskId/workbench`。
- 真实业务任务为单页营业执照，上传、OCR 队列、字段核对与正式结果使用 PostgreSQL。原有演示数据继续按账号存入 sessionStorage，样例 PDF 使用本地 PDF.js Worker。
- `/tasks/new` 先选业务类型，再选该业务配置的材料主体，上传单张 PNG，创建后进入 `/tasks/:taskId/license`。选项及上传上限从系统配置读取，选好主体与业务类型后开放上传。待核对项只提供接受和拒绝，拒绝后可回到该字段提交更正或补录。首次决定后选中下一待核对项，撤销和更正留在当前项。更正或补录须说明原因。直接拒绝或标记缺失读取当前设置，关闭原因开关后可一键保存。
- 营业执照核对页将全部字段总览置于当前字段前，桌面双栏等高，核对区可独立滚动。专注模式平滑收起或恢复应用侧栏和顶栏，支持减少动态效果；总览与详情采用同一套浅色状态底色，序号统一白底，悬停 500ms 显示状态说明。详情右侧用图标表示状态并显示项次，撤销和更正通过图标按钮操作。字段卡、决定和校验反馈切换使用短淡入淡出。普通桌面页面沿用手动侧栏偏好，核对详情默认折叠，移动抽屉在导航时收起。字段进度、任务状态和专注模式集中在上方独立卡片，返回链接右侧展示材料信息。放大原图采用卡片式弹窗。
- 系统配置覆盖注册、分层检查清单、PNG 上传上限、OCR 超时、OCR 方向校正和人工核对。清单包含业务类型、材料主体、材料类型、检查项和可选简介，保存在 PostgreSQL。配置中心将「检查清单」和「上传限制」独立分区。清单默认只读，图标可开启行内编辑、简介弹窗、排序或移除。简介最多 8000 字符。支持多分支展开、带影响提示的删除和逐次撤销。分类切换时内容淡入淡出，保存栏随面板高度平滑滑动。清单行支持轻微悬停放大，低宽度时分类移到内容上方。部署与授权见 [README.md](README.md#系统配置)。本机当前开发库已为指定账号授予配置权限，普通账号继续按权限过滤菜单。
- 系统配置、我的任务、新建任务和核对工作台使用同一套标题栏。我的任务保留标题栏中的创建入口。
- 工作标签移入顶栏主行，标签可横向滚动，管理菜单按钮固定在滚动区右侧。工作台四项统计采用紧凑横排卡片。
- 当前界面统一简体中文。全局面包屑、语言切换及色弱模式已移除。

- 第二轮走查加入 OCR 队列作业关联与等待超时。失败任务可重新入队，继续执行的任务返回 409。本机开发库已应用 `20261202_0004`，当前 API 在 8011，运行同版本 OCR worker，3006 经本地配置代理。本机 3006 和 8011 由当前 macOS 用户会话中的 `com.local.compliance-v3-ui`、`com.local.compliance-v3-api` 托管。
- 核对页在低视口优先显示当前字段、决策按钮和完成栏。总览可从顶部进度卡打开，原图默认完整适配，有滚动范围时给出提示。更正原因缺失会显示错误并聚焦原因框，已决定项保留状态并提供独立撤销。
- 运行和验收见 [README.md](README.md)、[历史走查及回复](docs/projectReviewFiles/历史走查及对应的回复.md) 和 [配置中心走查回复](docs/projectReviewFiles/回复%20-%2020261202-系统配置-配置与材料走查报告.md)。

## 现有 API

认证与用户接口使用 `{code,msg,data}`，客户端同时收到实际 HTTP 状态。注册成功是 HTTP 201、业务 `code=200`。

| 方法和路径 | 主要输入与结果 |
| --- | --- |
| `GET /api/v1/auth/config` | 公开读取 `data.registrationEnabled` |
| `POST /api/v1/auth/register` | JSON `displayName/email/password`，返回用户信息。重复邮箱 409，注册关闭 403 |
| `POST /api/v1/auth/login` | JSON `email/password`，返回 `data.accessToken` 并设置 refresh Cookie。凭据错误 401 |
| `POST /api/v1/auth/refresh` | 读取并轮换 refresh Cookie，返回新 access token。无效会话 401 |
| `POST /api/v1/auth/logout` | 撤销 refresh 会话、清 Cookie，允许重复调用，`data=null` |
| `GET /api/v1/user/info` | Bearer access token，返回 `id/displayName/email/canManageSystemConfiguration` |
| `GET /api/v1/system-configuration` | 管理员读取配置分类、字段、默认值、当前值及版本 |
| `PATCH /api/v1/system-configuration` | 管理员提交 `{revision,changes}`，值为 `null` 时移除该项覆盖。旧版本返回 409 |
| `GET /api/v1/license-tasks/creation-options` | 登录用户读取新建任务的业务、各业务可选主体和 PNG 上传上限 |
| `GET /health` | 响应数据含服务、数据库与版本。数据库不可用时 HTTP 503 |

营业执照 API 和配置见 [单页营业执照核对](docs/license-review.md)。

## 交接边界

- 退出撤销 refresh 会话。已签发的 access token 在到期前仍有效，默认 15 分钟（[D6](DECISIONS.md#认证与存储)）。
- 固定字段映射直接用 OCR 数据，无法可靠映射的字段交人工核对。已用公开单页样例联调实际 PaddleOCR，六组候选值和原始 JSONL 均入库，样例保留待人工核对。多页 PDF 识别与公司章程核对继续后置。
- [HANDOFF_CODE.md](HANDOFF_CODE.md) 维护当前代码入口，[DECISIONS.md](DECISIONS.md) 维护取舍及其演进。

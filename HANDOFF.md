# 项目交接

工程协作规则见 [AGENTS.md](AGENTS.md)。系统配置与前端 UX 修复已合并到 `codex/enterprise-review-ui`，运行方法见 [README.md](README.md)，验收证据见 [TEST_TODO.md](TEST_TODO.md)。

## 当前状态

- 登录、注册、会话恢复、退出及健康检查使用 FastAPI 和 PostgreSQL。注册开关由后端执行。
- 左侧一级菜单依序为「工作台」「我的任务」「新建任务」「核对工作台」。有配置管理权限的账号另可进入「系统配置」。工作台、任务列表和核对入口只读取当前账号的营业执照任务，区分加载、空态与失败重试。业务详情使用 `/tasks/:taskId/license`，原材料演示详情仍使用 `/tasks/:taskId/workbench`。
- 真实业务任务为单页营业执照，上传、OCR 队列、字段核对与正式结果使用 PostgreSQL。原有演示数据继续按账号存入 sessionStorage，样例 PDF 使用本地 PDF.js Worker。
- `/tasks/new` 选择主体和业务类型，上传单张 PNG，创建后进入 `/tasks/:taskId/license`。选项及上传上限从系统配置读取，选好主体与业务类型后开放上传。核对可拒绝、填更正值或补录，每项保存后自动选中下一待核对项，撤销留在当前项。更正或补录须说明原因，空值拒绝遵循任务策略。
- 营业执照核对页将全部字段总览置于当前字段前，桌面双栏等高，核对区可独立滚动。专注模式平滑收起或恢复应用侧栏和顶栏，支持减少动态效果；核对项仅在悬停或当前选中时按状态高亮。普通桌面页面沿用手动侧栏偏好，核对详情默认折叠，移动抽屉在导航时收起。字段进度和标题一起固定，放大原图采用卡片式弹窗。
- 系统配置覆盖注册、任务选项、PNG 上传上限、OCR 超时、OCR 方向校正和人工核对。修改保存在 PostgreSQL，可按项恢复默认。部署与授权见 [README.md](README.md#系统配置)。
- 当前界面统一简体中文。全局面包屑、语言切换及色弱模式已移除。

- 开发代理与验收见 [README.md](README.md) 和 [走查回复](docs/projectReviewFiles/回复%20-%2020261202-前端UX走查报告.md)。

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
| `GET /api/v1/license-tasks/creation-options` | 登录用户读取新建任务的主体、业务类型和 PNG 上传上限 |
| `GET /health` | 响应数据含服务、数据库与版本。数据库不可用时 HTTP 503 |

营业执照 API 和配置见 [单页营业执照核对](docs/license-review.md)。

## 交接边界

- 退出撤销 refresh 会话。已签发的 access token 在到期前仍有效，默认 15 分钟（[D6](DECISIONS.md#认证与存储)）。
- 固定字段映射直接用 OCR 数据，无法可靠映射的字段交人工核对。已用公开单页样例联调实际 PaddleOCR，六组候选值和原始 JSONL 均入库，样例保留待人工核对。多页 PDF 识别与公司章程核对继续后置。
- [HANDOFF_CODE.md](HANDOFF_CODE.md) 维护当前代码入口，[DECISIONS.md](DECISIONS.md) 维护取舍及其演进。

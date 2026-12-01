# HANDOFF

> 工作规则见 `AGENTS.md`。读取优先级：HANDOFF.md → HANDOFF_CODE.md → docs/ADP_MAP.md → 源码；验收记录与阅读清单在 `TEST_TODO.md`，取舍见 `DECISIONS.md`。

## 当前状态（2026-12-02 前端 UX 走查 · codex/enterprise-review-ui）

- 工作台、我的任务、核对工作台读取营业执照 API，分别显示加载、空列表及失败重试。历史演示详情保留原路由。
- 新建任务选择主体和业务档位后才能上传单张 PNG。低高度视口的「开始识别」固定在表单可视区域下方。登录表单使用可见标签，并在缺少邮箱或密码时禁用提交。
- 核对详情可更正、补录或标记缺失，录入值时填写原因。接受或拒绝保存成功后定位到下一待核对项，撤销留在当前项。支持在核对区用方向键切换，页脚显示剩余项数。
- 桌面侧栏保留导航偏好，移动侧栏独立控制，核对详情默认折叠。Compose 的三个后端服务共用构建镜像，本机 Vite 可覆盖 API 目标。运行见 [README.md](README.md)，验证见 [TEST_TODO.md](TEST_TODO.md)，逐项结论见 [走查回复](docs/projectReviewFiles/回复%20-%2020261202-前端UX走查报告.md)。

## 前一阶段（一级导航与核对入口 · codex/enterprise-review-ui）

- 左侧一级菜单依序为「工作台」「我的任务」「新建任务」「核对工作台」。「新建任务」直达 `/tasks/new`，「核对工作台」打开 `/review-workbench` 进行任务选择。
- 接入营业执照前，选择任务使用 `/tasks/:taskId/workbench`。侧栏保持「核对工作台」活动状态，顶部标签继续显示企业名。
- 旧会话的延迟路由清理跳过已完成重新登录的页面，避免清空刚恢复的菜单。
- 验收通过：`pnpm build`；Chrome 在生产产物验证受保护入口、四个一级菜单、独立高亮、新建任务原入口、选任务直达详情与 PDF 预览，以及 390px 页面。

## 前一阶段（独立新建任务页 · codex/enterprise-review-ui）

- 「我的任务 → 新建任务」进入受保护的 `/tasks/new`。材料主体可选借款人、担保人、质押人，业务类型可选一般授信的简单、复杂、完整三档；材料可点击或拖入 PNG／PDF，已选文件通过清单移除。
- 按 CP9 单页原型，「开始」校验信息及材料并反馈文件数。材料留在当前页面内存，这一步没有创建任务记录或接入后端上传、OCR。
- 顶栏与设置面板已移除全局面包屑、语言切换及色弱模式；登录、注册和应用统一为简体中文。任务概览状态色独立于系统主题色，支持亮、暗主题。
- 验收通过：`pnpm build`；Chrome 以生产产物验证保护路由、设置裁剪、主题色隔离、空表单、文件选择／拖拽／移除、无效格式、成功反馈、返回列表及 390px 窄屏。

## 前一阶段（独立审查修复 · codex/enterprise-review-ui）

- PDF 页数在页面绘制前同步给工作台。提前翻页会在页容器就绪后定位，缩放和适应宽度重新排版时保留当前页。初次加载或渲染失败时清空总页数并可重试。
- 演示任务和筛选按后端识别的用户 ID 存入浏览器标签页的 sessionStorage。旧缓存没有归属，无从自动迁移。原型仍需后端任务权限控制、上传、OCR 和结论导出才能接入实际业务。
- Husky 从仓库根安装并在前端目录运行本地检查。Vite 的三份公开配置仍随源码分发，锁屏校验使用本次会话内的加盐摘要。
- 独立复核已通过，提交前完成公开配置和钩子的复验。验收和本轮阅读清单见 `TEST_TODO.md`。

## 前一阶段（企业级前端改版 · codex/enterprise-review-ui）

- 首页基于现有模拟任务展示四项状态计数和最近四条任务，可直达任务列表及材料核对工作台。首页文案有中英文。
- 任务列表新增页头、醒目的新建入口、结果计数和状态标记。手机端在企业名称下直接显示状态，表格横向滚动可查看其余列。
- 核对页统一任务摘要、材料标签和原件／识别文字区域。桌面为双栏，窄屏为上下布局。PDF 缩放、切材料和卸载时会取消过期渲染，适应宽度会随容器变化更新。
- 视觉采用深海军蓝和青绿强调色，工作区支持浅色和深色。当前仍使用浏览器会话内的模拟任务数据。
- 验收通过：`pnpm build`（含类型检查）；Chrome 通过本地同源代理测试实际生产产物，在 1440px 和 390px 核对首页、列表及材料页，验证筛选恢复、新建任务后首页计数、PDF 翻页与缩放、快速切换材料、OCR 预览及容器宽度变化。

## 前一阶段（CP8.2 · 压缩核对工作台布局 + 真实 PDF 预览）

- 已交付：认证后端（注册 / 登录 / 会话恢复 / 退出）、ADP 原生主布局、「我的任务」前端原型、工作台材料 OCR 预览区、**压缩后的核对工作台 + 真实 PDF 预览**。
- 路由：`/dashboard`、`/tasks`（`TaskList`）、`/tasks/:taskId/workbench`（`TaskWorkbench`），均在 AppLayout 内且受保护；工作台靠 `meta.activePath='/tasks'` 保持侧栏高亮；面包屑为「我的任务 / 核对工作台」。
- 布局：顶部**紧凑任务栏**（企业名 + 客户类型 + 状态 + 任务编号 + 创建时间 + 返回按钮，桌面单行、窄屏换行；长企业名截断并用气泡显示全称），下方**一套**双栏预览区，桌面用满剩余视口高度、两栏各自滚动（已去掉旧的 `clamp(320px,52vh,560px)` 固定高度），390px 上下布局。
- 原文区按**材料格式**渲染：`image` 直接显示原图；`pages` 沿用 CP8.1 页图序列 + 手动翻页；`pdf` 用 `pdfjs-dist` 渲染真实 PDF（默认适应宽度、连续滚动、当前页/总页数、上一页/下一页、缩放），**Worker 用本地构建产物 `pdf.worker.min.mjs?url`**，开发与生产都可加载。
- 右侧识别文字与页图解耦（`getOcrPages`）：PDF 样例没有识别结果 → 显示「暂无识别结果」；切材料即清空上一份材料的文字与页码。
- 数据源仍是前端模拟：`frontend/src/mock/tasks.ts`（当时使用 sessionStorage 键 `compliance-task-mock-v3`，材料新增 `format` / `source` 字段）+ `frontend/src/mock/previews.ts`。
- 样例原件由代码生成（`frontend/scripts/generate-sample-materials.mjs`，无头 Chrome 出图）：`frontend/public/samples/license-scan.png`（900×1400 合成营业执照）与 `frontend/public/samples/charter.pdf`（3 页合成章程，页码醒目）；两者挂在种子 `T2026001` 上（材料 `M2026001-1` PDF / `M2026001-4` PNG）。
- 附带项：新增 `frontend/src/assets/styles/core/hover.scss`，全局按钮 hover 反馈（上浮 1px + 阴影；文本型按钮只换背景），暗色模式跟随主题变量。
- 验证：`vue-tsc --noEmit` 0 error；`pnpm build` ✓；浏览器逐项验收全过（截图 `docs/screenshots/cp82-*`）；**最终 SHA 已做干净克隆构建 + 生产产物试跑复验**，记录在 `TEST_TODO.md`（含 pdf.js 依赖 rAF、反向代理须保留 Host 两个环境坑）。
- 未做（后续阶段）：真实上传、PaddleOCR 接口与轮询、PDF 缩略图 / 旋转 / 批注、`bbox` 与区域高亮、检查项摘录与人工决定、数据库改动。

## 运行方式

- 全栈：`docker compose build backend && docker compose up -d`（db:5433 → migrate → backend:8000 + worker）；前端：`cd frontend && pnpm install --frozen-lockfile && pnpm dev` → http://localhost:3006
- 本机后端：`cd backend && .venv/bin/alembic upgrade head && .venv/bin/python -m app.queue.setup` → `.venv/bin/uvicorn app.main:app --port 8000`；worker：`.venv/bin/python -m app.queue.worker`。
- 开发账号：`.venv/bin/python -m app.scripts.create_dev_user --email demo@example.com`（`Demo@12345`）。
- 测试：`backend` 下 `.venv/bin/python -m pytest -q`；`frontend` 下 `pnpm build`（= `vue-tsc --noEmit && vite build`）；样例重生成 `node frontend/scripts/generate-sample-materials.mjs`。

## API 契约（统一包络 `{code,msg,data}`，失败用真实 HTTP 状态码）

| 方法与路径 | 说明 |
| --- | --- |
| `GET /api/v1/auth/config` | 公开配置 → `data.registrationEnabled` |
| `POST /api/v1/auth/register` | 入参 `displayName/email/password` → 201；重复邮箱 409；注册关闭 403 |
| `POST /api/v1/auth/login` | 入参 `email/password` → `data.accessToken` + refresh Cookie；密码错 401 |
| `POST /api/v1/auth/refresh` | 读 Cookie 轮换 refresh → 新 `data.accessToken` |
| `POST /api/v1/auth/logout` | 撤销 refresh 会话并清 Cookie，可重复调用 |
| `GET /api/v1/user/info` | Bearer 鉴权 → `id/displayName/email` |
| `GET /health` | 服务与数据库状态 |

营业执照任务和材料接口见 [单页营业执照核对](docs/license-review.md#api)。

## 已知问题

- 前端演示用原件与识别文字均为**合成数据**，`docs/files/` 另存公开材料原件；`bbox`、真实页宽高、页码口径待接真实 OCR 后核对。
- PDF 预览只支持读（滚动 / 翻页 / 缩放），缩略图、旋转、批注、区域高亮留到后续；长 PDF 未做懒渲染与虚拟滚动。
- 退出只撤销 refresh 会话；已签发的 access token 在 15 分钟内仍可用（无黑名单，D6）。
- 开发账号密码固定，仅限本地；生产需替换 `JWT_SECRET` 并置 `COOKIE_SECURE=true`。
- 侧栏为本地静态菜单，接真实后端菜单时才需要 `RouteRegistry` / `MenuProcessor`（D2、D8）；顶栏「通知」红点待产品确认；继承自上游：`build` 先跑 `vue-tsc` 而自动导入声明后生成，本工程用「声明文件入库」修复（D29），升级 vue/@vueuse/core/pinia 后需重新生成并提交。

## 索引

- 已读源码与调用关系：`HANDOFF_CODE.md`；验收记录 / 阅读清单 / 待办：`TEST_TODO.md`；取舍：`DECISIONS.md`；用法：`README.md`；上游结构：`docs/ADP_MAP.md`。

## 独立新建任务页 · 阅读清单

- 阶段一（15 个）：`frontend/src/views/dashboard/index.vue`、`frontend/src/views/index/style.scss`、`frontend/src/views/tasks/list/index.vue`、`frontend/src/views/tasks/list/modules/task-create-dialog.vue`、`frontend/src/router/routes/staticRoutes.ts`、`frontend/src/components/core/layouts/art-header-bar/index.vue`、`frontend/src/components/core/views/login/AuthTopBar.vue`、`frontend/src/hooks/core/useHeaderBar.ts`、`frontend/src/config/modules/headerBar.ts`、`frontend/src/locales/index.ts`、`frontend/src/App.vue`、`frontend/src/store/modules/user.ts`、`frontend/src/enums/appEnum.ts`、`frontend/src/components/core/layouts/art-breadcrumb/index.vue`、`frontend/src/types/import/components.d.ts`。定位首页颜色、任务路由和所有语言入口。
- 阶段二（15 个）：`frontend/src/store/modules/setting.ts`、`frontend/src/config/setting.ts`、`frontend/src/types/store/index.ts`、`frontend/src/components/core/layouts/art-settings-panel/widget/BasicSettings.vue`、`frontend/src/components/core/layouts/art-settings-panel/widget/SettingActions.vue`、`frontend/src/components/core/layouts/art-settings-panel/composables/useSettingsConfig.ts`、`frontend/src/components/core/layouts/art-settings-panel/composables/useSettingsHandlers.ts`、`frontend/src/components/core/layouts/art-settings-panel/composables/useSettingsState.ts`、`frontend/src/components/core/layouts/art-settings-panel/composables/useSettingsPanel.ts`、`frontend/src/assets/styles/core/app.scss`、`frontend/src/locales/langs/zh.json`、`frontend/src/locales/langs/en.json`、`frontend/src/router/guards/afterEach.ts`、`frontend/src/utils/navigation/worktab.ts`、`frontend/src/mock/tasks.ts`。清理设置的导入导出、启动初始化、色弱样式，并核对新路由和表单反馈。
- 阶段三（3 个）：`frontend/src/types/config/index.ts`、`frontend/src/components/core/layouts/art-work-tab/index.vue`、`frontend/index.html`。清理顶栏类型、标签页旧语言监听，并核对文档语言。
- 阶段四（3 个）：`frontend/src/views/auth/login/index.vue`、`frontend/src/views/auth/register/index.vue`、`frontend/src/types/common/index.ts`，清理隐藏的语言变更监听与旧语言类型；新增 `frontend/src/views/tasks/create/index.vue`。

## 一级导航调整 · 阅读清单

- 阶段一（6 个）：`frontend/src/router/routes/staticRoutes.ts`、`frontend/src/mock/tasks.ts`、`frontend/src/components/core/layouts/art-menus/art-sidebar-menu/index.vue`、`frontend/src/views/tasks/workbench/index.vue`、`frontend/src/locales/langs/zh.json`、`frontend/src/views/dashboard/index.vue`。核对一级菜单、活动项、任务读取及页面现有风格；新增核对入口页。
- 阶段二（3 个）：`frontend/src/components/core/layouts/art-menus/art-sidebar-menu/widget/SidebarSubmenu.vue`、`frontend/src/utils/navigation/jump.ts`、`frontend/src/utils/navigation/route.ts`。核对浏览器中活动菜单索引和菜单跳转后稳定时机。
- 阶段三（4 个）：`frontend/src/router/guards/beforeEach.ts`、`frontend/src/store/modules/menu.ts`、`frontend/src/views/index/index.vue`、`frontend/src/components/core/layouts/art-page-content/index.vue`，浏览器脚本在切换时发现菜单节点会短暂为空，需要核对菜单初始化和布局生命周期。
- 阶段四（1 个）：`frontend/src/store/modules/user.ts`，核对匿名环节清理菜单的计时器是否会清除随后登录恢复的菜单。
- 阶段五（1 个）：`frontend/src/components/core/layouts/art-menus/art-mixed-menu/index.vue` 的活动项函数，用于确认混合菜单沿用路由的活动路径。

## 六份文档整理 · 阅读计划

- 第一阶段（8 个）核对启动、接口和依赖：`docker-compose.yml`、`.env.example`（仅配置名与公开默认值）、`backend/pyproject.toml`、`backend/app/main.py`、`backend/app/api/v1/auth.py`、`backend/app/core/config.py`、`frontend/package.json`、`frontend/vite.config.ts`。
- 第二阶段（8 个）核对当前导航、任务与语言状态：`frontend/src/router/index.ts`、`frontend/src/router/routes/staticRoutes.ts`、`frontend/src/router/guards/beforeEach.ts`、`frontend/src/views/tasks/create/index.vue`、`frontend/src/views/tasks/workbench/entry.vue`、`frontend/src/mock/tasks.ts`、`frontend/src/locales/index.ts`、`frontend/src/store/modules/user.ts`。保留一级导航的未提交状态与验证边界。

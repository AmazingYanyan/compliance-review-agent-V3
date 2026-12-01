# HANDOFF

> 工作规则见 `AGENTS.md`。读取优先级：HANDOFF.md → HANDOFF_CODE.md → docs/ADP_MAP.md → 源码；验收记录与阅读清单在 `TEST_TODO.md`，取舍见 `DECISIONS.md`。

## 当前状态（企业级前端改版 · codex/enterprise-review-ui）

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
- 数据源仍是前端模拟：`frontend/src/mock/tasks.ts`（sessionStorage 键 `compliance-task-mock-v3`，材料新增 `format` / `source` 字段）+ `frontend/src/mock/previews.ts`。
- 样例原件由代码生成（`frontend/scripts/generate-sample-materials.mjs`，无头 Chrome 出图）：`frontend/public/samples/license-scan.png`（900×1400 合成营业执照）与 `frontend/public/samples/charter.pdf`（3 页合成章程，页码醒目）；两者挂在种子 `T2026001` 上（材料 `M2026001-1` PDF / `M2026001-4` PNG）。
- 附带项：新增 `frontend/src/assets/styles/core/hover.scss`，全局按钮 hover 反馈（上浮 1px + 阴影；文本型按钮只换背景），暗色模式跟随主题变量。
- 验证：`vue-tsc --noEmit` 0 error；`pnpm build` ✓；浏览器逐项验收全过（截图 `docs/screenshots/cp82-*`）；**最终 SHA 已做干净克隆构建 + 生产产物试跑复验**，记录在 `TEST_TODO.md`（含 pdf.js 依赖 rAF、反向代理须保留 Host 两个环境坑）。
- 未做（后续阶段）：真实上传、PaddleOCR 接口与轮询、PDF 缩略图 / 旋转 / 批注、`bbox` 与区域高亮、检查项摘录与人工决定、数据库改动。

## 运行方式

- 全栈：`docker compose up -d --build`（db:5433 → migrate → backend:8000 + worker）；前端：`cd frontend && pnpm install --frozen-lockfile && pnpm dev` → http://localhost:3006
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

> 任务与材料相关接口尚未定义，下一阶段在此表补充真实任务 API。

## 已知问题

- 样例原件与识别文字都是**合成数据**，不对应任何真实证照；`bbox`、真实页宽高、页码口径待接真实 OCR 后核对。
- PDF 预览只支持读（滚动 / 翻页 / 缩放），缩略图、旋转、批注、区域高亮留到后续；长 PDF 未做懒渲染与虚拟滚动。
- 退出只撤销 refresh 会话；已签发的 access token 在 15 分钟内仍可用（无黑名单，D6）。
- 开发账号密码固定，仅限本地；生产需替换 `JWT_SECRET` 并置 `COOKIE_SECURE=true`。
- 任务数据只存在浏览器 sessionStorage：换浏览器 / 无痕窗口即回到种子样例（D20）。
- 侧栏为本地静态菜单，接真实后端菜单时才需要 `RouteRegistry` / `MenuProcessor`（D2、D8）；顶栏「通知」红点待产品确认；继承自上游：`build` 先跑 `vue-tsc` 而自动导入声明后生成，本工程用「声明文件入库」修复（D29），升级 vue/@vueuse/core/pinia 后需重新生成并提交。

## 索引

- 已读源码与调用关系：`HANDOFF_CODE.md`；验收记录 / 阅读清单 / 待办：`TEST_TODO.md`；取舍：`DECISIONS.md`；用法：`README.md`；上游结构：`docs/ADP_MAP.md`。

## 企业级前端优化 · 阅读清单

- 第一阶段（定位页面结构与视觉入口，10 个文件）：`frontend/src/views/index/index.vue`、`frontend/src/views/index/style.scss`、`frontend/src/views/dashboard/index.vue`、`frontend/src/views/tasks/list/index.vue`、`frontend/src/views/tasks/list/modules/task-search.vue`、`frontend/src/views/tasks/workbench/index.vue`（模板和样式）、`frontend/src/mock/tasks.ts`（类型与公开接口）、`frontend/src/components/core/layouts/art-menus/art-sidebar-menu/index.vue`（模板）、`frontend/src/components/core/layouts/art-menus/art-sidebar-menu/style.scss`、`frontend/vite.config.ts`（本地验收端口与代理）。
- 第二阶段（核查表格工具栏、筛选、页面与顶栏集成，6 个文件）：`frontend/src/components/core/tables/art-table-header/index.vue`、`frontend/src/components/core/forms/art-search-bar/index.vue`、`frontend/src/components/core/layouts/art-page-content/index.vue`、`frontend/src/components/core/layouts/art-header-bar/index.vue`、`frontend/src/locales/langs/zh.json`、`frontend/src/locales/langs/en.json`。需要确认全屏工具依赖、窄屏筛选、顶栏的主题切换和工作台文案的语言行为。
- 第三阶段（1 个文件）：浏览器在 PDF 放大后立即切换材料时捕获到 `RenderingCancelledException`，需读取 `frontend/src/components/business/pdf-viewer/index.vue` 的渲染任务取消与卸载逻辑。
- 第四阶段（2 个文件）：核对列表升高行距是否兼容表格密度和全屏功能，只读 `frontend/src/components/core/tables/art-table/index.vue` 的密度与样式段和 `frontend/src/assets/styles/core/app.scss` 的表格卡片样式。

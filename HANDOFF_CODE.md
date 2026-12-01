# 代码入口与调用关系

索引按模块维护，路径相对仓库根目录。本页对应当前检出的系统配置与营业执照核对实现。运行方法见 [README.md](README.md)，接口契约见 [HANDOFF.md](HANDOFF.md)。

## 认证与会话

| 文件 | 入口、调用关系与修改点 |
| --- | --- |
| `backend/app/main.py`、`backend/app/api/v1/{auth,user}.py` | 应用挂载认证与用户路由。依次查看端点、对应 service 与请求模型。健康检查在 `health` 里执行数据库探测，HTTP 状态随数据库状态变化。 |
| `backend/app/schemas/auth.py`、`backend/app/core/config.py` | 认证请求、响应与邮箱规范化。配置类提供注册开关、token 有效期与 Cookie 属性。 |
| `backend/app/services/`、`backend/app/queue/` | 注册在同一数据库事务中插入用户和投递欢迎任务。队列表初始化见 `setup.py`，worker 启动见 `worker.py`。 |
| `backend/tests/conftest.py`、`backend/tests/` | pytest 用独立 PostgreSQL 库，运行迁移和队列表初始化。用例覆盖认证接口和注册事务回滚。 |
| `frontend/src/api/auth.ts`、`frontend/src/types/api/api.d.ts` | 请求和类型契约。`fetchLogin` 发送 JSON body，这是对上游 ADP 用 `params` 的改造。`adaptUserInfo` 为布局补齐显示用字段。 |
| `frontend/src/utils/http/{index,refresh}.ts` | 常规请求、401 恢复和并发 refresh 合并在此。登录、注册等请求可用 `skipAuthRefresh` 跳过会话恢复。 |
| `frontend/src/store/modules/{auth,user}.ts` | auth store 缓存注册开关。user store 的 `signOut` 先请求后端退出再做本地清理，`clearSession` 清理内存 token、用户与锁屏状态。 |
| `frontend/src/views/auth/{login,register}/index.vue` | 登录页读取注册开关，注册页复用 `login/style.css`。登录、注册与应用均使用 `frontend/src/locales/index.ts` 中的简体中文。 |

## 路由与布局

| 文件 | 入口、调用关系与修改点 |
| --- | --- |
| `frontend/src/router/index.ts`、`frontend/src/router/routes/staticRoutes.ts` | Hash 路由。本项目自有静态路由和菜单，新增业务导航时核对 `staticRoutes` 与 `staticMenuList`。核对详情的 `meta.activePath` 指向 `/review-workbench`。 |
| `frontend/src/router/guards/beforeEach.ts` | `handleRouteGuard` 处理会话、静态菜单、注册开关及标签页。用户清会话后调用 `resetRouterState`，延迟清理在用户已重新登录时跳过，避免覆盖刚恢复的菜单。 |
| `frontend/src/store/modules/{menu,worktab}.ts`、`frontend/src/utils/navigation/{jump,route,worktab}.ts` | 菜单 store 维护首页路径，导航工具处理菜单跳转与标签页同步。任务详情同步企业名到当前标签页。 |
| `frontend/src/views/index/index.vue`、`frontend/src/components/core/layouts/art-page-content/index.vue` | AppLayout 挂载主侧栏、顶栏、页面与全局组件。`ArtPageContent` 通过 RouterView 渲染页面，依路由元数据选择 KeepAlive。 |
| `frontend/src/components/core/layouts/art-menus/` | 侧栏按路由活动路径和菜单项索引高亮。核对普通侧栏 `art-sidebar-menu/index.vue`、叶级菜单 `art-sidebar-menu/widget/SidebarSubmenu.vue` 和混合菜单 `art-mixed-menu/index.vue`。 |
| `frontend/src/components/core/layouts/{art-header-bar,art-settings-panel}/`、`frontend/src/config/setting.ts` | 顶栏入口和设置面板。CP9 移除了全局面包屑、语言切换及色弱设置。用户菜单的退出调用 `signOut`。 |
| `frontend/src/components/core/layouts/art-screen-lock/index.vue` | `handleLock` 与 `verifyPassword` 在浏览器内保存并校验加盐摘要。原上游客户端 AES 共享密钥已从运行时代码和配置移除。 |

## 任务与材料

| 文件 | 入口、调用关系与修改点 |
| --- | --- |
| `frontend/src/mock/tasks.ts` | 任务筛选读写继续供业务列表使用，`getTaskById` 供历史演示详情使用。存储键为 `compliance-task-mock-v3:<userId>`，旧的无归属缓存无自动迁移。`createTask` 是历史模拟工具，营业执照新建走真实 API。 |
| `frontend/src/views/dashboard/index.vue` | 通过 `useTaskDirectory` 读取当前账号的营业执照任务，计算状态统计和最近任务。 |
| `frontend/src/views/tasks/list/index.vue`、`frontend/src/views/tasks/list/modules/task-search.vue` | 用公共表格和搜索组件显示任务。按账号恢复筛选，重置语义由列表页决定。「新建任务」进入 `TaskCreate`。 |
| `frontend/src/views/tasks/create/index.vue` | `addFiles` 校验单张 PNG，`submit` 使用稳定 UUID 上传，创建后进入独立营业执照核对页。 |
| `frontend/src/views/tasks/workbench/{entry,index}.vue` | 核对入口通过 `useTaskDirectory` 读取营业执照任务并进入 `LicenseWorkbench`。原材料详情用 `getTaskById` 读取历史演示任务并切换材料。 |
| `frontend/src/mock/previews.ts`、`frontend/public/samples/` | `getPreviewSample` 提供演示页图，`getOcrPages` 提供演示文字。静态合成 PNG／PDF 可由 `frontend/scripts/generate-sample-materials.mjs` 重建。 |
| `frontend/src/components/business/pdf-viewer/index.vue` | 详情使用 PdfViewer 渲染 PDF。`load` 在绘制前同步页数，`renderPages` 在页容器就绪时处理翻页定位并取消过期渲染，`reportLoadError` 清理页数并允许重试。Worker 由 Vite `?url` 随产物分发。 |

## 构建与历史

- `docker-compose.yml` 编排数据库、迁移、API、worker 与可选前端。`frontend/vite.config.ts` 配置代理、按需启用开发浮层和自动导入。Compose 的 API、迁移与 worker 共用本地构建镜像。`frontend/package.json` 定义构建与 Husky 安装，`frontend/.husky/` 分别执行 staged 文件检查和提交消息检查。
- 旧阶段逐文件记录与原阅读清单可查 `git show 1c4d0e2:HANDOFF_CODE.md` 和 `git show 1c4d0e2:HANDOFF.md`。其中的「本轮」指当时的阶段。

## 营业执照识别与核对

- 后端沿用 `api/deps.py` 的 Bearer 鉴权和账号归属，`main.py` 挂载业务路由。数据库会话来自 `db/session.py`，新增模型与 Alembic 迁移；队列沿用 `queue/app.py` 注册 worker，以 `services/registration.py` 的同连接事务投递做参考。配置注入见 `core/config.py` 和 Compose worker；`core/responses.py` 继续提供 JSON 包络。pytest 沿用独立 PostgreSQL fixture。
- `api/license-tasks.ts` 通过既有 HTTP 封装调用营业执照接口，Blob 分支用于 Bearer 鉴权的原图。 `hooks/core/useTaskDirectory.ts` 的 `refresh` 使用同一真实任务 API，账号切换或重复请求时取消旧请求，供主页、任务列表和核对入口处理加载、失败和空态。
- `views/tasks/create/index.vue` 校验单 PNG, 创建后走 `LicenseWorkbench`。 `views/tasks/workbench/license.vue` 提供原图、OCR 状态轮询、六项接受、拒绝、更正／补录和最终完成。`saveDecision` 串行保存，成功后定位下一待核对项；`handleFieldKeys` 限定方向键在核对区生效。原 `TaskWorkbench` 继续承接演示链接。
- 真实联调涉及 `backend/app/api/v1/license_tasks.py` 的 PNG 创建、结果读取和账号校验，`services/license_jobs.py` 的单任务 worker、原始响应落库，及 `services/license_ocr.py` 的上传、轮询、单页解析和六字段映射。
- 核对页原图可切换适应窗口／原始尺寸并另开放大预览。「专注模式」通过 `views/index/style.scss` 隐藏应用侧栏和顶栏，保持审查组件及录入状态，支持 Esc 退出。
- `license.vue` 在并排布局中使用同一面板高度及定位，右侧单独滚动。核对总览移至字段卡上方；现有决定只显示同一按钮以撤销。`api/license-tasks.ts` 提交动作；后端 `save_license_decision` 支持 `undo` 并记录前一决定，拒绝可无附加值。
- 核对路由由 `staticRoutes.ts` 的 `collapseSidebar` 元数据声明，`afterEach.ts` 进入新路径时更新 setting store 的临时折叠状态。侧栏、顶栏开关和图表监听使用 `effectiveMenuOpen`，退出核对恢复持久化的原状态。
- `license.vue` 将进度条纳入固定标题区域；核对总览拒绝项使用暖色底，单按钮自然左对齐。原图弹窗采用自定义卡片式标题、可见关闭按钮与短动效。
- 对话框局部关闭默认的宽正文留白，原因是 `assets/styles/core/el-ui.scss` 对 `.el-dialog__body` 提供全局 25px 上下边距。
- 专注动效：`views/index/style.scss` 在执照页对侧栏列和顶栏行做布局过渡，原 `AppLayout` 保持挂载；`license.vue` 同步面板高度及顶部过渡，核对项只在选中／悬停应用对应状态高亮，保留减少动态效果偏好。

## 系统配置

- `backend/app/services/system_configuration.py` 以 `SECTIONS` 定义分类、字段、控件、类型校验和默认值。业务通过 `value_for` 读取 PostgreSQL 覆盖值，缺省时回退至环境变量或原有默认行为。
- `backend/app/api/v1/system_configuration.py` 通过 `require_config_admin` 检查用户权限，锁定配置行并比较版本后原子保存。迁移 `20261202_0003` 增加配置行、用户权限和任务快照。`app/scripts/config_admin.py` 按现有用户 ID 授予或撤销权限。
- `api/v1/auth.py` 共用注册策略。 `api/v1/license_tasks.py` 投影创建选项、在新建时执行白名单与上传大小校验并保存人工策略。`services/license_jobs.py` 按次读取 OCR 配置并记录超时，`services/license_ocr.py` 消费超时和方向参数。重试冷却读取同一超时快照。
- `frontend/src/views/system/configuration/index.vue` 按 API 分类生成表单，收集跨分类草稿和按项恢复操作，处理并发冲突。`staticRoutes.ts` 声明菜单及页面，`beforeEach.ts` 根据 `user/info` 权限字段过滤导航并拦截直达。
- `frontend/src/views/tasks/create/index.vue` 通过 `getLicenseCreationOptions` 读取主体、业务类型与上传上限，连同文件入口共同校验；`views/tasks/workbench/license.vue` 的 `correctionReasonRequired` 综合任务快照与人工输入值决定原因是否必填。工作区偏好仍通过 `openSetting` 事件进入现有面板。登录页挂载时刷新公开注册配置，并保留持久标签和空字段提交保护。

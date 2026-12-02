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
| `frontend/src/views/auth/{login,register}/index.vue` | 登录页读取注册开关，注册页复用 `login/style.css`。 登录页使用流式表单布局，`login-illustration` 将插图栏高度交给父级 flex 拉伸，减少固定高度导致的短屏裁切或百分比高度塌缩。登录、注册与应用均使用 `frontend/src/locales/index.ts` 中的简体中文。 |

## 路由与布局

| 文件 | 入口、调用关系与修改点 |
| --- | --- |
| `frontend/src/router/index.ts`、`frontend/src/router/routes/staticRoutes.ts` | Hash 路由。本项目自有静态路由和菜单，新增业务导航时核对 `staticRoutes` 与 `staticMenuList`。核对详情的 `meta.activePath` 指向 `/review-workbench`。 |
| `frontend/src/router/guards/beforeEach.ts` | `handleRouteGuard` 处理会话、静态菜单、注册开关及标签页。用户清会话后调用 `resetRouterState`，延迟清理在用户已重新登录时跳过，避免覆盖刚恢复的菜单。 |
| `frontend/src/store/modules/{menu,worktab}.ts`、`frontend/src/utils/navigation/{jump,route,worktab}.ts` | 菜单 store 维护首页路径，导航工具处理菜单跳转与标签页同步。任务详情同步企业名到当前标签页。 |
| `frontend/src/views/index/index.vue`、`frontend/src/components/core/layouts/art-page-content/index.vue` | AppLayout 挂载主侧栏、顶栏、页面与全局组件。`ArtPageContent` 通过 RouterView 渲染页面，依路由元数据选择 KeepAlive。 |
| `frontend/src/components/core/layouts/art-menus/` | 侧栏按路由活动路径和菜单项索引高亮。核对普通侧栏 `art-sidebar-menu/index.vue`、叶级菜单 `art-sidebar-menu/widget/SidebarSubmenu.vue` 和混合菜单 `art-mixed-menu/index.vue`。 |
| `frontend/src/components/core/layouts/{art-header-bar,art-settings-panel}/`、`frontend/src/config/setting.ts` | 顶栏入口和设置面板。`art-work-tab/index.vue` 在顶栏主行渲染标签，原生横向滚动区和标签管理按钮分开。CP9 移除了全局面包屑、语言切换及色弱设置。用户菜单的退出调用 `signOut`。 |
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
- `views/dashboard/index.vue` 将目录计算的四项统计展示为横向 `review-metric` 卡片，图标、名称和数字同排。卡片入场有短错峰，数值更新使用 Vue 过渡。
- `views/tasks/create/index.vue` 校验单 PNG, 创建后走 `LicenseWorkbench`。 `views/tasks/workbench/license.vue` 提供原图、OCR 状态轮询、六项接受、拒绝、更正／补录和最终完成。`saveDecision` 串行保存，成功后定位下一待核对项；`handleFieldKeys` 限定方向键在核对区生效。原 `TaskWorkbench` 继续承接演示链接。
- 真实联调涉及 `backend/app/api/v1/license_tasks.py` 的 PNG 创建、结果读取和账号校验，`services/license_jobs.py` 的单任务 worker、原始响应落库，及 `services/license_ocr.py` 的上传、轮询、单页解析和六字段映射。
- 核对页原图可切换适应窗口／原始尺寸并另开放大预览。「专注模式」通过 `views/index/style.scss` 隐藏应用侧栏和顶栏，保持审查组件及录入状态，支持 Esc 退出。
- `license.vue` 在并排布局中使用同一面板高度及定位，右侧单独滚动。核对总览与详情共享 `data-field-status` 调色，整卡使用浅底表示状态，编号统一白底，提示延迟 500ms。详情状态图标和项次在右侧，详情显示 OCR 原值及已有原因。字段卡与决策区按字段、表单和决定状态切换透明度，进入后恢复焦点。`api/license-tasks.ts` 提交动作，`save_license_decision` 保存更正、补录及原因；撤销和更正使用带延迟提示的图标按钮。撤销调用 `undo` 并记录前一决定，已拒绝的字段提供更正入口。原因字段无效时由 `saveCorrection` 设置错误状态并移动焦点。
- 核对路由由 `staticRoutes.ts` 的 `collapseSidebar` 元数据声明，`afterEach.ts` 进入新路径时更新 setting store 的临时折叠状态。侧栏、顶栏开关和图表监听使用 `effectiveMenuOpen`，退出核对恢复持久化的原状态。
- `license.vue` 将进度条、总览入口、任务状态及专注开关集中在双栏上方的独立卡片。短视口折叠六项总览并固定完成栏。决定按钮依文字宽度排布，通用按钮使用当前主题色。原图弹窗采用自定义卡片式标题、可见关闭按钮与短动效。
- 对话框局部关闭默认的宽正文留白，原因是 `assets/styles/core/el-ui.scss` 对 `.el-dialog__body` 提供全局 25px 上下边距。
- 专注动效：`views/index/style.scss` 在执照页对侧栏列和顶栏行做布局过渡，原 `AppLayout` 保持挂载；`license.vue` 的 `measureWorkspace` 观察应用顶栏和页头高度，两栏用同一计算高度填充剩余视口。保留减少动态效果偏好。

## 系统配置

- `frontend/src/components/business/review-page-header/index.vue` 提供共用标题、图标和动作插槽，系统配置、新建任务、任务列表和核对入口均使用。任务列表通过插槽提供新建入口。

- `backend/app/services/review_checklist.py` 定义业务类型、材料主体、材料类型、检查项及可选简介，通过 `CHECKLIST_ADAPTER` 校验各层名称和数量。旧的主体／业务平铺覆盖值在 `checklist_from` 中转换，首次保存清单或恢复默认时一并移除。
- `backend/app/services/system_configuration.py` 以 `SECTIONS` 定义分类、字段、控件、类型校验和默认值。业务通过 `value_for` 读取 PostgreSQL 覆盖值，缺省时回退至环境变量或原有默认行为。
- `backend/app/api/v1/system_configuration.py` 通过 `require_config_admin` 检查用户权限，锁定配置行并比较版本后原子保存。迁移 `20261202_0003` 增加配置行、用户权限和任务快照。`app/scripts/config_admin.py` 按现有用户 ID 授予或撤销权限。
- `api/v1/auth.py` 共用注册策略。 `api/v1/license_tasks.py` 通过 `license_subjects_by_business` 投影有营业执照的业务／主体组合，在新建时执行组合与上传大小校验并保存人工策略。`services/license_jobs.py` 按次读取 OCR 配置并记录超时，`services/license_ocr.py` 消费超时和方向参数。核对页依据尝试快照显示已用时与 OCR 等待上限。
- `frontend/src/views/system/configuration/index.vue` 按 API 分类生成表单，递归编辑器 `ChecklistLevel.vue` 默认展示节点名称，点 `ChecklistAction.vue` 的编辑图标后在原行输入，支持 Esc 恢复、移动及校验聚焦。`ChecklistDisclosure.vue` 负责分支与填写说明的展开过渡。`ChecklistDescriptionDialog.vue` 使用节点标题、层级和可滚动正文，局部覆盖 Element Plus 全局正文留白，父表单按节点标识合并草稿。`checklist-editor.ts` 用草稿内节点标识维护分支展开与删除撤销；`index.vue` 的 `removeBranch`、`undoRemoval` 和 `describeImpact` 分别负责确认、恢复和保存后组合提示。保存成功后 `apply` 通过 `discard` 重建草稿并重置分支展开状态，`overriddenCount` 统计全系统已生效的覆盖字段。分类栏相对应用顶栏吸附，`ResizeObserver` 跟随顶栏高度。 分类切换以 200ms 透明度过渡，淡出时冻结当前面板高度，淡入时插值到下一分类高度，使粘性保存栏随布局移动。清单行使用 CSS 缩放提供悬停反馈。`views/index/style.scss` 为配置页实际滚动容器预留滚动条宽度。表单统一保存跨分类草稿并处理并发冲突。`staticRoutes.ts` 声明菜单及页面，`beforeEach.ts` 在受保护页面导航时读取 `user/info` 的 `canManageSystemConfiguration`，据此过滤导航并拦截直达。授权后刷新页面即可重读权限，API 仍独立检查数据库角色。
- `frontend/src/views/tasks/create/index.vue` 通过 `getLicenseCreationOptions` 读取主体、业务类型与上传上限，连同文件入口共同校验；`views/tasks/workbench/license.vue` 的 `rejectField` 根据当前设置直接提交拒绝或显示原因表单。`openCorrection` 在已拒绝状态处理更正和补录，后端 `save_license_decision` 检查前一决定，再读取已保存的原因设置。工作区偏好仍通过 `openSetting` 事件进入现有面板。登录页挂载时刷新公开注册配置，并保留持久标签和空字段提交保护。

### 识别队列恢复

- 迁移 `backend/alembic/versions/20261202_0004_license_queue_attempt.py` 增加 `queued_at` 与 `queue_job_id`，为存量活跃任务从队列事件回填入队时间和当前作业。
- `backend/app/api/v1/license_tasks.py` 的 `defer_license_ocr` 在创建或失败重试事务中关联 Procrastinate 作业。 `reconcile_ocr_failures` 由列表、详情及重试触发，检查本次作业异常终结、队列等待和识别超时；缺少关联的存量数据按任务 ID 与尝试次数查询。 `retry_ocr` 只为失败态递增尝试并重新入队。 `services/license_jobs.py` 的进度写入同时受尝试号和处理状态约束。
- `backend/app/queue/worker.py` 开始取任务前检查业务迁移字段与队列表。环境切换先停旧 worker，因为旧版 Procrastinate 在未指定队列时会监听所有队列。

# HANDOFF_CODE — 代码索引与调用关系

> 本文件记录**已读过的源码**的作用、函数输入输出、以及需要修改的位置，避免后续 agent 重复全文读取源文件。
> 路径均以仓库根目录为基准。

---

## 1. 认证后端

### `backend/app/api/v1/auth.py`
暴露的端点（统一包络 `{code, msg, data}`）：

| 方法与路径 | 输入 | 输出 | 状态码 |
| --- | --- | --- | --- |
| `POST /api/v1/auth/register` | `RegisterRequest{displayName, email, password}` | `UserResponse` | 201 / 409 重复邮箱 / 403 注册关闭 |
| `POST /api/v1/auth/login` | `LoginRequest{email, password}` | `TokenResponse{accessToken}` + refresh Cookie | 200 / 401 |
| `POST /api/v1/auth/refresh` | 仅 Cookie | 新 accessToken（轮换） | 200 / 401 |
| `POST /api/v1/auth/logout` | 仅 Cookie | `{}`（幂等，撤销 refresh + 清 Cookie） | 200 |
| `GET /api/v1/auth/config` | 无 | `AuthConfigResponse{registrationEnabled}` | 200（**本轮新增**） |
| `GET /api/v1/user/info` | Bearer accessToken | `UserResponse{id, displayName, email}` | 200 / 401 |
| `GET /health` | 无 | `{status, database, version}` | 200 |

关键行为：
- `register` 在函数首部检查 `if not settings.registration_enabled: raise AppError(403, "当前环境未开放注册")`。
- `login` / `refresh` 成功时通过 `set_refresh_cookie(...)` 下发 HttpOnly refresh Cookie（7 天）。
- `logout` 无论会话是否存在都返回 200。

### `backend/app/schemas/auth.py`
- `RegisterRequest` / `LoginRequest` / `TokenResponse` / `UserResponse` / `HealthResponse`
- **本轮新增** `AuthConfigResponse`：`registration_enabled: bool = Field(alias="registrationEnabled")`，序列化输出 camelCase。
- 常量 `DISPLAY_NAME_MIN/MAX_LENGTH`、`PASSWORD_MIN/MAX_LENGTH`；函数 `normalize_email(email)`（小写 + trim）。

### `backend/app/core/config.py`
- Pydantic Settings，`registration_enabled: bool = True`（环境变量 `REGISTRATION_ENABLED`）。
- 其它：数据库、Redis、JWT secret、CORS、cookie 域名等。

### `backend/tests/test_auth_api.py`
- 15 个用例全绿（`cd backend && .venv/bin/python -m pytest -q`）。
- **本轮新增** `test_auth_config_reports_registration_state`（默认开放）与
  `test_register_rejected_when_registration_disabled`（`monkeypatch.setattr(settings, "registration_enabled", False)` → 403 + config 返回 False）。
- `tests/conftest.py` 提供 `client` fixture（ASGITransport 直连应用 + 独立 PostgreSQL 测试库 `compliance_test`）与 `TEST_EMAIL/TEST_PASSWORD/TEST_DISPLAY_NAME`。

---

## 2. 前端 API 层

### `frontend/src/api/auth.ts`
- `fetchRegister(params)` → `request.post<Api.Auth.RegisterResult>` → `POST /api/v1/auth/register`
- `fetchLogin(data)` → `request.post<Api.Auth.LoginResult>` → `POST /api/v1/auth/login`（返回 `{ accessToken }`）
- `fetchLogout()` → `request.post` → `POST /api/v1/auth/logout`
- `fetchGetUserInfo()` → `GET /api/v1/user/info`
- `adaptUserInfo(raw)` → 把后端 `displayName` 映射为前端 `userName/username`，`roles: ['R_USER']`
- **本轮新增** `fetchAuthConfig()` → `GET /api/v1/auth/config`（`showErrorMessage: false`、`skipAuthRefresh: true`）

### `frontend/src/types/api/api.d.ts`
`namespace Auth` 内含 `AuthConfig{registrationEnabled}`（**本轮新增**）、`LoginParams`、`LoginResult`、`RegisterParams`、`RegisterResult`、`UserInfo`。

---

## 3. 前端状态

### `frontend/src/store/modules/user.ts`
- `accessToken` **仅存内存**；`persist.pick = ['language']`。
- `setToken(token)` / `setLoginStatus(bool)` / `setUserInfo(info)` / `getUserInfo`
- `signOut()`：`await fetchLogout()`（失败仅 warn）→ finally `logOut()`。**这是走后端退出接口的正确入口。**
- `logOut()`：保存 `LAST_USER_ID` → `clearSession()` → `router.push({ name:'Login', query:{ redirect } })`
- `clearSession()`：清 `userInfo/isLogin/isLock/lockPassword/accessToken`、删 iframeRoutes、
  `useMenuStore().setHomePath('')`、`resetRouterState(500)`（→ 清空 `menuList` 与动态路由）。
  **副作用**：登出后侧栏菜单与 homePath 被清空，守卫必须在会话恢复后重新 `setMenuList`。
- `checkAndClearWorktabs()`：守卫中调用，清理失效标签页。

### `frontend/src/store/modules/auth.ts`（**本轮新增**）
- `useAuthStore()`：`registrationEnabled`（默认 true）、`configLoaded`、`loadAuthConfig(force=false)`。
- `loadAuthConfig` 内部用模块级 `loading` Promise 去重并发请求；失败时保持默认「开放注册」，实际提交仍由后端 403 兜底。

### `frontend/src/store/modules/menu.ts`
- `setMenuList(list)` → `menuList.value = list`；`setHomePath(HOME_PAGE_PATH || getFirstMenuPath(list))`。
- `removeAllDynamicRoutes()`、`setHomePath(path)`、`getHomePath()`。

### `frontend/src/store/modules/worktab.ts`
- `openTab({title, icon, path, name, keepAlive, params, query, fixedTab})`；`removeTab/removeLeft/removeRight/removeOthers/removeAll/toggleFixedTab`。
- 持久化 key `sys-v{version}-worktab`。

---

## 4. 路由

### `frontend/src/router/routes/staticRoutes.ts`（**本轮整体重写**）
- `DASHBOARD_PATH = '/dashboard'`。
- `staticRoutes`：
  - `/auth/login`（name `Login`）、`/auth/register`（name `Register`），`meta.isHideTab: true`。
  - `/dashboard`（name `Dashboard`）= **父路由承载布局** `component: () => import('@views/index/index.vue')`，
    `meta: { title:'menus.dashboard.title', icon:'ri:pie-chart-line' }`；
    子路由 `path: ''`（name `DashboardWorkbench`）= `component: () => import('@views/dashboard/index.vue')`，
    `meta: { keepAlive: true, fixedTab: true }`。
  - `/403`、`/500`、`/:pathMatch(.*)*`。
- `staticMenuList`：**本地静态菜单**，当前只有「工作台」一项，`component: '/dashboard/index'`（`component` 是 `SidebarSubmenu.filterRoutes` 判定叶子可导航的必需条件之一）。

### `frontend/src/router/guards/beforeEach.ts`（**本轮修改**）
流程（`handleRouteGuard`）：
1. `/` → 重定向 `/dashboard`。
2. 非 `PUBLIC_PATHS` → `ensureSession(userStore)`；失败 → 跳 `Login?redirect=...`；
   **成功 → `useMenuStore().setMenuList(staticMenuList)`**（恢复侧栏与 homePath）。
3. 已登录访问登录/注册页 → 跳回 `/dashboard`。
4. **本轮新增**：访问注册页时 `await authStore.loadAuthConfig()`，`registrationEnabled === false` → 跳 `Login`。
5. 放行：`setPageTitle(to)` + `setWorktab(to)`（**本轮新增**）→ `next()`。
6. 未匹配路由 → `Exception404`。

其它导出：`resetRouterState(delay)`（清动态路由 + `setMenuList([])`）、`PUBLIC_PATHS`。

### `frontend/src/router/index.ts`
`createWebHashHistory()`；`routes: staticRoutes`；末尾 `export const HOME_PAGE_PATH = ''`（空值 → `setMenuList` 走 `getFirstMenuPath`）。

---

## 5. 导航工具

### `frontend/src/utils/navigation/worktab.ts`（**本轮新增**）
- `setWorktab(to: RouteLocationNormalized)`：`meta.isHideTab` 直接返回；否则 `useSettingStore().showWorkTab || path === useCommon().homePath.value` 时 `worktabStore.openTab({...})`。
- **与上游差异**：去掉了 iframe 分支（上游依赖已删除的 `IframeRouteManager`）。

### `frontend/src/utils/navigation/index.ts`（**本轮修改**）
`export * from './jump' | './route' | './worktab'`。

### `frontend/src/utils/navigation/route.ts`（只读）
- `isIframe(url)`、`isNavigableMenuItem(item)`（path 非空且 `(!isHide || isFullPage)`）、
  `getFirstMenuPath(menuList)`（优先下钻子菜单）、`normalizePath(path)`。

### `frontend/src/utils/navigation/jump.ts`（只读）
- `handleMenuJump(item, jumpToFirst=false)`：外部链接走 `openExternalLink`，否则 `router.push(item.path)`。

---

## 6. ADP 原生布局组件（复用，未改动）

- `frontend/src/views/index/index.vue`：**AppLayout**。`<aside id="app-sidebar">` → `ArtSidebarMenu`；
  `<main id="app-main">` 内 `#app-header` → `ArtHeaderBar`、`#app-content` → `ArtPageContent`；
  另有 `#app-global` → `ArtGlobalComponent`；样式 `@use './style'`。
- `frontend/src/components/core/layouts/art-header-bar/index.vue`：顶栏。含面包屑、搜索、全屏、语言、通知、设置、主题切换、`ArtUserMenu`。
  - `visibleMenu()` → `settingStore.setMenuOpen(!menuOpen)`（折叠/展开侧栏）。
  - 设置按钮用 `ElPopover :visible="showSettingGuide"` 渲染引导气泡。
- `frontend/src/components/core/layouts/art-header-bar/widget/ArtUserMenu.vue`（**本轮修改**）：
  - 菜单项由 4 项减为 1 项（锁屏）+ 退出登录；删除 `goPage`/`toDocs`/`toGithub`（上游外链）。
  - `loginOut()` 由 `userStore.logOut()` 改为 **`userStore.signOut()`**（先调后端 `POST /api/v1/auth/logout`）。
  - 退出前有 `ElMessageBox` 确认弹窗（「您是否要退出登录?」）。
  - 头像弹层显示 `userInfo.userName` / `userInfo.email`。
- `frontend/src/components/core/layouts/art-menus/art-sidebar-menu/index.vue`：
  - 菜单数据来自 `useMenuStore().menuList`；`menuOpen` 控制 `menu-left-open/close` 类。
  - 窄屏（`width < MOBILE_BREAKPOINT`）时侧栏默认收起，点击顶栏菜单按钮展开为 230px 覆盖层，
    同时 `showMobileModal` 打开 `.menu-model` 遮罩。
  - `toggleMenuVisibility()` → `settingStore.setMenuOpen(!menuOpen)`；窄屏下额外控制遮罩。
- `frontend/src/components/core/layouts/art-menus/art-sidebar-menu/widget/SidebarSubmenu.vue`：
  - `filterRoutes` 过滤 `meta.isHide`；叶子需 `component || meta.link || meta.isIframe===true`。
  - 点击 → `handleMenuJump(item)`。
- `frontend/src/components/core/layouts/art-page-content/index.vue`：
  `<RouterView v-slot="{Component, route}">`，KeepAlive 依据 `route.meta.keepAlive`，`:key="route.path"`。
- `frontend/src/components/core/layouts/art-global-component/index.vue`：
  `getEnabledGlobalComponents()` 按 `globalComponentsConfig` 挂载全局组件（chat-window 已禁用）。

---

## 7. 配置

| 文件 | 关键字段 | 本轮状态 |
| --- | --- | --- |
| `frontend/src/config/index.ts` | `systemInfo.name` | 改为 `'合规审查智能体'` |
| `frontend/src/config/setting.ts` | `SETTING_DEFAULT_CONFIG`（`showWorkTab/showCrumbs/showSettingGuide/...`） | `showSettingGuide: false`（去引导浮层） |
| `frontend/src/config/modules/component.ts` | `globalComponentsConfig['chat-window'].enabled` | `false`（去右下角机器人） |
| `frontend/src/config/modules/headerBar.ts` | `headerBar.fastEnter.enabled` / `headerBar.chat.enabled` | 均 `false` |
| `frontend/src/config/modules/fastEnter.ts` | 快速入口应用列表 | 重写为只保留「工作台」 |
| `frontend/src/utils/sys/console.ts` | 欢迎语 | 改为本项目文案 |

> `frontend/src/utils/constants/links.ts` 的 `WEB_LINKS`（全是 artd.pro / github 外链）已无引用者。

---

## 8. 授权页样式

### `frontend/src/views/auth/login/style.css`（**授权页容器样式的唯一来源**）
- `.auth-right-wrap`：`absolute inset-0 w-[440px] h-[650px] py-[5px] m-auto overflow-hidden max-sm:px-7 max-sm:w-full animate-[slideInRight_0.6s...]`
- `.form`：`h-full py-[40px]`
- `.title`：`text-g-900 text-4xl font-semibold max-md:text-3xl max-sm:pt-10`
- `.sub-title`：`mt-[10px] text-g-600 text-sm`
- `.custom-height`：`!h-[40px]`

### `frontend/src/views/auth/register/index.vue`（**本轮修改**）
- **恢复上游基线的 `<style scoped>@import '../login/style.css';</style>`**（此前被我们重写时删掉，导致容器无宽度约束、输入框横向铺满、标题贴顶）。
- `ElForm` class 由 `mt-7.5` 改为 `auth-form`（`margin-top: 25px`，与登录页一致）。
- 字段：displayName / email / password / confirmPassword，均带 `custom-height`。

### `frontend/src/views/auth/login/index.vue`（**本轮修改**）
- 「还没有账号？注册」整块包在 `v-if="authStore.registrationEnabled"` 内。
- `onMounted` 调 `authStore.loadAuthConfig()`。

---

## 9. 视图

### `frontend/src/views/dashboard/index.vue`（**本轮整体重写**）
- 只保留「工作台」标题 + 副标题（`dashboard.title` / `dashboard.subtitle`），`defineOptions({ name: 'DashboardWorkbench' })`。
- 已移除：临时页头、access token/Cookie 会话说明、账号卡片、退出按钮。

---

## 10. 已知遗留 / 待办

1. `frontend/src/utils/constants/links.ts` 的 `WEB_LINKS` 已无引用者，可删可留。
2. `frontend/src/utils/navigation/route.ts` 的 `isIframe` 仍在被侧栏引用（`isIframe(route.path)`），未清理。
3. 顶栏「通知」按钮带红点（上游演示数据），是否保留待产品确认。
4. `src/components/core/layouts/art-settings-panel` 设置面板仍可用（含复制配置等上游调试项），本轮未裁剪。

---

## 11. 任务模块（CP7 新增）

### `frontend/src/mock/tasks.ts`（**本轮新增**）
本轮「我的任务」的全部数据来源，独立于后端。

导出的类型：
- `TaskStatus = 'pending' | 'in_review' | 'completed'`（待核对 / 核对中 / 已完成）
- `CustomerType = 'general' | 'small' | 'tech'`（一般 / 小微 / 科创）
- `TaskMaterialType = 'charter' | 'license' | 'financial'`（公司章程 / 营业执照 / 财务报表）
- `TaskMaterial { id, name, type }`
- `ReviewTask { id, companyName, customerType, status, createdAt, materials }`
- `TaskListQuery { companyName, status }`（`status` 为 `'all'` 表示不限）

导出的常量：
- `TASK_STATUS_TEXT` / `TASK_STATUS_TAG`（status → 文案 / 标签色）/ `CUSTOMER_TYPE_TEXT` / `MATERIAL_TYPE_TEXT`
- `TASK_STATUS_OPTIONS`（含「全部」，value `'all'`）/ `CUSTOMER_TYPE_OPTIONS`

导出的函数：
| 函数 | 输入 | 输出 | 说明 |
| --- | --- | --- | --- |
| `listTasks(query)` | `TaskListQuery` | `ReviewTask[]` | 按条件过滤（企业名称子串匹配且忽略首尾空格；状态 `'all'` 不限） |
| `listAllTasks()` | 无 | `ReviewTask[]` | 不过滤 |
| `getTaskById(id)` | `string` | `ReviewTask \| undefined` | 按 ID 查任务 |
| `getTaskMaterials(id)` | `string` | `TaskMaterial[]` | 取任务材料（不存在返回 `[]`） |
| `hasCharter(task)` | `ReviewTask` | `boolean` | 是否已上传公司章程 |
| `createTask({companyName, customerType})` | 入参 | `ReviewTask` | 生成独立 ID（`T` + 时间戳 36 进制 + 随机串）、`createdAt = new Date().toISOString()`、`status = 'pending'`、`materials = []`，并 **unshift 到列表顶部** |
| `setListQuery(query)` / `getListQuery()` | `TaskListQuery` | — | 读写列表筛选条件（随任务数据一起存 sessionStorage） |
| `matchTask(task, query)` | | `boolean` | 判断任务是否命中筛选条件（新建后判断是否需要清筛选时用） |
| `formatTaskTime(iso)` | `string` | `string` | `YYYY-MM-DD HH:mm` |

持久化：
- key `compliance-task-mock`（sessionStorage），单个对象 `{ tasks, query }`。
- 读失败 / 首次进入 → 回退到 `SEED_TASKS`（4 条，覆盖待核对 / 核对中 / 已完成，其中一条同时关联「公司章程」+「营业执照」）。
- **同标签页**刷新保留数据与筛选条件；**新标签页 / 新会话**回到种子样例。

### `frontend/src/views/tasks/list/index.vue`（**本轮新增**，组件名 `TaskList`）
- 结构：`TaskSearch`（搜索栏）→ `ElCard.art-table-card` 内含 `ArtTableHeader`（左插槽放「新建任务」按钮与「当前为模拟数据」标签）+ `ArtTable`（有数据时）/ 空状态块（无数据时）。
- 列（`useTableColumns`）：`companyName`（插槽，含任务编号）、`customerType`（插槽，`ElTag`）、`status`（插槽，`ElTag`）、`createdAt`（`formatter` 调 `formatTaskTime`）、`operation`（插槽，按状态给「开始 / 继续核对 / 查看」）。
- 空状态：`hasFilter` 为真 → 「未找到符合条件的任务」+「重置筛选」按钮；否则 → 「暂无任务」+「新建任务」按钮。
- 关键实现点：
  - 表格插槽里的 `row` 是 `any`，直接 `TASK_STATUS_TEXT[row.status]` 会触发 TS7053；本轮用 `getStatusText(row)` / `getStatusTagType(row)` / `getCustomerTypeText(row)` / `getActionText(row)` 四个收口函数把类型补回 `ReviewTask`。
  - `onMounted` 时 `searchForm.value = getListQuery()` 恢复上次筛选条件，再 `refreshData()`。
  - `handleCreate`：`createTask` 后若 `!matchTask(task, searchForm.value)`（新任务会被当前筛选隐藏）→ 清空筛选 + `setListQuery` + 提示「已清除筛选条件，可直接查看新任务」。
  - `goWorkbench(row)` → `router.push({ name: 'TaskWorkbench', params: { taskId: row.id } })`。

### `frontend/src/views/tasks/list/modules/task-search.vue`（**本轮新增**）
- 封装 `ArtSearchBar`：两个表单项 —— 企业名称（`input`）、任务状态（`select`，options 用 `TASK_STATUS_OPTIONS`）。
- `v-model` 透传父组件的 `TaskListQuery`；`@search` 抛 `{ companyName: trim 后, status }`；`@reset` 抛 `reset`。
- **注意**：`ArtSearchBar` 内部 `initialModelValue` 快照在 setup 时捕获，`reset` 时会恢复该快照而非清空；因此「重置」的最终语义由列表页的 `handleReset` 决定（把 `searchForm` 置为 `{ companyName: '', status: 'all' }`），不依赖搜索栏内部快照。

### `frontend/src/views/tasks/list/modules/task-create-dialog.vue`（**本轮新增**）
- `ElDialog`（`width="480px"`, `align-center`, `close-on-click-modal=false`）+ `ElForm`。
- 字段：`companyName`（`required` + `whitespace: true`，提交时 `trim()`）、`customerType`（`required`）。
- 防重复提交：`submitting` 标志 + 提交按钮 `loading`；`handleClosed` 清理表单并 `clearValidate`。
- **本轮验收修复**：`handleSubmit` 原先把 `submitting.value = true` 放在 `await formRef.value.validate()` **之后**，
  连击两次「创建」时两次调用都能越过 `submitting` 判断 → 创建了两条任务；现已改为**先上锁、再校验**
  （`submitting.value = true` 提到 `await` 之前，`finally` 复位）。改动位置：`handleSubmit`（第 79–96 行）。
- 通过 `v-model:visible` 控制显隐，`@submit` 抛 `{ companyName, customerType }`。

### `frontend/src/views/tasks/workbench/index.vue`（**本轮新增**，组件名 `TaskWorkbench`）
- `taskId` 取自 `route.params.taskId`（`computed`），`task = computed(() => getTaskById(taskId.value))`。
- 任务不存在 → `ElResult`（`icon="warning"`）+「返回我的任务」按钮。
- 存在时展示企业名称、客户类型、任务状态、创建时间、任务编号；`status === 'completed'` 时追加「只读」标签。
- 没有公司章程 → 顶部 `ElAlert`（`type="warning"`）「尚未上传公司章程」。
- 材料切换用 `ElTabs type="card"`，**同一内容区替换显示**；公司章程面板显示「章程核对区域占位」`ElAlert`（原文 / 摘录与出处 / 接受或拒绝占位），其他材料面板显示「本轮暂未开放核对」`ElAlert`。
- `watch(task)` 同步 `activeMaterial`（保证选中项有效）并调 `worktabStore.updateTabTitle(route.path, companyName)`，使顶部标签页标题跟随当前任务，**切换任务后不残留上一条任务信息**。
- `goTaskList()` → `router.push({ name: 'TaskList' })`；列表页从 sessionStorage 恢复筛选条件，返回后搜索词与状态筛选仍在。

### `frontend/src/router/routes/staticRoutes.ts`（**本轮修改**）
- 新增导出 `TASK_PATH = '/tasks'`（同时用作侧栏菜单路径与工作台 `activePath`）。
- 新增父路由 `/tasks`（`name: 'Tasks'`, component = `@views/index/index.vue` 即 AppLayout），两个子路由：
  - `''` → `TaskList` → `@views/tasks/list/index.vue`，`meta.title = 'menus.tasks.list.title'`
  - `':taskId/workbench'` → `TaskWorkbench` → `@views/tasks/workbench/index.vue`，`meta.title = 'menus.tasks.workbench.title'`，`meta.activePath = TASK_PATH`
- `staticMenuList` 追加「我的任务」项：`{ path: TASK_PATH, name: 'TaskList', component: '/tasks/list/index', meta: { title: 'menus.tasks.title', icon: 'ri:file-list-3-line' } }`。
  - 顺序：工作台在前 → `getFirstMenuPath` 仍解析为 `/dashboard`，首页路径不变。
  - `component` 字段是侧栏 `SidebarSubmenu.isNavigableRoute` 判定叶子可导航的必要条件。

### `frontend/src/locales/langs/zh.json` / `en.json`（**本轮修改**）
- `menus.tasks` = `{ title, list: { title }, workbench: { title } }`；zh：`我的任务 / 任务列表 / 工作台`；en：`My Tasks / Task List / Review Workbench`。

---

## 12. CP8.1 · OCR 材料预览前端原型（本轮新增 / 修改）

### `frontend/src/mock/previews.ts`（**本轮新建**）
- 作用：OCR 材料预览的**前端模拟数据模块**，只提供合成样例（页图 + 该页模拟 OCR 文字）。
- 导出类型：`PreviewPage{pageNo, image, text}`、`PreviewSample{pages}`。
- 导出函数：`getPreviewSample(taskId: string, materialId: string): PreviewSample | undefined`
  —— 按 `` `${taskId}::${materialId}` `` 查索引，**没有样例时返回 undefined**（页面据此显示「暂无预览数据」）。
- 内部实现：`esc()` / `wrapText()` / `frame()`（页面外框与页脚）/ `buildDocumentPage()`（证照类「标签-值」行 + 合成印章）/ `buildTablePage()`（表格页）/ `toDataUri()`。
- **坑（已修）**：`frame()` 必须输出**完整的 SVG 文档**（含根 `<svg xmlns=... width height viewBox>`）。
  早期版本只拼接子元素，作为 `<img>` 的 data URI 会 `EncodingError: The source image cannot be decoded.`，
  页图渲染为 24px 空 alt 文本 → 原件栏无法滚动，且触发 `[ResourceError]` 控制台错误。
- 样例索引 `PREVIEW_SAMPLES`：
  - `'T2026001::M2026001-2'` → 营业执照，**单页**（`licenseRows` 12 组标签/值 + `licenseText`）
  - `'T2026001::M2026001-3'` → 财务报表，**3 页**（`financialPage1/2/3` 表头 + 数据行，文字由 `buildTableText()` 派生）
- 其余材料（`T2026003::*`、`T2026004::*`、`M2026001-1` 公司章程）**没有**样例 → 显示「暂无预览数据」。
- 全部为合成数据，未引用任何旧工作区的真实 PDF / OCR 结果 / 客户数据。

### `frontend/src/mock/tasks.ts`（**本轮修改 3 处**）
- `STORAGE_KEY`：`'compliance-task-mock'` → **`'compliance-task-mock-v2'`**（补挂了新材料，键名顺延一版让旧会话也拿到新样例材料）。
- 种子 `T2026001` 材料列表改为 3 份：`M2026001-1 公司章程` / `M2026001-2 营业执照` / `M2026001-3 财务报表`。
- `SEED_TASKS` 注释补充各条种子的用途（T2026001 预览样例主入口 / T2026002 无材料空态 / T2026004 只读入口）。
- 其余导出（`TASK_STATUS_TEXT`、`MATERIAL_TYPE_TEXT`、`getTaskById`、`hasCharter` 等）未变。

### `frontend/src/views/tasks/workbench/index.vue`（**本轮改造**）
- 模板：材料切换卡片由「`ElTabPane` 内放占位 Alert」改为 **`ElTabs`（只做材料选择）+ 下方一套 `.task-preview` 预览区**：
  - 工具栏：当前材料名 + `MATERIAL_TYPE_TEXT` 标签 + 「OCR 文字仅供阅读」提示 + 翻页控件（上一页 / 页码 / 下一页）。
  - 预览主体 `.task-preview__body`：`v-if="currentPage"` 时渲染双栏（`.task-preview__pane--image` 放 `img`，`.task-preview__pane--text` 放 `pre`）；否则渲染 `.task-preview__empty`（`ElEmpty`「暂无预览数据」）。
  - 保留：任务信息卡、「尚未上传公司章程」Alert、`v-else` 无材料卡（「该任务尚未上传任何材料」）、任务不存在的 `ElResult`。
- script 新增：
  - `import { getPreviewSample } from '@/mock/previews'`、`import { MATERIAL_TYPE_TEXT } from '@/mock/tasks'`。
  - 状态：`pageNo = ref(1)`、`imagePaneRef` / `textPaneRef`（`HTMLElement | null`）。
  - 计算属性：`currentMaterial`（按 `activeMaterial` 找材料）、`previewSample`（按 `taskId::materialId` 取样例）、
    `hasSample`、`totalPages`、`currentPage`（`pages[pageNo-1]`）、`pageLabel`（无样例时显示「暂无页码」）。
  - 方法：`resetScroll()`（`nextTick` 后把两栏 `scrollTop` 置 0）、`prevPage()` / `nextPage()`（越界不动作）。
  - `watch(activeMaterial)` → `pageNo = 1` + `resetScroll()`；`watch(pageNo)` → `resetScroll()`（翻页回顶部）。
  - `watch(task)` 逻辑不变（同步 `activeMaterial` + `worktabStore.updateTabTitle`）。
- style 新增 `.task-preview*` 系列；**移除**已废弃的 `.task-material` / `.task-material__title`。
  - `.task-preview__body`：`grid-template-columns: minmax(0,1fr) minmax(0,1fr)`；`@media (max-width: 768px)` 改单列。
  - `.task-preview__pane`：`height: clamp(320px, 52vh, 560px); overflow: auto`（窄屏 320px），两栏各自独立滚动。

---

## 13. 本轮读过的上游源码（定位用）

| 文件 | 借鉴点 |
| --- | --- |
| 上游 `src/views/examples/tables/basic.vue` | `ArtTable` 的 `data` / `columns` / `pagination` 绑定方式 |
| 上游 `src/views/examples/tables/index.vue` | `useSlot: true` + 具名插槽（`#avatar` / `#status` / `#operation`）的列渲染写法 |
| 上游 `src/views/system/user/index.vue` | 「搜索栏 + `ArtTableHeader` + `ArtTable` + 弹窗」四段式列表页结构 |
| 上游 `src/views/system/user/modules/user-search.vue` | `ArtSearchBar` 封装与 `SearchFormItem` 配置（`type: 'input' / 'select'`、`props.options`） |
| 上游 `src/views/system/user/modules/user-dialog.vue` | `ElDialog` + `ElForm` + `rules` 的表单弹窗写法 |
| 上游 `src/views/examples/tables/index.vue`（ElCollapse 段） | 「单展开区替换显示」的交互参考（本轮用 `ElTabs` 实现材料切换） |

> 与 `docs/ADP_MAP.md` 的差异：本轮新增的 `src/views/tasks/**` 与 `src/mock/tasks.ts` 是本工程自建，上游不存在；上游 `src/views/examples/**`、`src/views/system/**` 在当前工程已被删除，故其范式需用 `git show 00c7e78:...` 查看。

## 14. CP8.2 · 压缩核对工作台 + 真实 PDF 预览（本轮已改文件索引）

| 文件 | 暴露的函数 / 组件 / 类型 | 与本轮的关系 | 修改位置 |
| --- | --- | --- | --- |
| `frontend/src/views/tasks/workbench/index.vue` | `TaskWorkbench`（默认导出组件）；内部计算属性 `task` / `currentMaterial` / `materialFormat` / `isPdf` / `isImage` / `pdfSource` / `imageSource` / `previewSample` / `ocrPages` / `totalPages` / `pageImage` / `currentText` / `hasSource` / `pageLabel` / `zoomLabel` / `isFitWidth`；方法 `prevPage` / `nextPage` / `zoomIn` / `zoomOut` / `fitWidth` / `handlePdfPageChange` / `handlePdfTotalChange` / `handlePdfZoomChange` / `handlePdfError` / `goTaskList` | 工作台页面。紧凑任务栏 + 原文区（图片 / PDF / 页图三分支）+ 识别文字区 | 整文件重写：`task-workbench__bar`（紧凑栏）、`task-preview__toolbar`（页码 / 翻页 / 缩放）、`task-preview__source` + `task-preview__text-col` 双列（去掉 `clamp(320px,52vh,560px)` 固定高度，改 `flex:1; min-height:0`） |
| `frontend/src/components/business/pdf-viewer/index.vue` | `PdfViewer`（默认导出）；props `source`；emits `page-change` / `total-change` / `zoom-change` / `load-error`；expose `goToPage` / `zoomIn` / `zoomOut` / `fitWidth` / `reload` | PDF.js 渲染真实 PDF：默认适应宽度、连续滚动、页码跟随滚动、翻页滚动到对应页、缩放后仍停在当前页 | 新建。模块顶层 `GlobalWorkerOptions.workerSrc = workerUrl`（`import workerUrl from 'pdfjs-dist/build/pdf.worker.min.mjs?url'`） |
| `frontend/src/mock/tasks.ts` | 新增 `MaterialFormat = 'image' \| 'pdf' \| 'pages'`；`TaskMaterial` 增加 `format` / `source`；`STORAGE_KEY` 升到 `compliance-task-mock-v3` | 材料「原件格式 + 原件地址」维度；种子 `T2026001` 挂 PDF（`M2026001-1`）与 PNG（`M2026001-4`）样例 | 类型区、`STORAGE_KEY`、`SEED_TASKS` |
| `frontend/src/mock/previews.ts` | 新增 `OcrPage`；新增 `getOcrPages(taskId, materialId)`；保留 `getPreviewSample` | 把「识别文字」与「页图」解耦：PDF 样例无识别结果 → 右栏「暂无识别结果」 | `OCR_TEXTS` 索引 + `getOcrPages` |
| `frontend/src/locales/langs/zh.json` | `menus.tasks.workbench.title` | 面包屑统一为「我的任务 / 核对工作台」 | `menus.tasks.workbench.title`：`工作台` → `核对工作台` |
| `frontend/src/assets/styles/core/hover.scss` | 全局 `.el-button` hover 反馈 + `.art-hover-lift` / `.art-hover-soft` 工具类 | 用户附带的按钮观感优化（非本轮主线） | 新建；在 `frontend/src/assets/styles/index.scss` 末尾 `@use` |
| `frontend/scripts/generate-sample-materials.mjs` | `main()`；`buildImageHtml()` / `buildPdfHtml()` / `runChrome()` | 代码生成纯合成样例原件（无头 Chrome 出 PNG / PDF） | 新建 |
| `frontend/public/samples/license-scan.png`、`frontend/public/samples/charter.pdf` | 静态样例原件（900×1400 PNG / 3 页 PDF） | 工作台样例入口直接引用（`${import.meta.env.BASE_URL}samples/...`） | 新建产物 |
| `frontend/package.json` / `frontend/pnpm-lock.yaml` | 依赖 `pdfjs-dist@6.5.438` | PDF.js 运行时 | `pnpm add pdfjs-dist` |

### 调用关系（CP8.2）

```text
TaskWorkbench
 ├─ mock/tasks.getTaskById → task / materials(format, source)
 ├─ mock/previews.getPreviewSample → pages 格式的页图序列
 ├─ mock/previews.getOcrPages    → 识别文字（PDF 样例为 undefined）
 └─ PdfViewer(source)
     └─ pdfjs-dist getDocument({url}) → 全局 workerSrc = pdf.worker.min.mjs?url
```

### 与 `docs/ADP_MAP.md` 的差异

- `src/views/tasks/**`、`src/mock/**`、`src/components/business/**`、`src/assets/styles/core/hover.scss`、`frontend/scripts/**` 均为本工程自建，上游 ADP 不存在；上游 `src/views/examples/**`、`src/views/system/**` 在当前工程已删除。
- `pdfjs-dist@6.5.438` 无 `exports` 字段（`main=build/pdf.mjs`），只能深路径导入；Worker 必须是 ESM，故用 `pdf.worker.min.mjs`（1.27MB）而非 `.js`。

### 14.4 生产产物试跑踩坑（验收⑥，非产品缺陷）

1. **pdf.js 渲染依赖 `requestAnimationFrame`**：`pdf.mjs` 的 `InternalRenderTask._scheduleNext()`（`build/pdf.mjs` 约 17990 行）用
   `window.requestAnimationFrame` 调度渲染循环。后台标签页（`document.visibilityState === 'hidden'`）浏览器不执行 rAF →
   `page.render()` 的 promise 永久 pending → 表现为**页码停在「暂无页码」、画布尺寸已设但内容空白、且没有任何报错**
   （Worker 正常握手、`GetOperatorList` 正常返回）。
   排查抓手：`Emulation.setFocusEmulationEnabled{true}` + `Page.bringToFront` 让页面可见后 rAF 恢复，渲染随即正常。
   **后续任何 PDF 渲染验收脚本都必须先激活页面**，否则会误判为「生产构建坏了」。
2. **反向代理必须保留 `Host` 头**：后端 `backend/app/api/deps.py` 的 `require_trusted_origin`（约 43–66 行）用
   `urlparse(origin).netloc == request.headers['host']` 判同源。自写静态服务代理 `/api` 时若把 `Host` 改写成
   `127.0.0.1:8000`，Cookie 写请求会被判「请求来源不被信任」→ 403，`refresh` 永远失败 → 刷新页面即掉登录。
   Vite dev proxy 默认保留 Host，所以开发模式不暴露这个问题。修法：代理转发时**原样透传 `req.headers`**。
3. **`Network.getCookies` 的 `urls` 是按路径匹配的**：cookie 的 `Path=/api/v1/auth` 用 `urls: ['http://host/']` 查不到，
   必须给带路径的 URL（`http://host/api/v1/auth/refresh`）才会命中——否则会误判成「Cookie 没种下」。
4. **`Network.enable` 之后 `Network.getCookies` 才能拿到跨路径 cookie**；`fetch` 的响应头读不到 `set-cookie`（浏览器禁止 JS 读取该头），
   判断 Cookie 是否下发应看 `Network.getCookies` 而非 `fetch` 响应头。
5. **PDF.js Worker 产物核验**：`dist/assets/pdf.worker.min-*.mjs` 与 `node_modules/pdfjs-dist/build/pdf.worker.min.mjs`
   SHA-256 完全一致（`1e64c824…`），说明 Vite 的 `?url` 是原样拷贝，不会因二次打包而损坏 Worker。

## 15. 企业级前端优化 · 本轮入口

| 文件 | 暴露与调用关系 | 修改位置 |
| --- | --- | --- |
| `frontend/src/views/index/index.vue` | AppLayout 挂载 ArtSidebarMenu、ArtHeaderBar、ArtPageContent 与全局组件 | 通过既有布局 SCSS 接入工作区配色 |
| `frontend/src/views/index/style.scss` | AppLayout 的 scoped 样式，定义内容宽度和窄屏规则 | `.app-layout` |
| `frontend/src/views/dashboard/index.vue` | DashboardWorkbench，原只有标题与副标题 | 页面模板与样式，复用任务数据和命名路由 |
| `frontend/src/views/tasks/list/index.vue` | TaskList 通过 TaskSearch/ArtTableHeader/ArtTable/TaskCreateDialog 展示及管理任务 | 页头、表格状态与任务行 |
| `frontend/src/views/tasks/list/modules/task-search.vue` | TaskSearch 双向绑定 TaskListQuery，向列表发出 search/reset，内部调用 ArtSearchBar | 复用控件与事件 |
| `frontend/src/views/tasks/workbench/index.vue` | TaskWorkbench 将材料来源传给 PdfViewer，接收分页、缩放、错误事件 | 材料栏、原件和识别区的模板及样式 |
| `frontend/src/mock/tasks.ts` | listAllTasks、listTasks、getTaskById 与状态常量供首页、列表、工作台使用 | 复用既有数据接口 |
| `frontend/src/components/core/layouts/art-menus/art-sidebar-menu/index.vue` | ArtSidebarMenu 使用 ADP 菜单状态及主题，在普通侧栏渲染 ArtLogo 与产品名称 | 普通侧栏品牌区 |
| `frontend/src/components/core/layouts/art-menus/art-sidebar-menu/style.scss` | ArtSidebarMenu 局部样式，负责品牌区、折叠宽度及菜单间距 | 品牌区与菜单项 |
| `frontend/vite.config.ts` | Vite 配置读取 VITE_PORT 和 VITE_API_PROXY_URL | 用于本地验收 |

ADP 地图差异：任务列表、核对工作台和模拟任务数据属于当前工程。当前首页仅为标题占位。

### 工具栏与展示验收入口

- `frontend/src/components/core/tables/art-table-header/index.vue`：ArtTableHeader，接收列配置、发出刷新事件；`toggleFullScreen` 在 `.art-page-view` 上加 `.el-full-screen`，组件接口沿用。
- `frontend/src/components/core/forms/art-search-bar/index.vue`：ArtSearchBar，TaskSearch 用它绑定输入、状态和查询事件；外层 `.art-search-bar` 保持，任务列表只在其外部调整面板样式。
- `frontend/src/components/core/layouts/art-page-content/index.vue`：ArtPageContent，给动态路由页面添加 `.art-page-view`，通过 KeepAlive 和路由 path 管理实例。
- `frontend/src/components/core/layouts/art-header-bar/index.vue`：ArtHeaderBar 的主题按钮通过 `themeAnimation` 切换主题；根节点样式用于工作区顶栏集成。
- `frontend/src/locales/langs/zh.json`、`frontend/src/locales/langs/en.json`：首页文案放在 `dashboard` 字典，菜单路由文案放在 `menus.dashboard`。
- `frontend/src/components/business/pdf-viewer/index.vue`：PdfViewer 接收 source，暴露翻页、缩放和重载，为工作台发出页码、总页数、缩放与加载错误。浏览器在缩放后切材料时复现了未处理的 PDF.js 取消异常。本轮核对 `load`、`renderPages`、`setZoomIndex`、ResizeObserver 和卸载入口。
- `frontend/src/components/core/tables/art-table/index.vue`：ArtTable 把表格设置或显式 size 传入 ElTable，列表样式按密度容器微调单元格，工具栏可继续切换密度。
- `frontend/src/assets/styles/core/app.scss`：定义 `.art-table-card`、`.art-full-height` 和 `.el-full-screen`。核对页保留页面全高，由局部预览卡片控制双栏布局。任务列表保留 ArtPageContent 添加的全屏目标。

## 16. 独立审查修复

- `frontend/src/components/business/pdf-viewer/index.vue`：PdfViewer 由 TaskWorkbench 调用，暴露翻页、缩放、重载并向父组件同步状态。涉及 `load`、`renderPages`、`goToPage`、`setZoomIndex` 和容器监听。组件为本项目新增。
- `frontend/src/views/tasks/workbench/index.vue`：TaskWorkbench 使用 `getTaskById` 和预览 mock，消费 PdfViewer 事件；涉及章程提示、分页可用性和 `activeMaterial` 重置。组件为本项目新增。
- `frontend/src/mock/tasks.ts`：导出任务、客户及材料类型，提供 `listAllTasks`、`listTasks`、`getTaskById`、`createTask` 等接口给首页、列表和工作台。检查 `load`、`save` 的存储边界与无引用导出。模块为本项目新增。
- `frontend/src/views/tasks/list/modules/task-create-dialog.vue`：TaskCreateDialog 收集企业名、客户类型并通知父列表创建任务。核对表单提交字段与是否存在上传入口。组件为本项目新增。
- `frontend/src/store/modules/user.ts`：`useUserStore` 保存当前身份并负责登录态清理，涉及 `getUserInfo`、`setUserInfo`、`logOut`。当前实现对接本项目的后端身份与 refresh 会话。
- `frontend/eslint.config.mjs`、`frontend/package.json`、`frontend/.husky/{pre-commit,commit-msg}`：pnpm 脚本负责安装与 lint，Git 钩子调用 lint-staged 与 commitlint。检查子目录安装与文件匹配。
- `.gitignore`、`frontend/.env`、`frontend/vite.config.ts`：Vite 从环境文件读公开构建参数和开发代理配置。核对跟踪范围和缺少文件对干净构建的影响。
- `frontend/src/router/guards/beforeEach.ts`：导出守卫注册及重置函数，注册函数调用 `handleRouteGuard`，会话检查调用认证 store。修改未使用的形参与会话捕获变量。认证和菜单初始化已经改为本工程静态路由流程。
- `frontend/src/components/core/layouts/art-screen-lock/index.vue`：ArtScreenLock 从用户 store 读写锁屏状态和会话校验值。上游使用 `VITE_LOCK_ENCRYPT_KEY` 做本地 AES，当前 `handleLock` 和 `verifyPassword` 生成及校验加盐摘要。
- `frontend/src/components/core/forms/art-wang-editor/index.vue`、`frontend/src/mock/previews.ts`、`frontend/src/utils/http/error.ts`：分别是编辑器组件、材料样例函数、HTTP 错误处理入口。按 lint 报告定点格式化。编辑器与 HTTP 错误工具在上游地图已有入口，模拟预览为项目新增。
- `frontend/src/views/tasks/list/index.vue`：TaskList 调用 mock 载入筛选、刷新表格和新建任务。核对缓存状态是否随账号切换更新；视图为本项目新增。
- `frontend/src/types/api/api.d.ts`：认证 API 的 `RawUserInfo`、`UserInfo` 都使用后端数值 ID，任务原型可按该 ID 划分数据。
- `frontend/src/types/import/auto-imports.d.ts`、`frontend/commitlint.config.cjs`：前者声明 Vite 自动导入的全局标识符，后者供提交消息钩子读取。
- `frontend/src/views/dashboard/index.vue`：DashboardWorkbench 读取 `listAllTasks` 生成最近任务及统计。改为响应账号和任务数据变化。当前首页已从上游占位页扩展为任务看板。
- `backend/tests/conftest.py`：pytest 数据库 fixture 使用单独的测试库运行迁移和认证用例。测试前核对是否连接本机及如何清理。此文件仅用于验证。
- `frontend/src/api/auth.ts`、`frontend/src/utils/http/{index,refresh,status}.ts`：请求客户端和认证 store 使用统一认证包络。生产回归的本地模拟接口按现行契约返回刷新令牌及数值用户 ID。

## 17. 独立审查者第二轮复核

本节记录第二轮只读复核中读过的文件与本轮唯一的代码改动。

- `frontend/.husky/commit-msg`：**本轮唯一改动的文件**。由 `pnpm --dir frontend exec commitlint --edit "$message_file"`
  改为先 `cd "$root/frontend"` 再 `pnpm exec commitlint --edit "$message_file"`。
  原因：pnpm 10.32.1 的 `--dir`/`-C` 对 `exec` 不解析目标目录的 `node_modules/.bin`，
  原写法实测报 `Command "commitlint" not found`（退出码 254），所有提交在 commit-msg 阶段被拒。
  改后绝对路径与相对路径两个传参分支均验证通过，非法消息与非白名单 type 被正确拒绝。
  脚本还依赖 `frontend/commitlint.config.cjs`（`@commitlint/config-conventional` + 自定义 `type-enum` 白名单）。
- `frontend/.husky/pre-commit`：`pnpm --dir frontend run lint:lint-staged` 属于 `run` 子命令，行为正常，**未改动**。
  `frontend/.husky/_/` 是 husky 生成目录，由 `frontend/.husky/_/.gitignore` 全量忽略，不入库；
  仓库通过 `core.hooksPath = frontend/.husky/_` 指向它（`.git` 在仓库根，`frontend/` 下没有 `.git`）。
- `frontend/.husky/_/h`：husky 的 shim，`sh -e "$s" "$@"` 执行 `frontend/.husky/<name>`。
  其中 `export PATH="node_modules/.bin:$PATH"` 是相对路径，在仓库根无效，因此钩子脚本必须自备
  pnpm 调用方式（不能用裸 `commitlint`）。
- `frontend/commitlint.config.cjs`：commitlint 规则文件，约定在 `frontend/` 目录执行时才会被读到。
- `frontend/package.json`：`prepare` 脚本为 `cd .. && husky frontend/.husky`（从仓库根安装钩子）。
  devDependencies 含 `@commitlint/cli` ^19.4.1、`@commitlint/config-conventional` ^19.4.1、
  `lint-staged` ^15.5.2、`commitizen` ^4.3.0；`lint-staged` 按 `*.{js,ts,mjs,mts,tsx}` 与 `*.vue` 等
  分组执行 `eslint --fix` + `prettier --write`。
- `frontend/eslint.config.mjs`：`pluginJs.configs.recommended` + `tseslint.configs.recommended` +
  `pluginVue.configs['flat/essential']` + `eslintPluginPrettierRecommended`；自定义 `quotes: single`、
  `semi: never`、`no-var`；`no-undef` 对 ts/tsx/vue 关闭。
- `frontend/.env`（被跟踪）：只含公开构建参数 `VITE_VERSION` / `VITE_PORT` / `VITE_BASE_URL` /
  `VITE_ACCESS_MODE` / `VITE_WITH_CREDENTIALS` / `VITE_OPEN_ROUTE_INFO`，**不含密钥**；
  `VITE_LOCK_ENCRYPT_KEY` 已从前端运行时代码和配置移除。
- `.gitignore`：`!/frontend/.env`、`!/frontend/.env.development`、`!/frontend/.env.production`
  三条放行规则使 Vite 公共配置随源码分发；`.env` / `.env.*` 仍全局忽略，`!.env.example` 放行样例。

## 17. 独立新建任务页与设置精简

- `frontend/src/views/dashboard/index.vue` 从模拟任务计算概览状态，任务图标的颜色在 scoped 样式定义；`frontend/src/views/index/style.scss` 持有布局的亮／暗审查状态色。
- `frontend/src/views/tasks/list/index.vue` 原通过 TaskCreateDialog 创建记录；`frontend/src/views/tasks/list/modules/task-create-dialog.vue` 原上报企业名、客户类型。列表入口改走 `frontend/src/router/routes/staticRoutes.ts` 新增的受保护子路由，沿用 `activePath`。
- `frontend/src/components/core/layouts/art-header-bar/index.vue` 与 `frontend/src/components/core/views/login/AuthTopBar.vue` 原渲染语言菜单并写用户偏好；`frontend/src/hooks/core/useHeaderBar.ts` 读取 `frontend/src/config/modules/headerBar.ts` 控制显隐。两处语言菜单和顶栏面包屑移除。
- `frontend/src/locales/index.ts` 注册 i18n；`frontend/src/App.vue` 配置 Element Plus；`frontend/src/store/modules/user.ts` 原持久化 `LanguageEnum`；改为固定中文。保留中文文案查询接口。
- `frontend/src/components/core/layouts/art-breadcrumb/index.vue` 原仅供顶栏；随入口删除，同步移除 `frontend/src/types/import/components.d.ts` 自动组件声明。路由已是本工程静态受保护配置，与上游动态布局不同。
- 设置面板的 BasicSettings 从 useSettingsConfig 读取开关配置，由 useSettingsHandlers 分发操作给 setting store。SettingActions 的复制及重置使用同一组设置键。useSettingsPanel 初始化主题、盒子及其他布局偏好，useSettingsState 的菜单布局操作保留。涉及文件均位于 `frontend/src/components/core/layouts/art-settings-panel/`。
- `frontend/src/config/setting.ts` 与 `frontend/src/store/modules/setting.ts` 原持有面包屑、语言和色弱设置；`frontend/src/types/store/index.ts` 提供对应类型。移除三个开关的配置链，`frontend/src/assets/styles/core/app.scss` 同步移除色弱滤镜和语言菜单样式。
- 中文字典 `frontend/src/locales/langs/zh.json` 删除旧设置并增加新建任务标签。英文包 `frontend/src/locales/langs/en.json` 删除。 `frontend/src/mock/tasks.ts` 的既有任务读取和账号隔离仍供任务列表、工作台使用。
- `frontend/src/types/config/index.ts` 约束顶栏功能键；`frontend/src/components/core/layouts/art-work-tab/index.vue` 原监听用户语言变化以重定位标签；`frontend/index.html` 声明文档为简体中文，为固定中文界面提供语言语义。
- `frontend/src/views/auth/login/index.vue` 与 `frontend/src/views/auth/register/index.vue` 原监听动态语言变化重置表单，移除监听与键。`frontend/src/types/common/index.ts` 删除未使用的双语类型。
- `frontend/src/views/tasks/create/index.vue` 暴露 TaskCreate 路由组件，通过 Element Plus 校验材料主体与业务类型，从原生文件选择或拖拽读取文件，支持移除。开始仅反馈校验结果，文件只存在于页面内存。

## 18. 一级导航与核对入口

- `frontend/src/router/routes/staticRoutes.ts` 暴露受保护的路由与本地静态菜单。增加 TaskCreate 和 ReviewWorkbenchEntry 两个一级菜单，核对详情仍用 TaskWorkbench，由 `meta.activePath` 指向核对入口。与 ADP 上游不同，本项目的主路由和菜单均本地声明。
- `frontend/src/components/core/layouts/art-menus/art-sidebar-menu/index.vue` 优先用 `route.meta.activePath` 计算高亮，直接复用。 `frontend/src/views/tasks/workbench/index.vue` 继续按任务 ID 加载内容并将企业名用作标签标题。
- `frontend/src/mock/tasks.ts` 的 `listAllTasks` 由账号限定，不使用列表筛选值；与首页 `frontend/src/views/dashboard/index.vue` 的读取方式相同。 `frontend/src/locales/langs/zh.json` 复用既有新建与核对工作台标题。
- `frontend/src/components/core/layouts/art-menus/art-sidebar-menu/widget/SidebarSubmenu.vue` 用菜单路径作为 Element Plus 项目索引，点击交给 `frontend/src/utils/navigation/jump.ts` 的 `handleMenuJump`；`route.ts` 的首个可导航入口仍以菜单顺序判断，首页仍是工作台。
- `frontend/src/router/guards/beforeEach.ts` 在登录后恢复静态菜单；`frontend/src/store/modules/user.ts` 的 `clearSession` 延迟调用 `resetRouterState`。快速重新登录后保护已恢复的菜单，避免旧会话计时器清空菜单。`frontend/src/store/modules/menu.ts` 的 `setMenuList` 仍维护首页路径。
- `frontend/src/views/index/index.vue` 的 AppLayout 复用同一主布局；`frontend/src/components/core/layouts/art-page-content/index.vue` 为入口和详情挂载路由组件。
- 双列侧栏的叶级入口同样使用活动路径；`frontend/src/components/core/layouts/art-menus/art-mixed-menu/index.vue` 的 `isMenuItemActive` 已按活动路径计算，无需修改。
- 新增 `frontend/src/views/tasks/workbench/entry.vue`，以账户内任务展示企业、编号、材料数量和状态，选择后通过任务 ID 进入既有详情。

## 文档整理核对（启动与接口）

- `docker-compose.yml`、`.env.example`、`backend/pyproject.toml`：启动服务、配置和运行版本来源，供 README 核对。
- `backend/app/main.py`、`backend/app/api/v1/auth.py`、`backend/app/core/config.py`：分别声明健康检查、认证端点和环境默认值，供 HANDOFF 契约核对。
- `frontend/package.json`、`frontend/vite.config.ts`：声明开发命令、版本约束、开发代理与自动导入声明，无业务源码修改。

## 前端 UX 走查（当前营业执照流程）

- `docker-compose.yml` 的 `backend`、`migrate`、`worker` 共用明确命名的 `v3-backend` 构建镜像。 `frontend/vite.config.ts` 读取 `VITE_API_PROXY_URL` 做同源转发，开发模式使用 `VITE_ENABLE_DEVTOOLS` 显式开关开发浮层。
- `frontend/src/hooks/core/useTaskDirectory.ts` 的 `refresh` 只读 `api/license-tasks.ts` 的 `listLicenses`，账号切换或重复请求时取消旧请求。首页 `views/dashboard/index.vue` 计算真实任务概览，`views/tasks/list/index.vue` 按列表条件筛选，`views/tasks/workbench/entry.vue` 展示材料数量并进入 `LicenseWorkbench`。 `views/tasks/list/modules/task-search.vue` 常显企业名和状态筛选。历史演示详情仍由 `views/tasks/workbench/index.vue` 读取样例。
- `frontend/src/views/auth/login/index.vue` 通过 Element Plus 表单标签、原生提交与请求锁处理登录。 `views/tasks/create/index.vue` 的 `addFiles` 和 `submit` 共用前置条件，文件输入用关联的原生标签，主操作在粘性页脚。
- `frontend/src/store/modules/setting.ts` 的 `effectiveMenuOpen` 分别取桌面偏好、核对详情临时偏好和移动抽屉状态。 `router/routes/staticRoutes.ts` 标记详情默认折叠，`router/guards/afterEach.ts` 调用 `applyReviewSidebar`。设置面板的 `useSettingsPanel` 同步移动布局类型，侧栏组件使用同一 800px 断点，顶栏复用 `components/core/widget/art-icon-button/index.vue` 显示设置按钮，通过角色、可访问名称和键盘事件提供操作入口，点击后触发设置面板。
- `frontend/src/views/tasks/workbench/license.vue` 的 `saveDecision` 通过 `execute` 串行调用 `api/license-tasks.ts` 的 `saveLicenseField`，成功后按总览顺序选中下一待核对项，并聚焦标题。 `handleFieldKeys` 处理核对区方向键，输入期间交给原生输入控件。 `backend/app/api/v1/license_tasks.py` 的 `save_license_decision` 校验版本、修正值和原因并记录事件，`complete_license_review` 将六项决定写入正式字段。详情同时渲染 OCR 原值、人工值和原因。

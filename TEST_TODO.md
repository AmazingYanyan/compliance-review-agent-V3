# 验收与待测

本页区分当前实测、历史验收和待验证项。路径与运行方法见 [README.md](README.md)，代码入口见 [HANDOFF_CODE.md](HANDOFF_CODE.md)。

## 系统配置与前端 UX 合并验收 · 2026-12-02

基于 `0a2e16a` 合入系统配置。合并前的完整走查复验见 `git show 0a2e16a:TEST_TODO.md`。

| 检查 | 本轮实测 |
| --- | --- |
| 前端 | `cd frontend && pnpm lint && pnpm build` 通过 |
| 后端 | 在 `backend/` 执行 `TEST_DATABASE_NAME=compliance_merge_20261202_pytest DEBUG=false .venv/bin/python -m pytest -q`，隔离 PostgreSQL 库中 20 项通过 |
| Chrome 生产产物 | 使用隔离 PostgreSQL、实际 FastAPI 和队列 worker，配合合成 PNG 与固定 OCR 响应。管理员配置的主体、业务类型和 1 MB 上限应用到新建页；变更全局规则后，已创建任务仍要求给出拒绝原因。补录、更正、自动跳转、撤销、完成回读、目录组合筛选及窄屏上传入口均通过 |

本轮未连接外部 PaddleOCR，也未迁移共享业务数据库。

## 历史系统配置验收 · 2026-12-02

原分支 `codex/system-configuration` 基于源分支的 `976ee72`。

| 检查 | 当前实测 |
| --- | --- |
| 在 `frontend/` 执行 `pnpm lint`、`pnpm build` 及改动页面的 Stylelint | 通过，包含 Vue 类型检查和生产构建 |
| 在 `backend/` 执行 `TEST_DATABASE_NAME=compliance_config_regression_976ee72 DEBUG=false .venv/bin/python -m pytest -q` | PostgreSQL 隔离库中 20 项通过，新增覆盖权限、字段校验、并发保存、动态注册和上传规则、历史任务及 OCR 参数生效时机 |
| Alembic `20261202_0003` 回退至 `20261201_0002` 后重升 | 在浏览器隔离库中比较回退前后，测试账号、营业执照任务和已保存的核对决定一致 |
| Chrome 生产构建 · 1440px 与 390px | 管理员导航、选项增删、跨分类保存、恢复默认、放弃草稿、冲突后重新加载、长表单保存栏、任务上传限制及核对原因保存回显均通过。注册关闭时隐藏入口，普通账号直达跳转 403 |

本轮 OCR 参数与重试由 worker 自动化测试覆盖。真实 PaddleOCR 调用沿用下节既有联调证据。

## 本次实测 · 2026-12-01

本次整理对照业务代码提交 `1c4d0e2`，重新执行了以下检查。

| 检查 | 结果 |
| --- | --- |
| `cd frontend && pnpm lint` | 退出码 0 |
| `cd frontend && pnpm build` | 退出码 0，包含 vue-tsc |
| `cd backend && .venv/bin/python -m pytest -q` | 在本机 PostgreSQL 测试库运行，15 项通过 |

后端自动化覆盖注册、登录、鉴权、刷新轮换、退出、来源校验、注册开关、健康检查，以及注册与欢迎任务投递之间的事务回滚。浏览器验收沿用下表按提交记录的历史结果。

## 真实营业执照 OCR · 2026-12-01

业务代码 `f90a53d`。使用用户授权的公开原图 `docs/files/营业执照测试.png` 对接 PaddleOCR，核对生产构建界面和本地 PostgreSQL。

| 检查 | 结果 |
| --- | --- |
| 原图、供应商作业与本地状态 | 原图哈希匹配；保存供应商作业编号，任务进入待人工核对 |
| 返回内容与字段映射 | 保存 14,616 字节原始 JSONL，六组候选值均有值；五组与同图归档一致，法定代表人由单字变为两字，留待人工对原图确认 |
| Chrome 桌面 | 原图加载、六项核对入口和拒绝表单正常；1388×700 时保存拒绝决定仍在首屏 |

正式核对值的写入此前在模拟响应闭环和数据库自动化测试中验证。此次公开样例保持待人工核对。

## 历史验收

| 基线 | 方法与证据 |
| --- | --- |
| `1c4d0e2` 一级导航 | 该提交的 HANDOFF 记载 Chrome 在生产产物中检查四个一级菜单、保护路由、选任务进详情、侧栏高亮、PDF 预览及 390px 页面。原记录见 `git show 1c4d0e2:HANDOFF.md`。 |
| `1ac280b` 独立新建页 | 该提交的 HANDOFF 记载 Chrome 在生产产物中检查空表单、文件选择／拖拽／移除、无效格式、成功反馈、返回列表、设置精简和 390px 页面。原记录见 `git show 1ac280b:HANDOFF.md`。 |
| `671189f` 独立审查修复 | Chrome 用生产产物与模拟认证验证同标签页账号切换、PDF 绘制前翻页、缩放回页、窄屏适配、切材料及错误重试，也验证了锁屏。独立审查另做构建、lint、后端测试和源码核对。真实提交跑通两道 Git 钩子。细节与探针操作记录见 `git show 671189f:TEST_TODO.md`。 |
| `e4a8700` 工作区改版 | 当时的 HANDOFF 记载生产产物在 1440px 与 390px 下的首页、列表、材料核对和 PDF 交互验收。原记录见 `git show e4a8700:HANDOFF.md`。 |
| `ff922e4` CP8.2 | 干净克隆安装、构建和生产产物试跑记录见 `git show ff922e4:TEST_TODO.md`。[生产 PDF 截图](docs/screenshots/cp82-prod-pdf-desktop.png)记录第 3 页。 |
| CP7／CP8.1 | 旧列表弹窗及样例 OCR 验收、排查和阅读清单见 `git show 1c4d0e2:TEST_TODO.md`。截图见 [docs/screenshots/](docs/screenshots/)。 |

## 已知复现条件

- 测试静态生产产物时，代理要满足后端的来源检查。CP8.2 的同源试跑通过保留原始 Host 解决了认证请求返回 403 的问题。
- CP8.2 的后台标签页曾因渲染帧不执行而出现 PDF 画布空白。自动化验收先确认测试标签页可见，再断言画布及页码。

## 待验证

- [ ] 真实认证环境中复验注册关闭的页面表现、并发 401 单次 refresh、过期 access token 和多标签页会话。
- [ ] 补注册并发冲突、输入边界，以及退出后旧 access token 仍可用的显式测试。跨站 Cookie 配置按实际部署形态验收。
- [ ] 复验 worker 的重试、任务幂等与队列表升级流程。
- [ ] 补前端键盘、弱网、减少动效，以及长 PDF 的滚动性能走查。预览当前仍逐页绘制。
- [ ] 真实材料链路立项后验证文件持久化、处理状态、OCR 页码及坐标、人工核对结果的回显和权限隔离。单页营业执照范围待确认，后续多页 PDF 的页序、方向与可见区域另验。

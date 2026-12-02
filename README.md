# 合规审查智能体 V3

系统支持真实认证、单页营业执照识别和人工核对，并保留演示任务。前端基于 Vue 3、TypeScript、Element Plus 和 art-design-pro（ADP）。后端使用 FastAPI、PostgreSQL 18 和 Procrastinate。

前端导入的上游 ADP 基线为 `f3aaf58eec1a0e988f162352c33862327a484f95`，版权声明见 [frontend/LICENSE](frontend/LICENSE)。

## 功能与页面

项目使用 Hash 路由。访问时在路径前加 `#`，例如 `http://localhost:3006/#/tasks/new`。

| 路由 | 功能 |
| --- | --- |
| `/auth/login`、`/auth/register` | 登录、注册。服务端关闭注册后，登录页隐藏入口，直接访问注册页也会被拦截 |
| `/dashboard` | 工作台，显示全部、识别阶段、待人工核对、已完成四项统计及最近任务 |
| `/tasks` | 我的任务，支持企业名称、任务状态组合筛选 |
| `/tasks/new` | 先选业务类型，再选该业务下配置了营业执照的主体，上传单张 PNG 开始识别 |
| `/review-workbench` | 核对工作台入口，选择当前账号的营业执照任务 |
| `/tasks/:taskId/workbench` | 核对详情，可查看样例 PDF 或图片与模拟识别文字。侧栏高亮「核对工作台」 |
| `/tasks/:taskId/license` | 真实营业执照核对及完成结果。顶部进度卡可打开字段总览或切换专注模式 |
| `/system/configuration` | 配置管理员管理系统共用的业务规则 |

业务页均需登录。工作台、我的任务和核对工作台仅读取 PostgreSQL 中的当前账号营业执照任务。列表筛选和历史演示详情的样例数据按账号保存在 sessionStorage。上传、补录和字段核对操作见 [单页营业执照核对](docs/license-review.md)。

## 本地启动

### Docker Compose

在仓库根目录执行。需要修改开发端口或后端配置时，可先复制 `.env.example` 为根目录的 `.env`。

```bash
docker compose build backend
docker compose up -d
```

默认启动 PostgreSQL（宿主端口 5433）、迁移服务、API（8000）和队列 worker。迁移服务在数据库就绪后应用 Alembic 迁移并初始化队列表，完成后 API 与 worker 启动。迁移、API 和 worker 使用同一个本地 `v3-backend` 构建镜像。健康检查地址为 `http://localhost:8000/health`。

前端可用 Compose 的 `frontend` profile，或在本机启动。两种方式任选其一，默认访问端口为 3006。

```bash
docker compose --profile frontend up -d frontend
```

```bash
cd frontend
pnpm install --frozen-lockfile
pnpm dev
```

### 本机后端开发

使用 Python 3.12 和单独运行的 PostgreSQL。可在仓库根目录执行 `docker compose up -d db` 启动开发数据库。前端依赖安装和构建使用仓库验收过的 Node.js 24 和 pnpm 10。

```bash
cd backend
python3.12 -m venv .venv
.venv/bin/pip install -e '.[dev]'
cp ../.env.example .env
.venv/bin/alembic upgrade head
.venv/bin/python -m app.queue.setup
.venv/bin/uvicorn app.main:app --reload --port 8000
```

在另一终端的 `backend/` 目录执行 `.venv/bin/python -m app.queue.worker` 启动 worker。开发账号可用 `.venv/bin/python -m app.scripts.create_dev_user --email demo@example.com` 创建，固定初始密码 `Demo@12345` 仅用于开发。也可在注册开放时从页面注册。

## 配置与检查

| 配置 | 说明 |
| --- | --- |
| 根目录 `.env` | Compose 变量，模板为 [.env.example](.env.example) |
| `backend/.env` | 从 `backend/` 启动本机服务时读取，也可使用进程环境变量 |
| `DATABASE_URL`、`PROCRASTINATE_DATABASE_URL` | 业务库和队列的连接串，默认本地开发使用同一 PostgreSQL 数据库 |
| `JWT_SECRET`、`COOKIE_SECURE`、`ALLOWED_ORIGINS` | 部署时设置专用签名密钥、HTTPS Cookie 和允许的前端来源 |
| `REGISTRATION_ENABLED`、`PADDLE_OCR_TIMEOUT_SECONDS` | 注册与 OCR 等待时长的部署默认值，可由系统配置覆盖 |
| `frontend/.env*` | 版本库中的三份 Vite 配置均为公开参数。开发服务通过 `VITE_API_PROXY_URL` 转发 `/api`，可在被忽略的 `frontend/.env.development.local` 中覆盖开发代理 |

在 `frontend/` 执行 `pnpm lint` 与 `pnpm build`，生产产物写入 `frontend/dist/`。构建先做类型检查，因此自动导入声明 `frontend/src/types/import/auto-imports.d.ts` 随源码分发。升级相关依赖后检查生成结果。

在 `backend/` 执行 `.venv/bin/python -m pytest -q`。测试 fixture 会建库、迁移和清理测试表，默认使用 `compliance_test`，需要本机可访问的 PostgreSQL。测试无需运行 worker。

### 开发代理与营业执照 API

Compose 默认发布 API 到 8000。如果营业执照接口返回 404，检查当前 API 的 `/openapi.json` 是否包含 `/api/v1/license-tasks`，并从当前分支重建 Compose 镜像。若本机 Python API 实际运行于 8011，在被 Git 忽略的 `frontend/.env.development.local` 中设置 `VITE_API_PROXY_URL=http://127.0.0.1:8011` 后重启 Vite。代理可用时，未登录访问 Vite 的营业执照列表应返回 401。

### API 与 worker 的运行方式

- 使用 Compose 时，先停止旧 worker，从当前 checkout 构建镜像后再启动 API、迁移和 worker。部署顺序见上文。旧 worker 会抢占新任务，同一个数据库只运行同版本的 worker。
- 使用本机 Python 时，先执行 `docker compose stop worker`，再按本机启动顺序应用迁移并运行本机 API 与 worker。保留 Compose 的 PostgreSQL 即可。worker 启动前会检查队列表和营业执照队列字段，检查失败时先迁移及初始化队列表。
- 重新切回 Compose 前，先停止本机 worker，并核对开发代理目标与实际 API 端口。新版本需要 Alembic `20261202_0004`，以及同版本的 API 和 worker。

Vue Devtools 浮层在开发服务默认关闭。需要时可在同一文件设置 `VITE_ENABLE_DEVTOOLS=true` 后重启 Vite。生产构建不会加载该插件。

## 系统配置

升级时先执行 `alembic upgrade head`，再更新 API、worker 与前端。运行账户权限默认关闭。部署人员核对现有账号的用户 ID 后，可在 `backend/` 中执行：

```bash
.venv/bin/python -m app.scripts.config_admin grant --user-id 42
.venv/bin/python -m app.scripts.config_admin revoke --user-id 42
```

Compose 环境中使用 `docker compose exec backend python -m app.scripts.config_admin grant --user-id 42`。授权后刷新网页即可访问侧栏的「系统配置」。

如果已登录仍看不到入口，先查看当前站点 `GET /api/v1/user/info` 返回的 `id` 与 `canManageSystemConfiguration`。权限为 `false` 时，确认授权命令连接到当前 API 使用的数据库。配置接口返回 404 时，检查前端代理是否指向已包含系统配置路由的 API。

| 分类 | 项目与生效时间 |
| --- | --- |
| 账号与访问 | 自助注册开关对下一次请求生效 |
| 检查清单 | 业务类型 → 材料主体 → 材料类型 → 检查项。各层可增删及改名，检查项可排序及填写简介。配置了营业执照的组合才进入新建任务页 |
| 上传限制 | PNG 上传上限对后续新建生效 |
| OCR 识别 | 等待时长在每次识别开始时确定，处理中的任务沿用当前尝试的时长。自动方向校正适用于向服务商新提交的作业 |
| 人工核对 | 保存后立即用于所有待核对项。关掉开关可直接拒绝或标记缺失，填写更正值或补录时始终需要原因 |

检查清单默认包含一般授信-简单和一般授信-复杂。已有的平铺配置会转换为清单，历史任务保留创建时的业务和主体名称。清单和简介复用 PostgreSQL 配置存储。检查项行尾的简介图标可打开弹窗查看、新增、修改和删除简介，单条简介最多 8000 字符。弹窗先应用到草稿，再由配置页统一保存。当前任务可上传单页营业执照，公司章程、财务报表及其他材料条目可在清单中维护；清单简介可供后续识别使用。

页面可跨分类编辑后统一保存，支持逐次撤销草稿删除、放弃全部草稿及按项恢复默认。删除子树会在确认前显示下级节点数与对新建营业执照组合的影响。简介和检查项顺序保存在清单中，当前 OCR 和核对仍使用固定字段。恢复注册开关和等待时长时采用部署默认值。数据库连接串、JWT 密钥、Cookie、CORS、OCR 地址和令牌、worker 并发等仍由部署环境管理。工作区偏好通过页面右上角打开，按浏览器原有偏好存储方式生效。

## 工程文档

- [AGENTS.md](AGENTS.md) 说明协作规则和阅读顺序，[HANDOFF.md](HANDOFF.md) 记录当前状态和 API。
- [HANDOFF_CODE.md](HANDOFF_CODE.md) 定位代码入口，[TEST_TODO.md](TEST_TODO.md) 查验收和待测项，[DECISIONS.md](DECISIONS.md) 查设计取舍。

# 单页营业执照核对

在「新建任务」选择材料主体和业务档位，上传一张不超过 10 MB 的 PNG 营业执照。「开始识别」保存原图与任务，并投递 OCR 队列。识别后，工作台展示可追溯的识别值和六项核对点。接受保存识别值，拒绝只标记不认可该值。点击已选按钮可撤销该项决定，回到待核对。六项均有决定后，可点「完成核对」将结果写入业务字段。历史决定和完成记录保存在 `license_review_events`。

真实识别由 worker 使用 PaddleOCR 文件作业接口。设置 `PADDLE_OCR_TOKEN` 后，从仓库根目录启动 Compose 的 API 和 worker，以确保两个进程读取一致的超时设置。使用本地 Python 时，API 和 worker 可从根目录通过 `PYTHONPATH=backend` 启动以读取根目录的 `.env`。先应用 `20261201_0002` 迁移并确保 Procrastinate 队列表已初始化。

## API

以下接口均要求 Bearer 授权，并按账号检查任务归属。JSON 响应使用项目标准包络。

| 方法与路径 | 用途 |
| --- | --- |
| `GET /api/v1/license-tasks` | 当前账号的营业执照任务 |
| `PUT /api/v1/license-tasks/{id}` | 客户端提供 UUID，查询参数为 `subject`、`business`，请求体为原始 `image/png`。以同一 UUID 发送相同请求可安全重试 |
| `GET /api/v1/license-tasks/{id}` | 详情、OCR 值、决定、进度及版本号 |
| `GET /api/v1/license-tasks/{id}/image` | 执照原图，以 PNG 返回 |
| `POST /api/v1/license-tasks/{id}/retry` | 失败或中断后重新识别 |
| `PUT /api/v1/license-tasks/{id}/fields/{field}` | 提交当前 `revision` 和 `action`（`accept`、`reject` 或 `undo`） |
| `POST /api/v1/license-tasks/{id}/complete` | 提交当前 `revision`，六项均完成后将记录转为只读 |

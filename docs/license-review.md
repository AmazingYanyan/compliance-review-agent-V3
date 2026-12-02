# 单页营业执照核对

在「新建任务」选择材料主体和业务类型，按页面显示的大小上限上传一张 PNG 营业执照。可选组合来自系统配置的检查清单，仅显示已配置「营业执照」的业务和主体。默认上传上限为 10 MB。「开始识别」保存原图与任务，并投递 OCR 队列。识别后，工作台展示可追溯的识别值和六项核对点。接受保存识别值。待核对项可接受或拒绝。未提取到值的字段可拒绝以标记缺失。拒绝读取当前系统设置，开关关闭时可直接保存。先拒绝字段，再回到该项提交更正或补录，并填写原因。首次决定后定位下一待核对项，更正后留在当前字段。在核对区可用左右方向键切换字段，已决定项保留状态，点「撤销」可回到待核对并留在当前项。顶部进度卡集中展示任务状态和核对进度，可打开「全部核对项」或切换专注模式。短视口按需展开总览，桌面核对区可独立滚动。页脚显示剩余项数，全部六项已核对时可确认完成。正式结果入库后，核对页展示 OCR 原值与已记录的原因。历史决定和完成记录保存在 `license_review_events`。

真实识别由 worker 使用 PaddleOCR 文件作业接口。设置 `PADDLE_OCR_TOKEN` 后，从仓库根目录启动 Compose 的 API 和 worker。OCR 等待时长在任务开始识别时记录，重试时按同一时长判断当前尝试是否超时。使用本地 Python 时，API 和 worker 可从根目录通过 `PYTHONPATH=backend` 启动以读取根目录的 `.env`。先执行 `alembic upgrade head` 并确保 Procrastinate 队列表已初始化。切换运行方式前，停止旧 worker。

任务等待入队处理超过 5 分钟、当前队列作业异常终结，或识别超过当次配置上限加 60 秒时，列表或详情读取会同步任务为「识别失败」，并提示重新识别。正常识别时显示已用时与本次配置的等待上限。

## API

以下接口均要求 Bearer 授权，并按账号检查任务归属。JSON 响应使用项目标准包络。

| 方法与路径 | 用途 |
| --- | --- |
| `GET /api/v1/license-tasks` | 当前账号的营业执照任务 |
| `GET /api/v1/license-tasks/creation-options` | 业务类型、各业务下已配置营业执照的主体及 PNG 大小上限 |
| `PUT /api/v1/license-tasks/{id}` | 客户端提供 UUID，查询参数为 `subject`、`business`，请求体为原始 `image/png`。以同一 UUID 发送相同请求可安全重试 |
| `GET /api/v1/license-tasks/{id}` | 详情、OCR 值、决定、进度及版本号 |
| `GET /api/v1/license-tasks/{id}/image` | 执照原图，以 PNG 返回 |
| `POST /api/v1/license-tasks/{id}/retry` | 对达到失败条件的任务创建新尝试，并在事务内入队。仍在正常等待、识别中或已结束时返回 409 |
| `PUT /api/v1/license-tasks/{id}/fields/{field}` | 提交当前 `revision` 和 `action`（`accept`、`reject` 或 `undo`）。`reject` 可附带 `value` 与 `reason`。只有已拒绝字段可附带人工 `value`，且须填写 `reason`。当前系统配置启用原因必填时，直接拒绝也须填写 `reason` |
| `POST /api/v1/license-tasks/{id}/complete` | 提交当前 `revision`，六项均完成后将记录转为只读 |

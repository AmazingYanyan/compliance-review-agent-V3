# 单页营业执照核对

在「新建任务」选择材料主体和业务类型，按页面显示的大小上限上传一张 PNG 营业执照。选项及上传上限来自系统配置，默认上限为 10 MB。「开始识别」保存原图与任务，并投递 OCR 队列。识别后，工作台展示可追溯的识别值和六项核对点。接受保存识别值。拒绝时可填写更正值，未提取到值的字段可补录或标记缺失。填写人工值时始终需要原因，留空时按任务快照中的拒绝策略决定是否必填。保存成功后定位下一待核对项。在核对区可用左右方向键切换字段，点击已选按钮可撤销并留在当前项。页脚显示剩余项数，全部六项已核对时可确认完成。正式结果入库后可查看 OCR 原值、人工值与原因。历史决定和完成记录保存在 `license_review_events`。

真实识别由 worker 使用 PaddleOCR 文件作业接口。设置 `PADDLE_OCR_TOKEN` 后，从仓库根目录启动 Compose 的 API 和 worker。OCR 等待时长在任务开始识别时记录，重试时按同一时长判断当前尝试是否超时。使用本地 Python 时，API 和 worker 可从根目录通过 `PYTHONPATH=backend` 启动以读取根目录的 `.env`。先执行 `alembic upgrade head` 并确保 Procrastinate 队列表已初始化。

## API

以下接口均要求 Bearer 授权，并按账号检查任务归属。JSON 响应使用项目标准包络。

| 方法与路径 | 用途 |
| --- | --- |
| `GET /api/v1/license-tasks` | 当前账号的营业执照任务 |
| `GET /api/v1/license-tasks/creation-options` | 新建任务的材料主体、业务类型与 PNG 大小上限 |
| `PUT /api/v1/license-tasks/{id}` | 客户端提供 UUID，查询参数为 `subject`、`business`，请求体为原始 `image/png`。以同一 UUID 发送相同请求可安全重试 |
| `GET /api/v1/license-tasks/{id}` | 详情、OCR 值、决定、进度及版本号 |
| `GET /api/v1/license-tasks/{id}/image` | 执照原图，以 PNG 返回 |
| `POST /api/v1/license-tasks/{id}/retry` | 失败或中断后重新识别 |
| `PUT /api/v1/license-tasks/{id}/fields/{field}` | 提交当前 `revision` 和 `action`（`accept`、`reject` 或 `undo`）。`reject` 可附带 `value` 与 `reason`。填写 `value` 或任务启用原因必填时，必须提供 `reason` |
| `POST /api/v1/license-tasks/{id}/complete` | 提交当前 `revision`，六项均完成后将记录转为只读 |

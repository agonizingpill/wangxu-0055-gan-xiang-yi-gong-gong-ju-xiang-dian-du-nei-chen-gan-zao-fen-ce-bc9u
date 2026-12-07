# 干箱 · 义工工具箱电镀内衬干燥分层

河湾义修招募点在两个服务点周转工具箱。外层织物干了以后，箱底仍可能留有水分；泡棉和毡条曲线不可混用，临时称重不留签条又会遗漏。服务登记工具箱与物理衬盒，按同材台架参考解耦三通道干燥曲线，并结合现场双次复重和宽度复核签重新装箱。数据为合成演示。

| 角色 | 职责 |
|---|---|
| operator | 开干燥工单、收传感器包、提交分层和实重复秤 |
| admin | 录入衬盒与参考批、独立签复配 |
| viewer | 查看箱、参考批和装箱证据 |

1. 08:20 处理 `RIVER-BOX-04` 的 176 mm 毡衬槽。
2. 08:23 从 `LINER-CAB-12` 取 92.40 g 干态皮重的 `RIVER-F12`。
3. 08:30 称 105 g，建干燥工单，核对传感器包材质参数。
4. 08:48 运行 ICA，内芯尾段仍有湿度残余，继续干燥并另存曲线。
5. 09:04 新一轮内层估计合格，取天平两次复重。
6. 09:07 复重 92.80 g 和 92.96 g，保留秤单与传感器包编号。
7. 09:09 另一名主管核对闩签，恢复工具箱出借。

## 启动与调用

```sh
cp .env.example .env
docker compose config --quiet
docker compose up -d --build --wait
docker compose exec -T backend python -m scripts.seed_demo
```

`docker compose port gateway 80` 得到网关地址，`GET /health` 和 `GET /openapi.json` 查看服务。 `POST /auth/login` 收 `username`、`password` 并发 Bearer Token。演示 `admin`、`operator`、`viewer` 的密码依次为 `admin-wangxu-demo`、`operator-wangxu-demo`、`viewer-wangxu-demo`。

`GET /toolbox-inventory`、`GET /drying-references/felt` 查看库存及初始参考。 `POST /lining-runs` 开工，在子路径 `/sensor-packets` 上传、`/separation` 计算、`/reweighs` 复称，`/refit` 发回配。用 `GET /jobs/{id}` 看模型，`GET /lining-runs/{code}` 查随工案卷。

### 同炉毡衬配对

一炉毡衬盒的曲线没有盒号，但每个盒都记了干态皮重和进出炉毛重。`POST /furnace-batches` 收包：同一材质的台架参考用 FastICA 估出曲线首尾的总残水（面层与芯层相加），再与各盒的进炉残水、出炉残水配对，一盒一线。配对距离不超过 1 g 且明显优于次选时推荐盒号；重量接近（次选差距不足 0.2 g）或没有合格盒时留空，并记录缘由 `ambiguous_weights`、`no_unclaimed_box` 或 `no_box_within_tolerance`。留空的曲线要等义工 `POST /furnace-batches/{code}/claims` 认领并指定盒号，认领后才按曲线尾段峰值判 `dry`/`hold`；推荐曲线由义工按推荐盒号确认后同样判干湿。每次认领都会把余下未认领的曲线与未认领的盒重新配对；同一炉次内一条曲线和一个盒各自只能被认领一次，两站并发只允许一方成功。`GET /furnace-batches/{code}` 返回推荐、留空缘由、认领和曲线首尾残水，`GET /furnace-batches` 列出炉次。

| 组件 | 职责 |
|---|---|
| Python 3.12 / FastAPI | 内衬、复重和夹装放行 |
| NumPy / scikit-learn | FastICA、深层信号校准 |
| PostgreSQL | 箱、衬、参考、传感包和复配 |
| Redis / Nginx | 心跳和网关 |
| Docker Compose | 五服务运行 |

`.env.example` 定义端口、DB、JWT、数据开关，首次可覆盖 `DEMO_ADMIN_PASSWORD`、`DEMO_OPERATOR_PASSWORD`、`DEMO_VIEWER_PASSWORD`。关闭演示 seed 用 `SEED_DEMO=false`。本机在 `backend/` 安装依赖后用 `DATABASE_URL`、`REDIS_URL`、`JWT_SECRET`、`PROJECT_ID` 运行 `uvicorn main:app` 和 `python -m core.queue_worker`。

## 模型

在同一材质的参考批上对白化三通道做 FastICA，取与独立内芯参考称量绝对相关最大的成分，并将其线性映射到残水克数。参考不足、秩不够、内芯成分相关过低时拒绝推算。目标包最后三点最大残水预估不超过 1.2 g 才建议通过。同炉配对另用面层与芯层各自的独立成分求和得到曲线首尾总残水；尾段三点最大总残水不超过 1.2 g 才判干。复重要求两次差距不超过 0.3 g 且高读数减干皮重不超过 1.5 g。当前曲线、分层和秤单同包，另签闩号。旧包保留追溯。材质和秤复核枚举见 `backend/domain/contracts.py` 与迁移 010/030。MIT License，见 [LICENSE](LICENSE)。

## 目录结构

```text
├── backend/                    FastAPI 应用、业务处理和后台任务
│   ├── main.py                 应用入口，注册 API 路由并在启动时执行数据库迁移
│   ├── Dockerfile              构建 API 和 worker 共用的 Python 镜像
│   ├── requirements.txt        Python 依赖清单
│   ├── core/                   运行配置、权限、数据库、审计与任务队列
│   │   ├── config.py           读取数据库、Redis 和应用运行配置
│   │   ├── auth_routes.py      登录和身份查询接口
│   │   ├── jobs.py             后台任务入队与状态查询
│   │   └── queue_worker.py     从 PostgreSQL 取任务，执行后记录结果并更新 Redis 心跳
│   ├── domain/                 工具箱内衬、分层干燥曲线、复称与重新装箱
│   │   ├── routes.py           业务 API 的路由入口
│   │   ├── sensor_packets.py   接收三通道干燥测量数据
│   │   ├── component_model.py  把干燥曲线拆成各层的分量
│   │   ├── reweigh_slips.py    登记现场复称及签条
│   │   ├── furnace_pairing.py  同炉毡衬盒的无盒号曲线估残水、配对和义工认领
│   │   ├── furnace_routes.py   炉次收包、查询与认领接口
│   │   ├── toolbox_repair.py   核对内衬几何与测量后登记重新装箱
│   │   ├── tasks.py            为 worker 注册本项目的异步任务
│   │   └── seed.py             准备业务演示数据
│   ├── migrations/             按编号执行的 PostgreSQL 迁移，覆盖箱衬库存、干燥测量、复称和贴合记录
│   │   └── 001_core.sql        创建账号、审计事件和任务队列表
│   └── scripts/                演示环境初始化命令
│       └── seed_demo.py        初始化演示账号并导入业务样例
├── gateway/                    Nginx 网关配置
│   └── default.conf            转发 HTTP 请求到 API，并限制登录频率
├── .env.example                本地启动所需的环境变量示例
└── docker-compose.yml          编排网关、API、worker、PostgreSQL 与 Redis
```

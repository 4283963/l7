# 微服务日志根因分析系统 (Log Root Cause Analyzer)

针对微服务集群 stdout 打印的离线/实时日志根因分析工具。

## 系统架构

```
log-root-cause-analyzer/
├── backend/                   # Python 后端
│   ├── log_parser/            # 日志解析与模板提取模块
│   ├── api/                   # FastAPI 服务层
│   └── clickhouse/            # ClickHouse 存储层
└── frontend/                  # Vue3 可视化前端
```

## 核心功能

### 日志解析 (log_parser)
- 实时消费微服务 stdout 文本日志
- 基于 Levenshtein 编辑距离的在线增量聚类
- Word2Vec 语义相似度匹配（可选）
- 提炼日志模板 (Template)，存入 ClickHouse

### 服务调用拓扑 (api)
- 从日志中提取服务间调用关系
- WebSocket 实时推送拓扑变化
- 5xx 级联报错链路高亮

### 可视化 (frontend)
- AntV G6 服务调用拓扑图
- ECharts 实时错误趋势图
- 日志模板浏览器

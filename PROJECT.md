# 项目结构

## deepseek

```markdown
quant-trading-system/
├── backend/
│   ├── core/                       # 交易引擎
│   │   └── engine.py               # DeepSeek OpenAPI 封装
│   ├── data/                       # 数据管理器
│   │   ├── data_manager.py         # 数据管理
│   ├── trading/                    # 交易Broker
│   │   ├── broker.py               # 交易Broker
│   ├── llm/                        # 决策器
│   │   ├── decision_maker.py       # DeepSeek决策器
│   ├── risk/                       # 风险管理
│   │   ├── risk_manager.py         # 风险管理
│   ├── config/                     # 配置管理
│   │   ├── settings.py             # 全局配置（LLM、数据源、交易）
│   └── main.py
├── frontend/
│   ├── src/
│   ├── public/
│   └── package.json
└── README.md
```

## tongyi

```markdown
ai-trading-system/
├── backend/                     # Python 后端（FastAPI + 可配置量化平台）
│   ├── .env.example
│   ├── requirements.txt
│   ├── config/
│   │   ├── __init__.py
│   │   ├── settings.py          # 全局配置（LLM、数据源、交易）
│   │   └── trading_platform.py  # 量化平台抽象与实现
│   ├── data/
│   │   ├── __init__.py
│   │   ├── market_data.py       # 行情（Tushare + 新浪）
│   │   ├── news_sources.py      # 新闻（新浪 + 和讯 + 东方财富）
│   │   ├── financial_reports.py # 财报（巨潮资讯爬虫）
│   │   └── sentiment.py         # 情绪评分
│   ├── ai/
│   │   ├── __init__.py
│   │   ├── prompt_builder.py    # 参考 nof1.ai 的提示词模板
│   │   └── deepseek_client.py   # DeepSeek OpenAPI 封装
│   ├── core/
│   │   ├── __init__.py
│   │   └── trading_engine.py    # 决策+执行引擎
│   ├── api/
│   │   └── main.py              # FastAPI：REST + WebSocket
│   └── main.py                  # 启动入口
│
└── frontend/                    # 独立前端（React + TS + Vite）
    ├── public/
    ├── src/
    │   ├── components/
    │   │   ├── AccountPanel.tsx
    │   │   ├── TradeLog.tsx
    │   │   ├── AIDecisionTrace.tsx
    │   │   └── RealTimePrice.tsx
    │   ├── services/
    │   │   └── websocket.ts
    │   ├── App.tsx
    │   └── main.tsx
    ├── index.html
    ├── package.json
    └── tsconfig.json
```

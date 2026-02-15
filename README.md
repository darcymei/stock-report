# 股票交易收益计算器

一个用于计算股票交易已实现收益的 Web 应用，支持上传 Excel 交易数据，按时间范围计算收益。

## 功能特点

- 📊 **Excel 数据导入** - 支持拖拽上传，自动解析中英文列名
- 📈 **两种计算方法**
  - FIFO (先进先出) - 先买入的股票先卖出
  - 加权平均成本 - 按平均持仓成本计算
- 📅 **日期筛选** - 支持按时间范围计算特定期间的收益
- 💹 **详细报表** - 按股票显示买入/卖出明细、手续费、已实现收益

## 快速开始

### 安装依赖

```bash
pip install -r requirements.txt
```

### 启动服务

```bash
python3 run.py
```

访问 http://localhost:8000

## Excel 数据格式

| 列名 | 英文名 | 类型 | 必填 | 说明 |
|------|--------|------|------|------|
| 日期 | date | datetime | ✅ | 交易日期 |
| 股票代码 | symbol | string | ✅ | 如 600519, 000858 |
| 股票名称 | name | string | ✅ | 如 贵州茅台 |
| 交易所 | exchange | string | | SH/SZ |
| 数量 | quantity | int | ✅ | 交易股数 |
| 单价 | price | float | ✅ | 每股价格 |
| 买卖标识 | action | string | ✅ | 买入/卖出 或 BUY/SELL |
| 费用 | fee | float | | 手续费 |
| 货币 | currency | string | | 默认 CNY |
| 总金额 | total | float | | 交易总额（含手续费） |

### 总金额说明

- **买入**: 总金额 = 数量 × 单价 + 手续费
- **卖出**: 总金额 = 数量 × 单价 - 手续费

如果提供了总金额字段，系统会直接使用该值，不再单独计算手续费。

## 计算方法说明

### FIFO (先进先出)

按买入时间顺序，先买入的股票先卖出。适合追踪每笔交易的实际收益。

```
卖出收益 = 卖出金额 - 最早买入批次的成本
```

### 加权平均成本

每次买入后重新计算平均持仓成本，卖出时按平均成本计算收益。

```
平均成本 = 总持仓成本 / 总持仓数量
卖出收益 = 卖出金额 - 卖出数量 × 平均成本
```

## API 接口

| 接口 | 方法 | 说明 |
|------|------|------|
| `/api/upload` | POST | 上传 Excel 文件 |
| `/api/calculate` | POST | 计算收益 |
| `/api/transactions` | GET | 获取交易列表 |
| `/api/summary` | GET | 获取数据汇总 |
| `/api/sample` | GET | 获取数据格式示例 |

## 技术栈

- **后端**: FastAPI + Pandas
- **前端**: Bootstrap 5 + 原生 JavaScript
- **Excel 解析**: openpyxl

## 项目结构

```
stock-report/
├── app/
│   ├── main.py           # FastAPI 路由
│   ├── models.py         # 数据模型
│   ├── calculator.py     # 收益计算核心
│   └── excel_parser.py   # Excel 解析
├── static/
│   ├── css/style.css
│   └── js/app.js
├── templates/
│   └── index.html
├── requirements.txt
└── run.py
```

## License

MIT

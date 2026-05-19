# Legionella Water Temp Sentry - 退伍军人症水温先行预警系统

## 项目简介

退伍军人症水温先行预警系统 — 接入感温龙头 IoT 时序数据，在军团菌繁殖温度区间（20-45°C）建立 EWMA 控制图，在水系统异常升温时提前预警后勤和感控科，防止军团菌爆发。

## 核心模块

- **Python 数据适配层**：IoT 模拟 / 真实 MQTT/Modbus 数据源接入
- **SPC/EWMA 分析引擎**：指数加权移动平均控制图，检测温度漂移
- **告警规则引擎**：多级告警（Info/Warning/Critical）
- **CLI 接口**：命令行分析工具
- **HTML 可视化看板**：温度时序图 + EWMA 控制图 + 告警时间线

## 技术栈

- Python 3.11+
- pandas / numpy（数据处理）
- matplotlib（可视化）
- rich（彩色终端输出）
- fastapi / uvicorn（可选 API 服务）

## 安装

```bash
# 克隆项目
git clone <repository-url>
cd legionella-water-temp-sentry

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt
```

## 使用方法

### CLI 分析

```bash
# 基本分析
python -m src.cli --input data/sample_readings.csv --lambda 0.2 --l-limit 2.5

# 输出 JSON 格式
python -m src.cli --input data/sample_readings.csv --lambda 0.2 --l-limit 2.5 --output-format json

# 导出 Excel 报告
python -m src.cli --input data/sample_readings.csv --lambda 0.2 --l-limit 2.5 --export-excel
```

### 参数说明

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `--input` | 输入 CSV 文件路径 | 必需 |
| `--lambda` | EWMA 平滑系数 | 0.2 |
| `--l-limit` | 控制限系数 | 2.5 |
| `--output-format` | 输出格式 (text/json) | text |
| `--severity-filter` | 告警级别过滤 | all |
| `--sensor-filter` | 传感器 ID 过滤 | all |

### 生成示例数据

```bash
python -m src.data_simulator
```

## 项目结构

```
legionella-water-temp-sentry/
├── README.md
├── requirements.txt
├── .gitignore
├── buymeacoffee.png
├── src/
│   ├── __init__.py
│   ├── data_simulator.py    # IoT 数据模拟
│   ├── ewma_engine.py       # EWMA 控制图引擎
│   ├── alert_engine.py      # 告警规则引擎
│   ├── cli.py               # CLI 主程序
│   └── html_reporter.py     # HTML 报告生成
├── data/                    # 数据目录
├── tests/                   # 测试目录
└── docs/                    # 文档目录
```

## EWMA 控制图说明

EWMA（指数加权移动平均）控制图适用于检测持续的小幅漂移，特别适合军团菌温度监控场景：

- **目标值**：冷水系统 20°C，热水系统 50°C
- **控制限**：UCL/LCL 基于历史数据计算
- **Lambda**：平滑系数，越小对历史数据越敏感（推荐 0.2）

## 告警级别

| 级别 | 温度范围 | 说明 |
|------|----------|------|
| Info | < 20°C | 低温告警（注意防冻） |
| Warning | 20-45°C | 军团菌繁殖区间 |
| Critical | > 45°C | 高温告警（烫伤风险） |

## 开发

```bash
# 运行测试
pytest tests/ -v

# 代码格式化
ruff format .
ruff check .

# 生成覆盖率报告
pytest --cov=src --cov-report=html
```

## 许可证

MIT License

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
# coze-ad-roi-automation
针对广告数据分析人工依赖度高、异常定位慢的痛点，基于 Coze 工作流与 LLM 搭建了广告 ROI 自动化分析 AI Agent。系统实现了从数据解析、指标计算、Z-score 异常检测到渠道归因与报告生成的全流程闭环，将分析响应时间缩短至 1 分钟以内。

---

## 📊 项目背景与业务痛点 (Situation)

在日常广告投放与效果分析中，传统模式面临以下三大核心痛点：
* **效率低下**：数据拉取、指标计算与多维对齐依赖人工，耗时费力。
* **均值掩盖效应**：大盘指标看似平稳（无异常），但往往掩盖了局部渠道的隐性亏损或过度集中风险。
* **归因滞后**：缺乏实时异常捕捉与多维度下钻机制，无法快速定位波动根因（如 CTR/CVR 下滑）。

---

## 🎯 核心目标与任务设计 (Task)

构建一套多路分支的自动化分析系统，核心实现：
1. **全链路数据治理**：自动化完成原始数据的清洗与电商核心衍生指标计算。
2. **统计学异常检测**：引入 **Z-score 算法**（结合置信区间）实现客观的月度 ROI 异常判定。
3. **条件智能分流（IF 节点）**：
   * **分支 A（异常路径）**：当触发波动时，自动下钻至渠道、指标根因，并驱动 LLM 生成结构化业务洞察。
   * **分支 B（无异常路径）**：当大盘平稳时，进行“隐藏风险”扫描（防范均值掩盖及渠道集中度过高风险）。

---

## ⚙️ 系统架构与执行过程 (Action)

本项目采用经典的分层 Agent 架构，代码与提示词资产已完整归档：
<img width="2622" height="870" alt="image" src="https://github.com/user-attachments/assets/6d86a33e-d675-4d33-93f5-6e6ddc064c92" />


### 1. 数据资产与清洗层 (`nodes/01_data_cleaner.py`)
* **功能**：处理原始广告数据（`date` / `channel` / `spend` / `impressions` / `clicks` / `conversions` / `revenue` 等）。
* **衍生指标**：自动化计算核心商业指标：`CTR`（点击率）、`CVR`（转化率）、`CPM`（千次曝光成本）、`CPA`（单次转化成本）、`AOV`（客单价）、`ROI`（投资回报率）。

### 2. 多维聚合与统计异常检测层 (`nodes/02_` & `03_`)
* **月度聚合 (`02_monthly_agg.py`)**：按时间（Month）与渠道进行多维上卷，生成基线趋势数据。
* **Z-score 异常检测 (`03_roi_anomaly_detector.py`)**：基于滚动均值与标准差计算偏离度：
  * $\vert{}Z\vert{} > 1.65$（约 10% 概率）➔ 轻度波动，标记关注。
  * $\vert{}Z\vert{} > 1.96$（约 5% 概率）➔ 显著异常，触发二级报警，排查前/后端漏斗。
  * $\vert{}Z\vert{} > 2.58$（约 1% 概率）➔ 极端异常，触发一级熔断报警。

### 3. 双向决策分流系统 (`nodes/04a_` & `04b_`)
* **分支 A - 异常路径 (`04a_root_cause_drilldown.py` + Prompt 01)**：
  * 下维度拆解异常月份的渠道贡献度。
  * 驱动大模型输出：*异常概览、渠道归因、业务结论、优化建议*。
* **分支 B - 风险扫描路径 (`04b_channel_risk_analyzer.py` + Prompt 02/03)**：
  * **风险规则**：监控单渠道收入占比是否超过 60%（收入过度集中）。
  * 驱动大模型输出：*结构性风险、掩盖效应分析、防范建议*。

### 4. 提示词工程与抗幻觉对齐 (`prompt/`)
* 摒弃“自由发散式”生成，在 Prompt 中严格加入：
  * **角色设定**：资深广告投放数据分析师。
  * **数据约束**：强绑定输入变量（如 `{{baseline}}`、`{{breakdown}}`），严禁凭空编造。
  * **结构输出**：规定“结论先行、数据驱动、Markdown 格式化输出”。

---

## 🚀 数据模拟输出 (Result)
工作流运行后，最终输出的结构化业务洞察报告样例如下：
<img width="2660" height="874" alt="image" src="https://github.com/user-attachments/assets/7aacaa8a-d238-496d-baa3-a948d8717802" />

<img width="1270" height="1070" alt="image" src="https://github.com/user-attachments/assets/b1fedaf0-87df-4db7-8220-83f31079a2fc" />
<img width="1278" height="974" alt="image" src="https://github.com/user-attachments/assets/e4bee4fe-0097-470f-b36c-ca3f14e0e001" />
<img width="1276" height="996" alt="image" src="https://github.com/user-attachments/assets/a588b600-9024-4108-924f-75e0a9e99145" />
<img width="1276" height="698" alt="image" src="https://github.com/user-attachments/assets/1337d858-4f76-475d-9ccf-2d6a832b2632" />

---

## 🚀 项目成果与价值 (Result)

通过搭建该自动化 Agent 系统，实现了：
* **时效质变**：将原本数小时的人工复盘链路，压缩至工作流秒级响应。
* **深度突破**：兼顾了“显性异常归因（路径 A）”与“隐性风险预警（路径 B）”，大幅提升了广告投放的精细化运营与风险阻断能力。

---

## 📂 仓库目录结构

```text
├── data/                          # 基础测试数据集与生成脚本
│   ├── ad_roi_data.csv            
│   ├── ad_roi_data.xlsx           
│   └── generate_data.py           
│
├── nodes/                         # Coze Python 核心脚本节点
│   ├── 01_data_cleaner.py         # 数据清洗与衍生指标计算
│   ├── 02_monthly_agg.py          # 月度多维指标聚合
│   ├── 03_roi_anomaly_detector.py # Z-score 统计异常检测
│   ├── 04a_root_cause_drilldown.py# 异常状态下钻分析
│   └── 04b_channel_risk_analyzer.py# 正常状态风险识别
│
└── prompt/                        # 大模型提示词工程模板
    ├── 01_anomaly_llm_prompt.md   # 异常深度解读与归因提示词
    ├── 02_risk_warning_prompt.md  # 隐性风险预警提示词
    └── 03_routine_broadcast_prompt.md # 常规业务播报提示词
---



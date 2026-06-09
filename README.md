# 职位智能评估器-AI Job Evaluator

> 这是一个基于 Claude API 的职位评分AI Agent
它能自定义你的职位偏好,根据你的简历和结构化的评分标准进行自动打分推荐。
从工程上对抗LLM输出的不确定性，让它成为你求职路上最得力的助手。

## 这个项目解决什么问题

求职是高度个性化的决策。
一个职位是否适合一个人，除了技能和行业经验，还高度取决于个人背景，工作方式和发展计划...
然而，招聘网站大多只能依赖职位名称、地点、工作年限等内容进行粗筛，导致求职效率低下。
LLM能阅读JD后进行更深的语义判断,但它**不可靠**——会幻觉、会算错、会因为prompt细节给出截然不同的判断。

**How might we**：**用工程化方式，让 LLM 真正理解你想要的职位，成为一个可信赖的求职评分助手？**

[![Python 3.12+](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/downloads/)
[![Claude API](https://img.shields.io/badge/LLM-Claude%204.5%20Opus-purple.svg)](https://www.anthropic.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

---

## 核心特性

### 🎯 真正个性化的评分
- **依据候选人简历**：教育、经历、技能、差异化、雷点等，用JSON配置
- **评分 Rubric 五维度**：角色契合度、行业匹配、企业质量、差异化机会、薪资
- **一键调整偏好**：每个维度有明确的分档和权重,可一键调整

### 🛡️ 对抗 LLM 不确定性的工程机制
- **Verification 字段**:LLM 评分前必须先抄写 JD 关键事实(公司、城市、薪资),防止幻觉。
同时这个字段也是给开发者或用户的debug窗口，一眼能看出 LLM 是不是真的在读 JD。
- **代码修正算术**:LLM 给出维度分数,**总分由代码加总**——避免LLM算术错误
- **Token 用量追踪**:实时统计成本,显示本次消耗和累计消耗

### 🔧 工程化的项目结构
- **配置与代码分离**:Profile 改一处不影响 Prompt,Prompt 改一处不影响代码
- **Prompt 模板化**:`{USER_PROFILE_JSON}`、`{RUBRIC_JSON}`、`{JD_TEXT}` 三个占位符,运行时注入
- **统一的 LLM 调用工具**:封装函数,提供给所有模块复用

---

## 评分结果示例
```
🔍 LLM 引用的 JD 关键事实:
company            字节跳动
city               上海
role title         AI 产品经理(应届/校招)
salary text        20-30k·15薪
seniority text     应届生 / 0-1 年

🎯 总分:98 / 100

💬 推荐理由:
字节 AI 产品经理校招岗,职责以 PM 策略工作为核心,JD 加分项几乎为
候选人量身定制(服务设计背景、跨文化、复合背景、AI 工具经验),
薪资优秀,强烈推荐。

📊 分维度得分:
role_fit             34
industry_match       25
company_quality      19
differentiation      10
salary               10

✨ 优势:
JD 明确欢迎服务设计 / 用户研究背景
加分项直接点名跨文化 + 复合背景
字节头部大厂 + AI 核心赛道

⚠️  关注点:

字节竞争激烈,简历筛选通过率低
内部工具产品方向,后续转 C 端可能需额外积累

🚩 命中的红旗:(无)

❓ 信息缺口:
? 加班情况
? 团队规模与汇报对象

📨 投递难度:very_hard
原因:字节 AI 产品校招竞争极其激烈

🔧 检测到 LLM 算术错误:原值 91 → 修正为 98

📊 本次累计:
输入 tokens:5046
输出 tokens:487
总成本:$0.1122
```
---

## 快速开始

### 1. 环境要求

- Python 3.12+
- [uv](https://docs.astral.sh/uv/)(推荐)或 pip
- Anthropic API key([获取地址](https://console.anthropic.com/))

### 2. 克隆 + 安装

```bash
git clone https://github.com/<your-username>/ai-job-evaluator.git
cd ai-job-evaluator
uv sync
```

### 3. 配置你的 API key

创建 `.env`:

```bash
ANTHROPIC_API_KEY=sk-ant-...
```

### 4. 配置你的个人 Profile

复制模板:

```bash
cp config/user_profile.template.json config/user_profile.json
```

打开 `config/user_profile.json`,**按字段说明填写你的真实信息**(教育、经历、技能、目标行业等)。

### 5. 自定义评分规则

如果默认 Rubric 不符合你的求职偏好,编辑 `config/rubric.json`——五维度权重、分档、红旗清单都可以自定义。

### 6. 运行评分

```bash
uv run python scripts/score_one_jd.py
```

把你想评估的 JD 文本贴进 `scripts/score_one_jd.py` 里的 `TEST_JD` 变量,运行后会看到完整评分报告。

---

## 作者留言-未来计划

作者做这个项目的初衷是方便自己求职进行职位筛选,
下一步计划是引入用户满意度来实现反馈闭环:用户标注"投了" / "不合适",反向影响评分机制
未来希望可以推出浏览器插件或者应用来降低使用门槛和复杂性。

制作这个agent让我获得很多心得：
- AI 产品的核心挑战是什么
- 怎样的工程机制能让 AI 产品变得稳定和可信
- 一个 AI产品PM 该如何在"用户问题"和"技术约束"之间做产品决策

希望可以帮到你。

---

## 贡献

欢迎任何形式的贡献——bug 报告、功能建议、PR 都好。

如果你想 fork 这个项目给自己用:

1. 复制 `config/user_profile.template.json` 为 `config/user_profile.json`
2. 按字段说明填写你的简历信息
3. 根据需要调整 `config/rubric.json` 的权重
4. 运行 `scripts/score_one_jd.py` 看效果

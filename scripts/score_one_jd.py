
# 评分一条 JD - 端到端组装测试
# 用法:'uv run python scripts\score_one_jd.py'

"""
这个脚本会:
1. 加载 user Profile(config/user_profile.json)
2. 加载评分 Rubric(config/rubric.json)
3. 加载 Prompt 模板(prompts/prompt_b_match_eval.txt)
4. 填入测试用的 JD 文本
5. 调 Claude 评分
6. 打印结构化结果
"""

import json
from pathlib import Path

from src.utils.llm import call_claude_json, print_usage_summary


# ============================================================
# 配置:项目根目录定位
# ============================================================

# 当前脚本的位置 → 项目根目录
# __file__ 是当前 .py 文件的路径
# .parent.parent 表示"上一层的上一层"——也就是项目根
PROJECT_ROOT = Path(__file__).parent.parent

CONFIG_DIR = PROJECT_ROOT / "config"
PROMPTS_DIR = PROJECT_ROOT / "prompts"


# ============================================================
# 测试用 JD(临时硬编码,后面会从数据库读)
# ============================================================

TEST_JD = r"""
【职位名称】AI产品经理(应届/校招)
【公司】字节跳动
【工作地点】上海
【薪资】20-30k·15薪
【学历要求】本科及以上
【工作经验】应届生 / 0-1 年

【岗位职责】
1. 负责字节内部 AI 工具产品的需求挖掘、产品设计与功能规划
2. 与算法、设计、研发紧密协作,推动产品从 0 到 1 的落地
3. 深入了解用户场景,通过用户研究和数据分析持续迭代产品体验
4. 跟踪行业 AI 产品趋势,提出产品策略建议
5. 跨团队协作,推动复杂项目的落地

【任职要求】
1. 本科及以上学历,产品 / 设计 / 计算机相关专业优先
2. 对 AI 产品有热情,熟悉主流 LLM 工具(ChatGPT、Claude 等)
3. 优秀的逻辑思维和沟通能力,具备一定的数据分析能力
4. 有相关实习经验、跨学科背景或服务设计 / 用户研究背景者优先
5. 中英文流利,能与海外团队协作者优先

【加分项】
- 有 AI 工具实际产品设计或开发经验
- 跨文化背景或海外学习 / 工作经验
- 复合背景(设计 + 技术 / 商科等)
"""


# ============================================================
# 辅助函数
# ============================================================

def load_json(path: Path) -> dict:
    """读取 JSON 文件,返回字典。"""
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def load_text(path: Path) -> str:
    """读取纯文本文件,返回字符串。"""
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def build_prompt(profile: dict, rubric: dict, jd_text: str) -> str:
    """组装最终的 prompt:把模板里的占位符替换成实际内容。"""
    template = load_text(PROMPTS_DIR / "prompt_b_match_eval.txt")
    
    # 把 JSON 字典格式化成漂亮的字符串(缩进 2 格)
    profile_str = json.dumps(profile, ensure_ascii=False, indent=2)
    rubric_str  = json.dumps(rubric,  ensure_ascii=False, indent=2)
    
    return template \
        .replace("{USER_PROFILE_JSON}", profile_str) \
        .replace("{RUBRIC_JSON}",       rubric_str) \
        .replace("{JD_TEXT}",           jd_text)


def pretty_print_result(result: dict):
    """把评分结果打印得人类可读。"""
    print("\n" + "=" * 60)
    print("📋 评分结果")
    print("=" * 60)

    # 打印 verification(LLM 引用的 JD 关键事实)
    verification = result.get("verification", {})
    if verification:
        print("\n🔍 LLM 引用的 JD 关键事实:")
        for key, value in verification.items():
            label = key.replace("jd_", "").replace("_", " ")
            print(f"   {label:<18} {value}")
    
    if not result.get("passed_hard_filter"):
        print("❌ 硬筛失败")
        for reason in result.get("fail_reasons", []):
            print(f"   - {reason}")
        return
    
    print(f"\n🎯 总分:{result['total_score']} / 100")
    print(f"\n💬 推荐理由:\n   {result['one_line_why']}")
    
    print("\n📊 分维度得分:")
    for dim, score in result["dimension_scores"].items():
        print(f"   {dim:<20} {score}")
    
    print("\n✨ 优势:")
    for s in result.get("strengths", []):
        print(f"   + {s}")
    
    print("\n⚠️  关注点:")
    for c in result.get("concerns", []):
        print(f"   - {c}")
    
    red_flags = result.get("red_flags_detected", [])
    if red_flags:
        print("\n🚩 命中的红旗:")
        for r in red_flags:
            print(f"   ! {r}")
    else:
        print("\n🚩 命中的红旗:(无)")
    
    info_gaps = result.get("info_gaps", [])
    if info_gaps:
        print("\n❓ 信息缺口:")
        for g in info_gaps:
            print(f"   ? {g}")
    
    print(f"\n📨 投递难度:{result.get('application_difficulty', 'N/A')}")
    print(f"   原因:{result.get('difficulty_reason', '')}")
    print("\n" + "=" * 60)

def recompute_total_score(result: dict) -> int:
    """
    根据 dimension_scores 重新计算总分,覆盖 LLM 可能算错的值。
    
    LLM 偶尔会把维度分加错,代码自己算确保准确。
    """
    scores = result.get("dimension_scores", {})
    return sum(scores.values())

# ============================================================
# 主流程
# ============================================================

def main():
    print("🚀 开始评分一条 JD...\n")
    
    # 1. 加载配置
    print("📂 加载配置文件...")
    profile = load_json(CONFIG_DIR / "user_profile.json")
    rubric  = load_json(CONFIG_DIR / "rubric.json")
    print("   ✅ user_profile.json")
    print("   ✅ rubric.json")
    
    # 2. 组装 prompt
    print("\n🔧 组装 prompt...")
    prompt = build_prompt(profile, rubric, TEST_JD)
    print(f"   ✅ Prompt 长度:{len(prompt)} 字符")
    
    # 3. 调用 Claude(并自动解析 JSON)
    print("\n📡 调用 Claude 评分中...(这会花 10-30 秒)")
    result = call_claude_json(prompt)

    # 后处理:修正 LLM 算错的总分
    if result.get("passed_hard_filter"):
        recomputed = recompute_total_score(result)
        if recomputed != result["total_score"]:
            print(f"\n🔧 检测到 LLM 算术错误:"
                  f"原值 {result['total_score']} → 修正为 {recomputed}")
            result["total_score"] = recomputed
    
    # 4. 打印结果
    pretty_print_result(result)
    
    # 5. 打印本次成本
    print()
    print_usage_summary()


if __name__ == "__main__":
    main()
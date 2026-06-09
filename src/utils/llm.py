"""
Claude API 调用工具
提供统一的 Claude 调用接口,所有需要调 LLM 的地方都用 call_claude()。

主要功能:
- 统一的调用接口
- 自动重试(网络偶发问题)
- Token 用量与成本追踪
- 可选的 JSON 解析
"""

import os
import json
import time
from anthropic import Anthropic, APIError
from dotenv import load_dotenv

# ============================================================
# 初始化
# ============================================================

load_dotenv()

# 全局唯一的 client 实例(不需要每次新建)
_client = Anthropic()

# 模型常量——以后想换模型,改这里一次就行
MODEL_OPUS = "claude-opus-4-5"        # 强模型,用于评分
MODEL_HAIKU = "claude-haiku-4-5"      # 快模型,用于解析

# 模型价格(美元 / 百万 tokens),用于成本估算
PRICES = {
    MODEL_OPUS:  {"input": 15.0, "output": 75.0},
    MODEL_HAIKU: {"input": 1.0,  "output": 5.0},
}

# 累计成本追踪(模块级变量)
_total_input_tokens = 0
_total_output_tokens = 0
_total_cost_usd = 0.0


# ============================================================
# 核心调用函数
# ============================================================

def call_claude(
    user_prompt: str,
    system_prompt: str = "",
    model: str = MODEL_OPUS,
    max_tokens: int = 4096,
    max_retries: int = 3,
) -> str:
    """
    调用 Claude,返回文本回复。

    参数:
        user_prompt:  用户消息内容(必填)
        system_prompt: 系统角色设定(可选)
        model:        模型 ID,默认 Opus
        max_tokens:   最多生成多少 token,默认 4096
        max_retries:  网络失败时的最大重试次数,默认 3

    返回:
        Claude 回复的纯文本字符串
    """
    global _total_input_tokens, _total_output_tokens, _total_cost_usd

    # 构造请求参数
    kwargs = {
        "model": model,
        "max_tokens": max_tokens,
        "messages": [{"role": "user", "content": user_prompt}],
    }
    if system_prompt:
        kwargs["system"] = system_prompt

    # 带重试的调用
    last_error = None
    for attempt in range(1, max_retries + 1):
        try:
            response = _client.messages.create(**kwargs)
            break  # 成功了,跳出重试循环
        except APIError as e:
            last_error = e
            wait_seconds = 2 ** attempt  # 指数退避:2、4、8 秒
            print(f"⚠️  调用失败(第 {attempt} 次),{wait_seconds} 秒后重试:{e}")
            time.sleep(wait_seconds)
    else:
        # 重试全部失败,抛出最后一次的异常
        raise RuntimeError(f"调用 Claude 失败 {max_retries} 次") from last_error

    # 统计 token 用量与成本
    input_tokens = response.usage.input_tokens
    output_tokens = response.usage.output_tokens
    cost_usd = _calculate_cost(model, input_tokens, output_tokens)

    _total_input_tokens += input_tokens
    _total_output_tokens += output_tokens
    _total_cost_usd += cost_usd

    # 取出回复文本
    reply = response.content[0].text
    return reply


def call_claude_json(
    user_prompt: str,
    system_prompt: str = "",
    model: str = MODEL_OPUS,
    max_tokens: int = 4096,
) -> dict:
    """
    调用 Claude 并把回复解析为 JSON 字典返回。

    适合 prompt 明确要求 LLM 输出 JSON 的场景。
    会自动处理 LLM 偶尔加 markdown 代码围栏的情况。

    返回:
        解析后的 Python 字典

    抛出:
        ValueError:LLM 输出无法解析为 JSON
    """
    raw_reply = call_claude(user_prompt, system_prompt, model, max_tokens)

    # 防御性清理:有时 LLM 会加 ```json ... ``` 代码围栏
    cleaned = raw_reply.strip()
    if cleaned.startswith("```"):
        # 去掉开头的 ```json 或 ```
        cleaned = cleaned.split("\n", 1)[1] if "\n" in cleaned else cleaned[3:]
        # 去掉结尾的 ```
        if cleaned.endswith("```"):
            cleaned = cleaned[:-3]
        cleaned = cleaned.strip()

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError as e:
        # 解析失败时,把原文打印出来便于排查
        print("❌ JSON 解析失败,原始输出:")
        print(raw_reply)
        raise ValueError(f"LLM 输出无法解析为 JSON: {e}") from e


# ============================================================
# 内部辅助函数
# ============================================================

def _calculate_cost(model: str, input_tokens: int, output_tokens: int) -> float:
    """按模型价格计算单次调用成本(美元)。"""
    price = PRICES.get(model)
    if not price:
        return 0.0
    return (
        input_tokens  * price["input"]  / 1_000_000
        + output_tokens * price["output"] / 1_000_000
    )


# ============================================================
# 公开的统计接口
# ============================================================

def get_usage_summary() -> dict:
    """获取本次运行的累计 token 用量与成本。"""
    return {
        "total_input_tokens":  _total_input_tokens,
        "total_output_tokens": _total_output_tokens,
        "total_cost_usd":      round(_total_cost_usd, 4),
    }


def print_usage_summary():
    """打印本次运行的累计用量,适合脚本结束时调用。"""
    s = get_usage_summary()
    print(
        f"📊 本次累计:",
        f"   输入 tokens:{s['total_input_tokens']}",
        f"   输出 tokens:{s['total_output_tokens']}",
        f"   总成本:${s['total_cost_usd']}",
        sep="\n",
    )
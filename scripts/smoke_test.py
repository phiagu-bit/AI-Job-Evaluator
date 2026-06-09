"""冒烟测试 - 第三版:用 llm.py 工具调用"""

from src.utils.llm import call_claude, print_usage_summary

reply = call_claude("用一句话介绍你自己,中文回答。")
print(f"💬 Claude 说:{reply}\n")

print_usage_summary()
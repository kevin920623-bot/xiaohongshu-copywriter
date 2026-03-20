import json
import anthropic
from config import load_config, get_prompts_dir


def _load_review_prompt() -> str:
    """加载审核 prompt"""
    path = get_prompts_dir() / "review_prompt.md"
    return path.read_text(encoding="utf-8")


def review_copy(copy_text: str, post_type: str = "") -> dict:
    """审核单篇文案，返回审核结果 dict"""
    config = load_config()
    if not config["api_key"]:
        raise ValueError("请先设置 API Key！")

    review_prompt = _load_review_prompt()

    user_prompt = f"""请审核以下小红书文案：

【帖子类型】{post_type if post_type else '未指定'}

--- 文案内容开始 ---
{copy_text}
--- 文案内容结束 ---

请严格按照审核指令逐项检查，输出 JSON 格式的审核报告。"""

    client = anthropic.Anthropic(api_key=config["api_key"])
    message = client.messages.create(
        model=config["model"],
        max_tokens=2000,
        system=review_prompt,
        messages=[{"role": "user", "content": user_prompt}],
    )

    response_text = message.content[0].text

    # 尝试解析 JSON
    try:
        # 找到 JSON 部分
        start = response_text.find("{")
        end = response_text.rfind("}") + 1
        if start != -1 and end > start:
            return json.loads(response_text[start:end])
    except json.JSONDecodeError:
        pass

    # 如果解析失败，返回原始文本
    return {"raw_response": response_text, "parse_error": True}


def format_review_report(review_result: dict) -> str:
    """将审核结果格式化为可读报告"""
    if review_result.get("parse_error"):
        return f"=== 审核报告 ===\n（AI 返回非标准格式）\n{review_result.get('raw_response', '')}"

    lines = ["=== 审核报告 ==="]

    items = review_result.get("items", [])
    for item in items:
        status = "✅" if item.get("pass") else "⚠️"
        name = item.get("name", "")
        detail = item.get("detail", "")
        line = f"{status} {name}"
        if detail:
            line += f"：{detail}"
        lines.append(line)

    summary = review_result.get("summary", {})
    if summary:
        lines.append(f"\n总结：{summary.get('passed', 0)}/{summary.get('total', 0)} 通过")
        if summary.get("failed", 0) > 0:
            lines.append(f"有 {summary['failed']} 项需修改")

    suggestion = review_result.get("suggestion", "")
    if suggestion:
        lines.append(f"\n--- 修改建议 ---\n{suggestion}")

    return "\n".join(lines)


def auto_fix_copy(copy_text: str, review_result: dict) -> str:
    """根据审核结果自动修改文案"""
    config = load_config()

    failed_items = [item for item in review_result.get("items", []) if not item.get("pass")]
    if not failed_items:
        return copy_text

    fix_instructions = "\n".join(
        f"- {item['name']}：{item.get('detail', '需要修改')}"
        for item in failed_items
    )

    system_prompt = get_prompts_dir().joinpath("system_prompt.md").read_text(encoding="utf-8")

    user_prompt = f"""以下文案有审核不通过的项目，请修改后输出完整的修改版文案。

【需修改的问题】
{fix_instructions}

【原始文案】
{copy_text}

请只输出修改后的完整文案，不要输出其他内容。"""

    client = anthropic.Anthropic(api_key=config["api_key"])
    message = client.messages.create(
        model=config["model"],
        max_tokens=2000,
        system=system_prompt,
        messages=[{"role": "user", "content": user_prompt}],
    )

    return message.content[0].text

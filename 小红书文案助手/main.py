import os
import sys
from datetime import date
from pathlib import Path

from config import load_config, save_config, get_output_dir
from generator import POST_TYPES, generate_single, generate_batch
from reviewer import review_copy, format_review_report, auto_fix_copy


def clear_screen():
    os.system("cls" if sys.platform == "win32" else "clear")


def show_menu():
    print("\n=== 小红书文案助手 ===")
    print("1. 生成单篇文案")
    print("2. 批量生成文案")
    print("3. 审核已有文案")
    print("4. 修改配置")
    print("0. 退出")
    return input("请选择：").strip()


def select_post_type() -> str:
    print("\n请选择帖子类型：")
    for key, (name, _) in POST_TYPES.items():
        print(f"  {key}. {name}")
    while True:
        choice = input("请选择：").strip()
        if choice in POST_TYPES:
            return choice
        print("无效选择，请重新输入。")


def get_input(prompt: str, required: bool = True, default: str = "") -> str:
    display = prompt
    if default:
        display += f"（默认：{default}）"
    display += "："
    value = input(display).strip()
    if not value and default:
        return default
    if required and not value:
        print("此项为必填！")
        return get_input(prompt, required, default)
    return value


def collect_params() -> dict:
    """收集用户输入参数"""
    config = load_config()
    post_type = select_post_type()
    city = get_input("请输入城市", default=config.get("default_city", ""))
    doctor = get_input("请输入医生名字", default=config.get("default_doctor", ""))
    project = get_input("请输入项目（如：全脸抗衰/隆鼻）")
    material = get_input("请输入材料（可选，回车跳过）", required=False)
    knowledge_point = get_input("请输入知识库素材点（可选，回车跳过）", required=False)
    return {
        "post_type": post_type,
        "city": city,
        "doctor": doctor,
        "project": project,
        "material": material,
        "knowledge_point": knowledge_point,
    }


def save_single_output(content: str, review_report: str, params: dict):
    """保存单篇输出"""
    today = date.today().isoformat()
    post_name = POST_TYPES[params["post_type"]][0]
    filename = f"{today}_{post_name}_{params['city']}_{params['doctor']}.md"
    # 清理文件名中的非法字符
    filename = filename.replace("/", "_").replace("\\", "_")
    filepath = get_output_dir() / filename

    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)
        f.write("\n\n---\n\n")
        f.write(review_report)

    print(f"\n💾 已保存到：{filepath}")


def save_batch_output(results: list, review_reports: list, params: dict):
    """保存批量输出"""
    today = date.today().isoformat()
    post_name = POST_TYPES[params["post_type"]][0]
    dirname = f"{today}_批量_{len(results)}篇_{post_name}"
    dirname = dirname.replace("/", "_").replace("\\", "_")
    dirpath = get_output_dir() / dirname
    dirpath.mkdir(exist_ok=True)

    for i, (result, report) in enumerate(zip(results, review_reports)):
        if not result["success"]:
            continue
        filename = f"{i + 1:02d}_{post_name}.md"
        filepath = dirpath / filename
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(result["content"])
            f.write("\n\n---\n\n")
            f.write(report)

    print(f"\n💾 已保存到：{dirpath}/")


def handle_review_and_fix(content: str, post_type: str) -> tuple[str, str]:
    """审核 + 可选自动修改，返回 (最终文案, 审核报告)"""
    post_name = POST_TYPES.get(post_type, ("未指定", ""))[0] if post_type else ""

    print("\n⏳ 正在审核...")
    review_result = review_copy(content, post_name)
    report = format_review_report(review_result)
    print(report)

    # 检查是否有不通过项
    summary = review_result.get("summary", {})
    failed = summary.get("failed", 0)
    retries = 0

    while failed > 0 and retries < 2:
        choice = input("\n是否让 AI 自动修改？(y/n)：").strip().lower()
        if choice != "y":
            break

        print("⏳ 正在修改...")
        content = auto_fix_copy(content, review_result)
        print("\n--- 修改后文案 ---")
        print(content)

        print("\n⏳ 重新审核...")
        review_result = review_copy(content, post_name)
        report = format_review_report(review_result)
        print(report)

        summary = review_result.get("summary", {})
        failed = summary.get("failed", 0)
        retries += 1

    if retries >= 2 and failed > 0:
        print("\n⚠️ 已达到最大修改次数(2次)，仍有未通过项，请手动调整。")

    return content, report


def do_single():
    """单篇生成流程"""
    params = collect_params()
    print("\n⏳ 正在生成文案...")

    try:
        content = generate_single(
            params["post_type"], params["city"], params["doctor"],
            params["project"], params["material"], params["knowledge_point"],
        )
    except ValueError as e:
        print(f"\n❌ {e}")
        return
    except Exception as e:
        print(f"\n❌ 生成失败：{e}")
        retry = input("是否重试？(y/n)：").strip().lower()
        if retry == "y":
            return do_single()
        return

    print("\n--- 生成文案 ---")
    print(content)

    content, report = handle_review_and_fix(content, params["post_type"])
    save_single_output(content, report, params)


def do_batch():
    """批量生成流程"""
    params = collect_params()
    while True:
        count_str = input("请输入生成数量（1-20）：").strip()
        try:
            count = int(count_str)
            if 1 <= count <= 20:
                break
        except ValueError:
            pass
        print("请输入 1-20 之间的数字。")

    print(f"\n⏳ 开始批量生成 {count} 篇文案...")

    try:
        results = generate_batch(
            params["post_type"], params["city"], params["doctor"],
            params["project"], count, params["material"], params["knowledge_point"],
        )
    except ValueError as e:
        print(f"\n❌ {e}")
        return

    # 逐篇审核
    review_reports = []
    for result in results:
        if not result["success"]:
            review_reports.append("❌ 生成失败，跳过审核")
            continue

        print(f"\n--- 第 {result['index']} 篇 ---")
        print(result["content"])

        print(f"\n⏳ 审核第 {result['index']} 篇...")
        review_result = review_copy(result["content"], POST_TYPES[params["post_type"]][0])
        report = format_review_report(review_result)
        print(report)
        review_reports.append(report)

    save_batch_output(results, review_reports, params)

    success_count = sum(1 for r in results if r["success"])
    print(f"\n✅ 批量生成完成：{success_count}/{count} 篇成功")


def do_review():
    """审核已有文案"""
    print("\n请粘贴要审核的文案（输入空行结束）：")
    lines = []
    while True:
        line = input()
        if line == "":
            if lines:
                break
        lines.append(line)

    copy_text = "\n".join(lines)
    if not copy_text.strip():
        print("未输入文案内容。")
        return

    handle_review_and_fix(copy_text, "")


def do_config():
    """修改配置"""
    config = load_config()

    print("\n=== 配置管理 ===")
    print(f"1. 设置 API Key（当前：{'已设置' if config['api_key'] else '未设置'}）")
    print(f"2. 设置默认城市（当前：{config.get('default_city') or '未设置'}）")
    print(f"3. 设置默认医生（当前：{config.get('default_doctor') or '未设置'}）")
    print(f"4. 设置默认模型（当前：{config['model']}）")
    print("5. 返回主菜单")

    choice = input("请选择：").strip()

    if choice == "1":
        key = input("请输入 API Key：").strip()
        if key:
            # 写入 .env 文件
            env_path = Path(__file__).parent / ".env"
            with open(env_path, "w", encoding="utf-8") as f:
                f.write(f"ANTHROPIC_API_KEY={key}\n")
            print("✅ API Key 已保存到 .env 文件")
    elif choice == "2":
        city = input("请输入默认城市：").strip()
        config["default_city"] = city
        save_config(config)
        print(f"✅ 默认城市已设置为：{city}")
    elif choice == "3":
        doctor = input("请输入默认医生：").strip()
        config["default_doctor"] = doctor
        save_config(config)
        print(f"✅ 默认医生已设置为：{doctor}")
    elif choice == "4":
        print("可选模型：")
        print("  1. claude-sonnet-4-6（推荐，性价比高）")
        print("  2. claude-opus-4-6（质量更高，更贵）")
        m = input("请选择：").strip()
        if m == "1":
            config["model"] = "claude-sonnet-4-6"
        elif m == "2":
            config["model"] = "claude-opus-4-6"
        else:
            print("无效选择。")
            return
        save_config(config)
        print(f"✅ 模型已设置为：{config['model']}")


def main():
    """主入口"""
    # 检查 API Key
    config = load_config()
    if not config["api_key"]:
        print("\n⚠️ 未检测到 API Key，请先设置。")
        do_config()

    while True:
        choice = show_menu()
        if choice == "1":
            do_single()
        elif choice == "2":
            do_batch()
        elif choice == "3":
            do_review()
        elif choice == "4":
            do_config()
        elif choice == "0":
            print("再见！👋")
            break
        else:
            print("无效选择，请重新输入。")


if __name__ == "__main__":
    main()

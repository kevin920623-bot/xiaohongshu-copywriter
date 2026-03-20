import anthropic
from pathlib import Path
from config import load_config, get_prompts_dir

# 帖子类型映射
POST_TYPES = {
    "1": ("求助帖", "求助帖.md"),
    "2": ("面诊沟通贴(注射)", "面诊沟通贴_注射.md"),
    "3": ("打完即时贴(注射)", "打完即时贴_注射.md"),
    "4": ("次日恢复贴(注射)", "次日恢复贴_注射.md"),
    "5": ("隆鼻面诊贴(短篇)", "隆鼻面诊贴_短篇.md"),
    "6": ("隆鼻面诊贴(正常篇)", "隆鼻面诊贴_正常篇.md"),
}

# 结尾类型（用于批量打散）
ENDING_TYPES = ["感受型", "情绪型", "悬念型", "动作型"]

# 人设标签
PERSONA_TYPES = ["专业型", "共情型", "坦诚型", "医德型"]

# 6大核心环节
CORE_STAGES = ["预约&到店等候", "面诊沟通", "方案设计", "术前&操作过程", "术后&复诊", "整体总结"]

# 19大场景（用于图片提示词打散）
SCENES = [
    "预约沟通过程", "医院正门口", "大厅前台", "候诊区等待",
    "医生办公室面诊", "面诊单/手写方案", "医生奖章证书", "办公室门口介绍",
    "术前照镜子留底", "缴费区票据", "体检区采血",
    "操作室医生注射", "操作室药品", "材料扫码验真",
    "冰敷环节", "操作后休息区", "病房查房餐食", "病房病号服", "复诊回来",
]


def _load_system_prompt() -> str:
    """加载系统 prompt"""
    path = get_prompts_dir() / "system_prompt.md"
    return path.read_text(encoding="utf-8")


def _load_template(template_file: str) -> str:
    """加载帖子类型模板"""
    path = get_prompts_dir() / "templates" / template_file
    return path.read_text(encoding="utf-8")


def _build_user_prompt(
    post_type_name: str,
    template_content: str,
    city: str,
    doctor: str,
    project: str,
    material: str = "",
    knowledge_point: str = "",
    batch_constraints: str = "",
) -> str:
    """构建用户 prompt"""
    prompt = f"""请根据以下参数，创作一篇小红书帖子：

【帖子类型】{post_type_name}
【城市】{city}
【医生】{doctor}
【项目】{project}"""

    if material:
        prompt += f"\n【材料】{material}"
    if knowledge_point:
        prompt += f"\n【知识库素材点】{knowledge_point}"
    if batch_constraints:
        prompt += f"\n\n【批量约束】\n{batch_constraints}"

    prompt += f"\n\n【该帖子类型写作模板】\n{template_content}"

    prompt += """

请严格按照系统指令中的规范输出，包含：
1. 顶部标签
2. 图片提示词
3. 标题
4. 正文
5. 标签"""

    return prompt


def generate_single(
    post_type_key: str,
    city: str,
    doctor: str,
    project: str,
    material: str = "",
    knowledge_point: str = "",
    batch_constraints: str = "",
) -> str:
    """生成单篇文案"""
    config = load_config()
    if not config["api_key"]:
        raise ValueError("请先设置 API Key！进入菜单「4. 修改配置」设置。")

    post_type_name, template_file = POST_TYPES[post_type_key]
    system_prompt = _load_system_prompt()
    template_content = _load_template(template_file)

    user_prompt = _build_user_prompt(
        post_type_name, template_content, city, doctor, project,
        material, knowledge_point, batch_constraints,
    )

    client = anthropic.Anthropic(api_key=config["api_key"])
    message = client.messages.create(
        model=config["model"],
        max_tokens=2000,
        system=system_prompt,
        messages=[{"role": "user", "content": user_prompt}],
    )

    return message.content[0].text


def generate_batch(
    post_type_key: str,
    city: str,
    doctor: str,
    project: str,
    count: int,
    material: str = "",
    knowledge_point: str = "",
) -> list[dict]:
    """批量生成文案，自动打散结尾/人设/环节"""
    results = []
    used_endings = []
    used_scenes = []
    persona_counts = {p: 0 for p in PERSONA_TYPES}

    for i in range(count):
        # 构建批量约束
        constraints = []

        # 结尾类型约束：前4篇保证每种各出现1次，之后避免与前一篇相同
        if i < len(ENDING_TYPES):
            ending = ENDING_TYPES[i]
        else:
            available = [e for e in ENDING_TYPES if e != used_endings[-1]] if used_endings else ENDING_TYPES
            ending = available[i % len(available)]
        constraints.append(f"本篇结尾类型必须是：{ending}")
        used_endings.append(ending)

        # 人设标签约束：同类型不超过2次
        available_personas = [p for p in PERSONA_TYPES if persona_counts[p] < 2]
        if not available_personas:
            available_personas = PERSONA_TYPES  # 全部用满则重置
        persona = available_personas[i % len(available_personas)]
        persona_counts[persona] += 1
        constraints.append(f"本篇人设标签：{persona}")

        # 核心环节约束
        stage = CORE_STAGES[i % len(CORE_STAGES)]
        constraints.append(f"本篇聚焦核心环节：{stage}（60%篇幅深度描写）")

        # 19大场景约束：图片提示词不重复
        available_scenes = [s for s in SCENES if s not in used_scenes]
        if not available_scenes:
            available_scenes = SCENES  # 全部用完则重置
        scene = available_scenes[i % len(available_scenes)]
        used_scenes.append(scene)
        constraints.append(f"本篇图片场景必须是：{scene}（不要与前面的帖子重复场景）")

        # 已用素材点提示
        if results:
            used_points = [r.get("knowledge_point", "") for r in results if r.get("knowledge_point")]
            if used_points:
                constraints.append(f"以下素材点已在前面的帖子中使用过，请勿重复：{', '.join(used_points)}")

        batch_constraints = "\n".join(constraints)

        try:
            content = generate_single(
                post_type_key, city, doctor, project,
                material, knowledge_point, batch_constraints,
            )
            results.append({
                "index": i + 1,
                "content": content,
                "ending_type": ending,
                "persona": persona,
                "stage": stage,
                "success": True,
            })
            print(f"  ✅ 第 {i + 1}/{count} 篇生成完成")
        except Exception as e:
            results.append({
                "index": i + 1,
                "content": "",
                "error": str(e),
                "success": False,
            })
            print(f"  ❌ 第 {i + 1}/{count} 篇生成失败：{e}")

    return results

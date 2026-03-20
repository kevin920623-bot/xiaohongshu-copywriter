# 小红书文案助手 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a Python CLI tool that generates Xiaohongshu medical aesthetics marketing copy using Claude API, with auto-review and batch support.

**Architecture:** Single-process CLI with interactive Chinese menu. User inputs parameters → system constructs prompt from templates + system_prompt → calls Claude API → auto-reviews output → saves to file. Batch mode loops with diversity constraints.

**Tech Stack:** Python 3.10+, anthropic SDK, python-dotenv

**Spec:** `docs/superpowers/specs/2026-03-20-xiaohongshu-copywriter-design.md`
**Source rules (absolute paths):**
- `C:/Users/74570/Desktop/claude code test/小红书医美营销指令_最新版v3.2.md` — 生成规范
- `C:/Users/74570/Desktop/claude code test/小红书文案审核指令_通用版v3.md` — 审核规范

---

## File Structure

| File | Responsibility |
|------|---------------|
| `小红书文案助手/config.py` | Load .env, manage settings (API key, defaults, model) |
| `小红书文案助手/generator.py` | Build prompts, call Claude API, single + batch generation |
| `小红书文案助手/reviewer.py` | Auto-review copy against v3 rules, output report |
| `小红书文案助手/main.py` | Interactive menu, user input collection, orchestration |
| `小红书文案助手/prompts/system_prompt.md` | Core system instructions for generation |
| `小红书文案助手/prompts/review_prompt.md` | Structured review instructions |
| `小红书文案助手/prompts/templates/求助帖.md` | Help-seeking post template |
| `小红书文案助手/prompts/templates/面诊沟通贴_注射.md` | Injection consultation post template |
| `小红书文案助手/prompts/templates/打完即时贴_注射.md` | Post-injection immediate post template |
| `小红书文案助手/prompts/templates/次日恢复贴_注射.md` | Next-day recovery post template |
| `小红书文案助手/prompts/templates/隆鼻面诊贴_短篇.md` | Rhinoplasty short post template |
| `小红书文案助手/prompts/templates/隆鼻面诊贴_正常篇.md` | Rhinoplasty normal post template |
| `小红书文案助手/requirements.txt` | Dependencies |
| `小红书文案助手/.env.example` | Example env file (safe to commit) |
| `小红书文案助手/.gitignore` | Exclude .env, __pycache__, output/, user_config.json |
| `小红书文案助手/output/` | Generated output directory |

---

## Task 1: Project scaffold + config module

**Files:**
- Create: `小红书文案助手/config.py`
- Create: `小红书文案助手/requirements.txt`
- Create: `小红书文案助手/.env.example`

- [ ] **Step 1: Create requirements.txt**

```
anthropic>=0.42.0
python-dotenv>=1.0.0
```

- [ ] **Step 2: Create .env.example**

```
ANTHROPIC_API_KEY=sk-ant-your-key-here
```

- [ ] **Step 3: Create config.py**

```python
import os
import json
from pathlib import Path
from dotenv import load_dotenv

# 项目根目录
BASE_DIR = Path(__file__).parent
CONFIG_FILE = BASE_DIR / "user_config.json"

# 加载 .env
load_dotenv(BASE_DIR / ".env")


def load_config() -> dict:
    """加载用户配置"""
    defaults = {
        "api_key": os.getenv("ANTHROPIC_API_KEY", ""),
        "model": "claude-sonnet-4-6",
        "default_city": "",
        "default_doctor": "",
    }
    if CONFIG_FILE.exists():
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            saved = json.load(f)
        defaults.update(saved)
    # .env 中的 API Key 优先
    env_key = os.getenv("ANTHROPIC_API_KEY", "")
    if env_key:
        defaults["api_key"] = env_key
    return defaults


def save_config(config: dict):
    """保存用户配置（不保存 api_key，那个走 .env）"""
    to_save = {k: v for k, v in config.items() if k != "api_key"}
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(to_save, f, ensure_ascii=False, indent=2)


def get_prompts_dir() -> Path:
    return BASE_DIR / "prompts"


def get_output_dir() -> Path:
    output = BASE_DIR / "output"
    output.mkdir(exist_ok=True)
    return output
```

- [ ] **Step 4: Create .gitignore**

```
.env
__pycache__/
user_config.json
output/*.md
output/*/
```

- [ ] **Step 5: Create output directory placeholder**

Create `小红书文案助手/output/.gitkeep` (empty file).

- [ ] **Step 6: Install dependencies**

```bash
cd "小红书文案助手" && pip install -r requirements.txt
```

- [ ] **Step 7: Verify by running**

```bash
cd "小红书文案助手" && python -c "from config import load_config; print(load_config())"
```

Expected: prints dict with default config values.

- [ ] **Step 8: Commit**

```bash
git add 小红书文案助手/config.py 小红书文案助手/requirements.txt 小红书文案助手/.env.example 小红书文案助手/.gitignore 小红书文案助手/output/.gitkeep
git commit -m "feat: project scaffold with config module"
```

---

## Task 2: Prompt templates — system_prompt.md

**Files:**
- Create: `小红书文案助手/prompts/system_prompt.md`

- [ ] **Step 1: Create system_prompt.md**

**Source file:** `C:/Users/74570/Desktop/claude code test/小红书医美营销指令_最新版v3.2.md`

Extract and structure ALL rules from the source file into a single system prompt. This is the core intellectual property of the tool. The prompt must include:

1. **角色定义**: 你是一个小红书医美文案写手，按照以下规范创作帖子。
2. **优先级声明**: 如与审核指令冲突，以审核指令为准。
3. **输出格式**: 顶部标签 → 图片提示词 → 标题 → 正文 → 标签（完整复制 v3.2 第一节）
4. **核心写作红线**: 完整复制 v3.2 第二节的12条红线表格
5. **标题写作规则**: 4要素 + 标题类型规范 + 禁止似贬实褒（v3.2 第三节）
6. **破除AI感**: 6条规则完整复制（v3.2 第四节）
7. **医疗词替换表**: 必须替换 + 建议替换 + 不替换 + 执行范围（v3.2 第五节）
8. **替换严格程度分级**: 面诊贴最严/求助帖较宽松/0粉号从严（v3.2 第六、七节）
9. **帖子类型框架**: 各类型的结构、字数、结尾规范（v3.2 第八节）
10. **结尾规范**: 按项目类型 + 结尾反套路素材库 + 执行要求（v3.2 第九节）
11. **细节真实感写法**: 数字/动作/单向引用（v3.2 第十节）
12. **19大场景框架**: 完整5阶段场景表（v3.2 第十一节）
13. **6大核心环节**: 环节表 + 60%/40%规则（v3.2 第十二节）
14. **4大人设标签**: 专业型/共情型/坦诚型/医德型（v3.2 第十三节）
15. **卖点植入规范**: 权威性正面/医德类侧面/修复场景直接用（v3.2 第十四节）
16. **标签策略**: 多城市覆盖 + 泛词降风险（v3.2 第十七节）
17. **医生名字打码规范**（v3.2 第十八节）
18. **选题来源优先级**（v3.2 第十九节）

**关键**: 从 v3.2 原文提取，保留表格和示例，不要改写或简化。用 markdown 格式整理使 Claude 能精确遵循。

- [ ] **Step 2: Verify prompt loads correctly**

```bash
python -c "
from config import get_prompts_dir
p = get_prompts_dir() / 'system_prompt.md'
content = p.read_text(encoding='utf-8')
print(f'Loaded {len(content)} chars')
print(content[:200])
"
```

- [ ] **Step 3: Commit**

```bash
git add 小红书文案助手/prompts/system_prompt.md
git commit -m "feat: add system prompt from v3.2 spec"
```

---

## Task 3: Prompt templates — post type templates

**Files:**
- Create: `小红书文案助手/prompts/templates/求助帖.md`
- Create: `小红书文案助手/prompts/templates/面诊沟通贴_注射.md`
- Create: `小红书文案助手/prompts/templates/打完即时贴_注射.md`
- Create: `小红书文案助手/prompts/templates/次日恢复贴_注射.md`
- Create: `小红书文案助手/prompts/templates/隆鼻面诊贴_短篇.md`
- Create: `小红书文案助手/prompts/templates/隆鼻面诊贴_正常篇.md`

**Source file:** `C:/Users/74570/Desktop/claude code test/小红书医美营销指令_最新版v3.2.md`

Each template file follows this structure:

```markdown
# [帖子类型名]

## 结构
[该类型的写作结构，从 v3.2 第八节提取]

## 字数要求
[具体字数范围]

## 结尾规范
[该类型允许的结尾方式，从 v3.2 第九节提取]

## 图片类型
[适用的图片类型，从 v3.2 第十六节提取]

## 示例参考
[从 v3.2 中提取的相关示例，如标题示例、正文片段等。必须包含示例！]
```

**重要：每个模板都必须包含从 v3.2 中提取的真实示例**，帮助 Claude 理解该类型的语感和风格。

- [ ] **Step 1: Create 求助帖.md**

From v3.2 Section 8.1:
- 结构：痛点1句 + 刷到种草1句 + 求助1句
- 字数：约50字，不超过3句
- 图片：大字报
- 结尾：疑问句

- [ ] **Step 2: Create 面诊沟通贴_注射.md**

From v3.2 Section 8.2①:
- 字数：100-150字
- 重点：聊天感受、审美同频
- 结尾：聊完当场就打了，写打完感受

- [ ] **Step 3: Create 打完即时贴_注射.md**

From v3.2 Section 8.2②:
- 字数：100-150字
- 重点：操作结束当天即时反应
- 结尾：必加术后感受

- [ ] **Step 4: Create 次日恢复贴_注射.md**

From v3.2 Section 8.2③:
- 结构：现在消肿了看着怎样 → 回忆昨天 → 不下结论
- 结尾：也不知道是不是错觉，再等几天看

- [ ] **Step 5: Create 隆鼻面诊贴_短篇.md**

From v3.2 Section 8.3①:
- 字数：75字左右
- 结尾：纠结/已定

- [ ] **Step 6: Create 隆鼻面诊贴_正常篇.md**

From v3.2 Section 8.3②:
- 字数：100-150字
- 结尾：纠结/已定

- [ ] **Step 7: Verify all templates load**

```bash
python -c "
from config import get_prompts_dir
templates = (get_prompts_dir() / 'templates').glob('*.md')
for t in sorted(templates):
    content = t.read_text(encoding='utf-8')
    print(f'{t.name}: {len(content)} chars')
"
```

Expected: 6 template files listed.

- [ ] **Step 8: Commit**

```bash
git add 小红书文案助手/prompts/templates/
git commit -m "feat: add 6 post type templates"
```

---

## Task 4: Prompt templates — review_prompt.md

**Files:**
- Create: `小红书文案助手/prompts/review_prompt.md`

- [ ] **Step 1: Create review_prompt.md**

**Source file:** `C:/Users/74570/Desktop/claude code test/小红书文案审核指令_通用版v3.md`

Structure the review prompt from the source file as a structured checklist for Claude to evaluate copy against. **审核顺序：先执行三遍审核（用词准确性→口语化自然度→逻辑通顺），再逐项检查其余11条规则。** Must include:

1. **角色定义**: 你是一个小红书文案审核员，按照以下14项规则逐项审核文案。
2. **输出格式要求**: JSON 格式输出，包含每项审核的 pass/fail + 具体问题描述
3. **三遍审核**: 用词准确性 → 口语化自然度 → 逻辑通顺（从 v3 第一节）
4. **底线规则**: 不踩不黑同行 + 竞品不点名 + 不用价格当卖点（从 v3 第二节）
5. **选题禁区**: 价格卖点 + 换季理由（从 v3 第三节）
6. **表达方式**: 不用对话结构（从 v3 第四节）
7. **项目专业知识**: 项目名称模糊化 + 项目逻辑正确（从 v3 第五节）
8. **场景真实性**: 角色分工 + 场景环境对应（从 v3 第六节）
9. **结尾反套路**: 不重复冰敷公式（从 v3 第七节）
10. **快速自查清单**: 完整14项（从 v3 第八节）

**输出格式指示 Claude 返回:**

```json
{
  "items": [
    {"id": 1, "name": "用词准确性", "pass": true, "detail": ""},
    {"id": 2, "name": "口语化自然度", "pass": false, "detail": "「方案激进」是行业用语，应改为「方案给的太大」"}
  ],
  "summary": {"total": 14, "passed": 13, "failed": 1},
  "suggestion": "修改建议的完整文案（如有不通过项）"
}
```

- [ ] **Step 2: Verify prompt loads**

```bash
python -c "
from config import get_prompts_dir
p = get_prompts_dir() / 'review_prompt.md'
content = p.read_text(encoding='utf-8')
print(f'Loaded {len(content)} chars')
"
```

- [ ] **Step 3: Commit**

```bash
git add 小红书文案助手/prompts/review_prompt.md
git commit -m "feat: add review prompt from v3 spec"
```

---

## Task 5: Generator module

**Files:**
- Create: `小红书文案助手/generator.py`

- [ ] **Step 1: Create generator.py**

```python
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
    used_personas = []
    used_stages = []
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
        used_personas.append(persona)

        # 核心环节约束
        stage = CORE_STAGES[i % len(CORE_STAGES)]
        constraints.append(f"本篇聚焦核心环节：{stage}（60%篇幅深度描写）")
        used_stages.append(stage)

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
```

- [ ] **Step 2: Verify module imports**

```bash
python -c "from generator import POST_TYPES, generate_single; print('OK, post types:', list(POST_TYPES.keys()))"
```

Expected: `OK, post types: ['1', '2', '3', '4', '5', '6']`

- [ ] **Step 3: Commit**

```bash
git add 小红书文案助手/generator.py
git commit -m "feat: add generator module with single and batch generation"
```

---

## Task 6: Reviewer module

**Files:**
- Create: `小红书文案助手/reviewer.py`

- [ ] **Step 1: Create reviewer.py**

```python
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
```

- [ ] **Step 2: Verify module imports**

```bash
python -c "from reviewer import review_copy, format_review_report; print('OK')"
```

- [ ] **Step 3: Commit**

```bash
git add 小红书文案助手/reviewer.py
git commit -m "feat: add reviewer module with auto-fix support"
```

---

## Task 7: Main menu + orchestration

**Files:**
- Create: `小红书文案助手/main.py`

- [ ] **Step 1: Create main.py**

```python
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
```

- [ ] **Step 2: Verify module imports and menu display**

```bash
python -c "from main import show_menu; print('Import OK')"
```

- [ ] **Step 3: Commit**

```bash
git add 小红书文案助手/main.py
git commit -m "feat: add main menu with full orchestration"
```

---

## Task 8: End-to-end verification

- [ ] **Step 1: Install dependencies**

```bash
cd "小红书文案助手" && pip install -r requirements.txt
```

- [ ] **Step 2: Run the tool without API key to verify menu and error handling**

```bash
python main.py
```

Expected: Shows API key warning → config menu → main menu displays correctly.

- [ ] **Step 3: Verify all files exist**

```bash
ls -la 小红书文案助手/
ls -la 小红书文案助手/prompts/
ls -la 小红书文案助手/prompts/templates/
```

Expected: All files from the file structure table exist.

- [ ] **Step 4: Final commit**

```bash
git add -A
git commit -m "feat: xiaohongshu copywriter tool - complete v1"
```

---

## Execution Summary

| Task | Description | Est. Steps |
|------|-------------|-----------|
| 1 | Project scaffold + config + .gitignore | 8 |
| 2 | System prompt (core rules) | 3 |
| 3 | 6 post type templates | 8 |
| 4 | Review prompt | 3 |
| 5 | Generator module | 3 |
| 6 | Reviewer module | 3 |
| 7 | Main menu + orchestration | 3 |
| 8 | End-to-end verification | 4 |
| **Total** | | **35 steps** |

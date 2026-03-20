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

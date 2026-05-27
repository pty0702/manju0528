import json
import os

CONFIG_FILE = os.path.join(os.path.dirname(__file__), "config.json")

DEFAULT_CONFIG = {
    "volc_api_key": "sk-34471da8a61a5cb91ce726cc3f25a773b7ce5dcf41e23393dd9bf4145129cceb",
    "api_base_url": "https://www.fhl.mom/v1",
    "text_model": "doubao-seed-2-0-lite-260428",
    "image_model": "gpt-image-2",
    "output_dir": "",
    "template_image": "",
    "upload_interval_min": 10,
    "upload_as_draft": False,
    "image_target_width": 816,
    "image_target_height": 1086,
}


def load_config():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            saved = json.load(f)
        cfg = DEFAULT_CONFIG.copy()
        cfg.update(saved)
        return cfg
    return DEFAULT_CONFIG.copy()


def save_config(cfg):
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)

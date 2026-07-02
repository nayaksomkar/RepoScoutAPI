"""Loads LLM provider/model from config.json."""

import json

settings = None
providerModels = []

class Settings:
    """App configuration — loaded from config.json."""
    LLM_PROVIDER: str = ""
    MODEL_NAME: str = ""
    GITHUB_API_BASE: str = "https://api.github.com"
    LLMPING_URL: str = "http://localhost:8000"

try:
    with open("config.json") as f:
        data = json.load(f)
    providerModels = data.get("providerModels", [])
    Settings.LLM_PROVIDER = data.get("defaultProvider", "")
    Settings.MODEL_NAME = data.get("defaultModel", "")
except Exception:
    pass

settings = Settings()

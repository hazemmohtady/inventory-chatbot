import os
from dataclasses import dataclass
from pathlib import Path


def load_dotenv(path: str = ".env") -> None:
    env_path = Path(path)
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip("\"").strip("'")
        os.environ.setdefault(key, value)


@dataclass(frozen=True)
class Settings:
    provider: str
    model_name: str
    host: str
    port: int
    openai_api_key: str
    openai_base_url: str
    azure_api_key: str
    azure_endpoint: str
    azure_api_version: str
    azure_deployment: str
    system_prompt: str
    temperature: float
    max_tokens: int

    @staticmethod
    def from_env() -> "Settings":
        load_dotenv()
        provider = os.getenv("LLM_PROVIDER", "openai").strip().lower()
        model_name = os.getenv("MODEL_NAME", "gpt-5-mini").strip()
        host = os.getenv("HOST", "127.0.0.1").strip()
        port = int(os.getenv("PORT", "8000"))

        system_prompt = (
            "You are an inventory business assistant. "
            "Answer user questions and always return valid JSON with keys: "
            "natural_language_answer, sql_query. "
            "Use SQL Server style SQL and only tables from the provided schema."
        )

        return Settings(
            provider=provider,
            model_name=model_name,
            host=host,
            port=port,
            openai_api_key=os.getenv("OPENAI_API_KEY", "").strip(),
            openai_base_url=os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").strip(),
            azure_api_key=os.getenv("AZURE_OPENAI_API_KEY", "").strip(),
            azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT", "").strip().rstrip("/"),
            azure_api_version=os.getenv("AZURE_OPENAI_API_VERSION", "2024-10-21").strip(),
            azure_deployment=os.getenv("AZURE_OPENAI_DEPLOYMENT", "").strip(),
            system_prompt=os.getenv("SYSTEM_PROMPT", system_prompt).strip(),
            temperature=float(os.getenv("TEMPERATURE", "0")),
            max_tokens=int(os.getenv("MAX_TOKENS", "600")),
        )

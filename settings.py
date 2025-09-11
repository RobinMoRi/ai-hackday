from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = Field(
        default="R.O.B.I.N.", description="The name of the application"
    )
    openai_api_key: str = Field(alias="OPENAI_API_KEY")
    model: str = "gpt-4o-mini"
    ipinfo_url: str = "https://ipinfo.io/json"
    context_max_length: int = 12000

    langfuse_secret_key: str = Field(alias="LANGFUSE_SECRET_KEY")
    langfuse_public_key: str = Field(alias="LANGFUSE_PUBLIC_KEY")
    langfuse_host: str = Field(alias="LANGFUSE_HOST")
    use_langfuse: bool = True

    model_config = SettingsConfigDict(env_file=".env")


settings = Settings()

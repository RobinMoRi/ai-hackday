from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = Field(
        default="R.O.B.I.N.", description="The name of the application"
    )
    openai_api_key: str = Field(alias="OPENAI_API_KEY")
    model: str = "gpt-4o-mini"
    ipinfo_url: str = "https://ipinfo.io/json"

    model_config = SettingsConfigDict(env_file=".env")


settings = Settings()

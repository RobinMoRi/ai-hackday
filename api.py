from datetime import datetime
from typing import Type, TypeVar

import httpx
from langfuse import Langfuse
from langfuse.openai import OpenAI as LangfuseOpenAI
from openai import OpenAI
from pydantic import BaseModel

from settings import settings

T = TypeVar("T")

langfuse = None
if settings.use_langfuse:
    try:
        langfuse = Langfuse(
            secret_key=settings.langfuse_secret_key,
            public_key=settings.langfuse_public_key,
            host=settings.langfuse_host,
        )
    except Exception:
        langfuse = None


class IPInfoResponse(BaseModel):
    ip: str
    hostname: str
    city: str
    region: str
    country: str
    loc: str
    org: str
    postal: str
    timezone: str
    readme: str
    datetime: str


class IPInfo:
    def __init__(self):
        self.client = httpx.Client()

    def get_ip_info(self) -> IPInfoResponse:
        response = self.client.get(settings.ipinfo_url)
        response_json = response.json()
        response_json["datetime"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        return IPInfoResponse.model_validate(response_json)


class OpenAIClient:
    def __init__(self):
        if settings.use_langfuse:
            self.client = LangfuseOpenAI(api_key=settings.openai_api_key)
        else:
            self.client = OpenAI(api_key=settings.openai_api_key)

    def parse(
        self,
        system_prompt: str,
        user_prompt: str,
        response_model: Type[T],
    ) -> T:
        response = self.client.responses.parse(
            model=settings.model,
            input=[
                {"role": "system", "content": system_prompt},
                {
                    "role": "user",
                    "content": user_prompt,
                },
            ],
            text_format=response_model,
        )
        return response.output_parsed

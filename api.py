from datetime import datetime

import httpx
from pydantic import BaseModel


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
        self.url = "https://ipinfo.io/json"

    def get_ip_info(self) -> IPInfoResponse:
        response = self.client.get(self.url)
        response_json = response.json()
        response_json["datetime"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        return IPInfoResponse.model_validate(response_json)

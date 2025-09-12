from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

# prompting/models.py
from typing import Any, Tuple

from jinja2 import Environment, FileSystemLoader, StrictUndefined
from pydantic import BaseModel, Field

from schemas import Shared
from settings import settings


class Rendered(BaseModel):
    system: str
    user: str


class GlobalCtx(BaseModel):
    model: str = Field(default_factory=lambda: settings.model)
    app_name: str = Field(default_factory=lambda: settings.app_name)
    now_iso: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


_templates_dir = Path(__file__).parent / "templates"
_env = Environment(
    loader=FileSystemLoader(str(_templates_dir)),
    undefined=StrictUndefined,
    autoescape=False,
    trim_blocks=True,
    lstrip_blocks=True,
)

# Map prompt ids to file pairs. Keep it in one place, no registry class.
_TEMPLATES: dict[str, Tuple[str, str]] = {
    "decision": ("decision/system.j2", "decision/user.j2"),
    "answer": ("answer/system.j2", "answer/user.j2"),
    "introduction": ("introduction/system.j2", "introduction/user.j2"),
}


def render(
    prompt_id: str, shared: Shared, extra: dict[str, Any] | None = None
) -> Rendered:
    sys_path, usr_path = _TEMPLATES[prompt_id]
    sys_tpl = _env.get_template(sys_path)
    usr_tpl = _env.get_template(usr_path)

    ctx = {
        "g": GlobalCtx().model_dump(),  # global context
        "s": shared.model_dump(),  # everything from Shared (question, context, search_query, etc.)
        "x": (extra or {}),  # optional extras per call
    }
    return Rendered(system=sys_tpl.render(**ctx), user=usr_tpl.render(**ctx))


welcome_message = r"""
[{theme}]
 ____    ___   ____   ___   _   _ 
|  _ \  / _ \ | __ ) |_ _| | \ | |
| |_) || | | ||  _ \  | |  |  \| |
|  _ < | |_| || |_) | | | _| |\  |
|_| \_(_)___(_)____(_)___(_)_| \_| [/{theme}]
[bright_black]Research-Oriented Bot & Insight Navigator[/bright_black]


This is my contribution to the September Odevo AI Hackday. 
The project is built using the following tools:

* PocketFlow: [bright_black]LLM framework[/bright_black]
* Typer: [bright_black]CLI app[/bright_black]
* Rich: [bright_black]Console output formatting[/bright_black]
* DDGS: [bright_black]Web search[/bright_black]
* OpenAI: [bright_black]LLM calls[/bright_black]

Using model: [bold]{model}[/bold]


[bright_black]Press Ctrl+C to exit[/bright_black]
"""

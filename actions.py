from typing import List

from pydantic import BaseModel

from schemas import DecisionNodeAction


class ActionParam(BaseModel):
    name: str
    type: str
    description: str


class ActionSpec(BaseModel):
    key: DecisionNodeAction
    description: str
    params: List[ActionParam] = []


ACTION_SPACE: List[ActionSpec] = [
    ActionSpec(
        key=DecisionNodeAction.WEB_PAGE,
        description="Read a relevant web page for more information. Prefer opening promising URLs (href) already found before performing new searches. Never re-open the same URL; consult the 'URLs read so far' list first.",
        params=[ActionParam(name="url", type="str", description="The URL to read")],
    ),
    ActionSpec(
        key=DecisionNodeAction.SEARCH,
        description="Look up more information on the web. Do not repeat the same or very similar queries; if you already have URLs, prefer reading pages. Make new searches meaningfully different (change intent or add constraints like time window, site:, filetype:, region) rather than small rewordings.",
        params=[
            ActionParam(
                name="search_query", type="str", description="Concise web search query"
            )
        ],
    ),
    ActionSpec(
        key=DecisionNodeAction.ANSWER,
        description="Answer the question with current knowledge",
        params=[],
    ),
    ActionSpec(
        key=DecisionNodeAction.LOCATION,
        description="Get the user's location and time. Never prompt the user for this information. Use this action directly.",
        params=[],
    ),
    ActionSpec(
        key=DecisionNodeAction.USER_INPUT,
        description="Ask the user for more information",
        params=[
            ActionParam(
                name="user_query",
                type="str",
                description="Clarifying question to ask the user",
            )
        ],
    ),
]

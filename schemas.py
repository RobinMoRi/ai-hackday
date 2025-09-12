from enum import StrEnum

from pydantic import BaseModel, Field, computed_field


class DecisionNodeAction(StrEnum):
    SEARCH = "search"
    ANSWER = "answer"
    LOCATION = "location"
    USER_INPUT = "user_input"
    WEB_PAGE = "web_page"


# Can be used by all nodes
class CommonAction(StrEnum):
    DECIDE = "decide"


class AnswerAction(StrEnum):
    DONE = "done"


class Shared(BaseModel):
    question: str = ""
    verbose: bool = False
    context: str = ""
    search_query: str | None = None
    answer: str | None = None
    user_query: str | None = None
    web_page_url: str | None = None
    follow_up_question: str | None = None
    search_history: list[str] = Field(default_factory=list)
    read_urls: list[str] = Field(default_factory=list)
    answers_history: list[str] = Field(default_factory=list)
    theme: str = "green"

    def clear_transient(self):
        self.search_query = None
        self.answer = None
        self.user_query = None
        self.web_page_url = None


class DecisionNodeLLMResponse(BaseModel):
    thinking: str = Field(
        ...,
        description="Your step-by-step reasoning process. Max 600 characters. Avoid double quotes.",
        max_length=600,
    )
    action: DecisionNodeAction = Field(..., description="The action to take")
    reason: str = Field(..., description="Why you chose this action")
    search_query: str | None = Field(
        ..., description="The specific search query if next action is search"
    )
    user_query: str | None = Field(
        ..., description="The query to ask the user if next action is user_input"
    )
    web_page_url: str | None = Field(
        ..., description="The URL to read if next action is web_page"
    )


class SearchWebResult(BaseModel):
    title: str
    body: str
    href: str


class AnswerNodeLLMResponse(BaseModel):
    answer: str = Field(
        description="The answer to the question. Use markdown to format the answer."
    )
    follow_up_question: str | None = Field(
        ...,
        description="The follow-up question to ask the user when the answer is complete",
    )


class IntroductionNodeLLMResponse(BaseModel):
    greeting: str = Field(
        description="The greeting to the user. Rich Console Markup with a nice emoji."
    )


class SearchWebApiResponse(BaseModel):
    results: list[SearchWebResult]

    @computed_field
    @property
    def formatted(self) -> str:
        return (
            "\n".join(
                [
                    f"- {result.title} ({result.href}): {result.body}"
                    for result in self.results
                ]
            )
            + "\n"
        )

from contextlib import nullcontext
from enum import StrEnum
from typing import Type, TypeVar

import httpx
import typer
from bs4 import BeautifulSoup
from ddgs import DDGS
from ddgs.exceptions import DDGSException
from openai import OpenAI
from pocketflow import Flow, Node
from pydantic import BaseModel, Field, computed_field
from rich.console import Console

from api import IPInfo, IPInfoResponse
from prompt import answer_question_prompt, decide_action_prompt
from settings import settings

T = TypeVar("T")

openai_client = OpenAI(
    api_key=settings.openai_api_key,
)

console = Console()


class DecideActionEnum(StrEnum):
    SEARCH = "search"
    ANSWER = "answer"
    LOCATION = "location"
    USER_INPUT = "user_input"
    WEB_PAGE = "web_page"


class CommonAcionEnum(StrEnum):
    DECIDE = "decide"


class AnswerQuestionActionEnum(StrEnum):
    DONE = "done"


class Shared(BaseModel):
    question: str
    verbose: bool = False
    context: str = ""
    search_query: str | None = None
    answer: str | None = None
    user_query: str | None = None
    web_page_url: str | None = None


class DecideActionLLMResponse(BaseModel):
    thinking: str = Field(description="Your step-by-step reasoning process")
    action: DecideActionEnum = Field(description="The action to take")
    reason: str = Field(description="Why you chose this action")
    search_query: str | None = Field(
        description="The specific search query if next action is search"
    )
    user_query: str | None = Field(
        description="The query to ask the user if next action is user_input"
    )
    web_page_url: str | None = Field(
        description="The URL to read if next action is web_page"
    )


class SearchWebResult(BaseModel):
    title: str
    body: str
    href: str


class AnswerQuestionLLMResponse(BaseModel):
    answer: str = Field(description="The answer to the question")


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


def call_llm(
    prompt: str,
    response_model: Type[T],
) -> T:
    response = openai_client.responses.parse(
        model=settings.model,
        input=prompt,
        text_format=response_model,
    )
    return response.output_parsed


class DecideAction(Node):
    def prep(self, shared) -> Shared:
        return Shared(**shared)

    def exec(self, inputs: Shared):
        prompt = decide_action_prompt.format(
            question=inputs.question, context=inputs.context
        )
        with (
            console.status("[bold green]Deciding next action...")
            if inputs.verbose
            else nullcontext()
        ):
            response = call_llm(prompt=prompt, response_model=DecideActionLLMResponse)
        if inputs.verbose:
            console.log(
                f":thought_balloon: [bright_black]{response.thinking}[/bright_black]"
            )

        return response

    def post(self, shared, _, exec_res: DecideActionLLMResponse):
        # If the LLM decided to search, save the search query
        shared_model = Shared.model_validate(shared)
        if exec_res.action == DecideActionEnum.SEARCH:
            shared_model.search_query = exec_res.search_query
        if exec_res.action == DecideActionEnum.USER_INPUT:
            shared_model.user_query = exec_res.user_query
        if exec_res.action == DecideActionEnum.WEB_PAGE:
            shared_model.web_page_url = exec_res.web_page_url
        # Write back in place so the original dict mutates
        shared.clear()
        shared.update(shared_model.model_dump())

        # Decide which action to take next
        return exec_res.action


class SearchWeb(Node):
    def prep(self, shared) -> Shared:
        return Shared(**shared)

    def exec(self, inputs: Shared) -> str:
        search_client = DDGS()
        with (
            console.status("[bold green]Searching the web...")
            if inputs.verbose
            else nullcontext()
        ):
            try:
                results = search_client.text(inputs.search_query, max_results=5)
            except DDGSException as e:
                console.log(f"Error searching the web: {e}")
                results = []
        if inputs.verbose:
            console.log(f"Search complete for '{inputs.search_query}'")
        return f"Results for: {inputs.search_query}\n{SearchWebApiResponse(results=results).formatted}"

    def post(self, shared, prep_res, exec_res: str):
        shared_model = Shared.model_validate(shared)
        # Store the search results in our shared whiteboard

        shared_model.context = (
            shared_model.context
            + "\n\nSEARCH: "
            + (shared_model.search_query or "")
            + "\nRESULTS: "
            + exec_res
            if len(exec_res) > 0
            else "No results found"
        )

        # Write back in place
        shared.clear()
        shared.update(shared_model.model_dump())

        # Always go back to the decision node after searching
        return CommonAcionEnum.DECIDE


class LocationSearch(Node):
    def prep(self, shared):
        return Shared(**shared)

    def exec(self, inputs: Shared):
        ip_info = IPInfo()
        with (
            console.status("[bold green]Getting user location...")
            if inputs.verbose
            else nullcontext()
        ):
            ip_info = ip_info.get_ip_info()
        if inputs.verbose:
            console.log(
                f"User is located in: '{ip_info.region}'. Date and time: '{ip_info.datetime}'"
            )
        return ip_info

    def post(self, shared, prep_res, exec_res: IPInfoResponse):
        shared_model = Shared.model_validate(shared)
        # Store the search results in our shared whiteboard
        shared_model.context = (
            shared_model.context
            + "\n\nUSER LOCATION:"
            + f"City: '{exec_res.city}'"
            + f"Region: '{exec_res.region}'"
            + f"Country: '{exec_res.country}'"
            + f"Coordinates: '{exec_res.loc}'"
            + f"Date and time: '{exec_res.datetime}'"
        )

        # Write back in place
        shared.clear()
        shared.update(shared_model.model_dump())

        # Always go back to the decision node after searching
        return CommonAcionEnum.DECIDE


class AnswerQuestion(Node):
    def prep(self, shared):
        return Shared(**shared)

    def exec(self, inputs: Shared):
        # Ask the LLM to create a helpful answer based on our research
        prompt = answer_question_prompt.format(
            question=inputs.question, context=inputs.context
        )
        with (
            console.status("[bold green]Drafting answer...")
            if inputs.verbose
            else nullcontext()
        ):
            response = call_llm(prompt=prompt, response_model=AnswerQuestionLLMResponse)
        return response

    def post(self, shared, prep_res, exec_res: AnswerQuestionLLMResponse):
        # Save the answer in our shared whiteboard
        shared_model = Shared.model_validate(shared)
        shared_model.answer = exec_res.answer

        # Write back in place
        shared.clear()
        shared.update(shared_model.model_dump())

        # We're done! No need to continue the flow.
        return AnswerQuestionActionEnum.DONE


class UserInput(Node):
    def prep(self, shared):
        return Shared(**shared)

    def exec(self, inputs: Shared):
        return typer.prompt(inputs.user_query)

    def post(self, shared, prep_res, exec_res: str):
        shared_model = Shared.model_validate(shared)
        shared_model.context = (
            shared_model.context
            + "\n\nUSER INPUT: "
            + f"User query: '{exec_res}'"
            + "\n\nUSER INPUT: "
        )
        shared.clear()
        shared.update(shared_model.model_dump())
        return CommonAcionEnum.DECIDE


class WebPage(Node):
    def prep(self, shared):
        return Shared(**shared)

    def exec(self, inputs: Shared):
        web_page_url = inputs.web_page_url
        with (
            console.status("[bold green]Reading web page...")
            if inputs.verbose
            else nullcontext()
        ):
            response = httpx.get(web_page_url)

        console.log(f":white_check_mark: Done reading web page {web_page_url}")
        soup = BeautifulSoup(response.text, "html.parser")
        return soup.get_text()

    def post(self, shared, prep_res, exec_res: str):
        shared_model = Shared.model_validate(shared)
        shared_model.context = (
            shared_model.context
            + f"\n\nWEB PAGE FOR URL {shared_model.web_page_url}: "
            + exec_res
        )
        shared.clear()
        shared.update(shared_model.model_dump())
        return CommonAcionEnum.DECIDE


class Agent:
    def __init__(self):
        # Nodes
        self.decide = DecideAction()
        self.search = SearchWeb()
        self.answer = AnswerQuestion()
        self.location = LocationSearch()
        self.user_input = UserInput()
        self.web_page = WebPage()

        # Connections
        self.decide - DecideActionEnum.SEARCH >> self.search
        self.decide - DecideActionEnum.ANSWER >> self.answer
        self.decide - DecideActionEnum.LOCATION >> self.location
        self.decide - DecideActionEnum.USER_INPUT >> self.user_input
        self.decide - DecideActionEnum.WEB_PAGE >> self.web_page
        self.search - CommonAcionEnum.DECIDE >> self.decide
        self.location - CommonAcionEnum.DECIDE >> self.decide
        self.user_input - CommonAcionEnum.DECIDE >> self.decide
        self.web_page - CommonAcionEnum.DECIDE >> self.decide

        # Flow
        self.flow = Flow(start=self.decide)

        console.log(f"Using model: {settings.model}")

    def run(self, query: str, verbose: bool = False):
        shared_dict = Shared(question=query, verbose=verbose).model_dump()
        with (
            console.status("[bold green]Running agent...")
            if not verbose
            else nullcontext()
        ):
            flow = Flow(start=self.decide)
            flow.run(shared_dict)
        return shared_dict.get("answer")

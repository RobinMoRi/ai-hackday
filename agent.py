from contextlib import nullcontext
from typing import Callable, ParamSpec, Type, TypeVar

import httpx
import typer
from bs4 import BeautifulSoup
from ddgs import DDGS
from ddgs.exceptions import DDGSException
from pocketflow import Flow, Node
from rich.console import Console

from actions import ACTION_SPACE
from api import IPInfo, IPInfoResponse, OpenAIClient
from prompts import render
from schemas import (
    AnswerAction,
    AnswerNodeLLMResponse,
    CommonAction,
    DecisionNodeAction,
    DecisionNodeLLMResponse,
    SearchWebApiResponse,
    Shared,
)
from settings import settings

openai_client = OpenAIClient()
console = Console()

T = TypeVar("T")
P = ParamSpec("P")
R = TypeVar("R")


def format_message(message: str, color: str | None = None, emoji: str | None = None):
    if emoji:
        message = f"{emoji} {message}"
    if color:
        message = f"[{color}]{message}"
    return f"{message}\n"


class BaseNode(Node):
    def prep(self, shared) -> Shared:
        return Shared(**shared)

    def call_llm(
        self,
        system_prompt: str,
        user_prompt: str,
        response_model: Type[T],
    ) -> T:
        return openai_client.parse(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            response_model=response_model,
        )

    def update_shared(self, old_shared: dict, new_shared: Shared):
        # Cap context to most recent N chars
        if new_shared.context and len(new_shared.context) > settings.context_max_length:
            new_shared.context = new_shared.context[-settings.context_max_length :]
        old_shared.clear()
        old_shared.update(new_shared.model_dump())

    def log(
        self,
        message: str,
        color: str | None = None,
        emoji: str | None = None,
    ):
        return console.log(format_message(message, color, emoji))

    def status(
        self,
        message: str,
        color: str | None = None,
        emoji: str | None = None,
        theme: str = "green",
    ):
        return console.status(
            format_message(message, color, emoji), spinner="point", spinner_style=theme
        )

    def log_call(
        self,
        status: str,
        shared: Shared,
        func: Callable[P, R],
        color: str = "",
        emoji: str = "",
        *args: P.args,
        **kwargs: P.kwargs,
    ) -> R:
        if shared.verbose:
            with self.status(status, color=color, emoji=emoji, theme=shared.theme):
                response = func(*args, **kwargs)
            return response
        return func(*args, **kwargs)


class DecisionNode(BaseNode):
    def exec(self, inputs: Shared):
        prompts = render(
            prompt_id="decision",
            shared=inputs,
            extra={"action_space": [a.model_dump() for a in ACTION_SPACE]},
        )
        response = self.log_call(
            status="Thinking",
            shared=inputs,
            func=self.call_llm,
            system_prompt=prompts.system,
            user_prompt=prompts.user,
            response_model=DecisionNodeLLMResponse,
        )

        if inputs.verbose:
            self.log(
                message=response.thinking,
                color="bright_black",
                emoji=":thought_balloon:",
            )

        return response

    def post(self, shared: dict, _, exec_res: DecisionNodeLLMResponse):
        # If the LLM decided to search, save the search query
        shared_model = Shared.model_validate(shared)
        if exec_res.action == DecisionNodeAction.SEARCH:
            shared_model.search_query = exec_res.search_query
        if exec_res.action == DecisionNodeAction.USER_INPUT:
            shared_model.user_query = exec_res.user_query
        if exec_res.action == DecisionNodeAction.WEB_PAGE:
            shared_model.web_page_url = exec_res.web_page_url

        # Write back in place so the original dict mutates
        self.update_shared(shared, shared_model)

        # Decide which action to take next
        return exec_res.action


class WebSearchNode(BaseNode):
    def exec(self, inputs: Shared) -> str:
        search_client = DDGS()

        normalized = (inputs.search_query or "").strip().lower()
        if normalized and any(
            normalized == (q or "").strip().lower()
            for q in (inputs.search_history or [])
        ):
            if inputs.verbose:
                self.log(
                    message=f"Skipping duplicate search for '{inputs.search_query}'",
                    color="bold yellow",
                    emoji=":wastebasket:",
                )
            return f"Duplicate search skipped: '{inputs.search_query}'. This query was already searched. Choose a meaningfully different query or read one of the URLs listed above."

        try:
            results = self.log_call(
                status="Searching the web",
                shared=inputs,
                func=search_client.text,
                query=inputs.search_query,
                max_results=5,
            )
        except DDGSException as e:
            self.log(
                message=f"Error searching the web: {e}",
                color="bold yellow",
                emoji=":x:",
            )
            results = []

        if inputs.verbose:
            self.log(
                message=f"Search complete for [{inputs.theme}]'{inputs.search_query}'",
                emoji=":white_check_mark:",
            )

        return f"Results for: {inputs.search_query}\n{SearchWebApiResponse(results=results).formatted}"

    def post(self, shared: dict, prep_res, exec_res: str):
        shared_model = Shared.model_validate(shared)

        if shared_model.search_query:
            shared_model.search_history = shared_model.search_history or []
            if shared_model.search_query not in shared_model.search_history:
                shared_model.search_history.append(shared_model.search_query)

        shared_model.context = (
            shared_model.context
            + "\n\nSEARCH: "
            + (shared_model.search_query or "")
            + "\nRESULTS: "
            + (exec_res if len(exec_res) > 0 else "No results found")
        )

        self.update_shared(shared, shared_model)
        return CommonAction.DECIDE


class LocationSearchNode(BaseNode):
    def exec(self, inputs: Shared):
        ip_info = IPInfo()

        ip_info = self.log_call(
            status="Getting user location",
            shared=inputs,
            func=ip_info.get_ip_info,
        )

        if inputs.verbose:
            self.log(
                message=f"User is located in: [{inputs.theme}]'{ip_info.region}'[/{inputs.theme}]. Date and time: [{inputs.theme}]'{ip_info.datetime}'[/{inputs.theme}]",
            )

        return ip_info

    def post(self, shared: dict, prep_res, exec_res: IPInfoResponse):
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

        self.update_shared(shared, shared_model)

        return CommonAction.DECIDE


class UserInputNode(BaseNode):
    def exec(self, inputs: Shared):
        return typer.prompt(inputs.user_query + "\n\n", prompt_suffix=">")

    def post(self, shared: dict, prep_res, exec_res: str):
        shared_model = Shared.model_validate(shared)
        shared_model.context = (
            shared_model.context + "\n\nUSER INPUT: " + f"User query: '{exec_res}'"
        )
        self.update_shared(shared, shared_model)
        return CommonAction.DECIDE


class WebPageNode(BaseNode):
    def exec(self, inputs: Shared):
        web_page_url = inputs.web_page_url

        # Skip rereads
        if web_page_url and web_page_url in (inputs.read_urls or []):
            if inputs.verbose:
                self.log(
                    message=f"Skipping already read web page {web_page_url}",
                    color="bold yellow",
                    emoji=":wastebasket:",
                )
            return f"Duplicate read skipped for URL {web_page_url}. This page was already read. Pick a different URL from search results or proceed to answering."

        response = self.log_call(
            status="Reading web page",
            shared=inputs,
            func=httpx.get,
            url=web_page_url,
        )

        if inputs.verbose:
            self.log(
                message=f"Done reading web page {web_page_url}",
                emoji=":white_check_mark:",
            )

        soup = BeautifulSoup(response.text, "html.parser")
        return soup.get_text()

    def post(self, shared: dict, prep_res, exec_res: str):
        shared_model = Shared.model_validate(shared)

        if exec_res:
            shared_model.context = (
                shared_model.context
                + f"\n\nWEB PAGE FOR URL {shared_model.web_page_url}: "
                + exec_res
            )

            # Track read URL
            if shared_model.web_page_url:
                shared_model.read_urls = shared_model.read_urls or []
                if shared_model.web_page_url not in shared_model.read_urls:
                    shared_model.read_urls.append(shared_model.web_page_url)

        self.update_shared(shared, shared_model)
        return CommonAction.DECIDE


class AnswerNode(BaseNode):
    def exec(self, inputs: Shared):
        # Ask the LLM to create a helpful answer based on our research
        prompts = render(prompt_id="answer", shared=inputs)

        response = self.log_call(
            status="Drafting answer",
            shared=inputs,
            func=self.call_llm,
            system_prompt=prompts.system,
            user_prompt=prompts.user,
            response_model=AnswerNodeLLMResponse,
        )

        return response

    def post(self, shared: dict, prep_res, exec_res: AnswerNodeLLMResponse):
        # Save the answer in our shared whiteboard
        shared_model = Shared.model_validate(shared)
        shared_model.answer = exec_res.answer
        shared_model.follow_up_question = exec_res.follow_up_question

        # Track answer history (cap to last 5 to control context size)
        if exec_res.answer:
            shared_model.answers_history = shared_model.answers_history or []
            shared_model.answers_history.append(exec_res.answer)
            if len(shared_model.answers_history) > 5:
                shared_model.answers_history = shared_model.answers_history[-5:]

        self.update_shared(shared, shared_model)

        # We're done! No need to continue the flow.
        return AnswerAction.DONE


class Agent:
    def __init__(self):
        # Nodes
        self.decide = DecisionNode()
        self.search = WebSearchNode()
        self.answer = AnswerNode()
        self.location = LocationSearchNode()
        self.user_input = UserInputNode()
        self.web_page = WebPageNode()

        # Connections
        self.decide - DecisionNodeAction.SEARCH >> self.search
        self.decide - DecisionNodeAction.ANSWER >> self.answer
        self.decide - DecisionNodeAction.LOCATION >> self.location
        self.decide - DecisionNodeAction.USER_INPUT >> self.user_input
        self.decide - DecisionNodeAction.WEB_PAGE >> self.web_page
        self.search - CommonAction.DECIDE >> self.decide
        self.location - CommonAction.DECIDE >> self.decide
        self.user_input - CommonAction.DECIDE >> self.decide
        self.web_page - CommonAction.DECIDE >> self.decide

        # Flow
        self.flow = Flow(start=self.decide)

        # Shared dict
        self.shared_dict: dict | None = None

    def reset(self):
        self.shared_dict = Shared(verbose=False).model_dump()
        self.flow = Flow(start=self.decide)

    def run(self, query: str, verbose: bool = False, theme: str = "green"):
        if not self.shared_dict:
            self.shared_dict = Shared(
                question=query, verbose=verbose, theme=theme
            ).model_dump()
        else:
            shared_model = Shared.model_validate(self.shared_dict)
            shared_model.clear_transient()
            shared_model.question = query
            shared_model.verbose = verbose or shared_model.verbose
            shared_model.theme = theme
            self.shared_dict.clear()
            self.shared_dict.update(shared_model.model_dump())

        with (
            console.status(
                f"[bold {theme}]Running agent", spinner="point", spinner_style=theme
            )
            if not verbose
            else nullcontext()
        ):
            flow = Flow(start=self.decide)
            flow.run(self.shared_dict)
        return self.shared_dict.get("answer"), self.shared_dict.get(
            "follow_up_question"
        )

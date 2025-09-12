from contextlib import nullcontext

import typer
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.prompt import Prompt

from agent import Agent
from api import OpenAIClient
from prompts import render, welcome_message
from schemas import IntroductionNodeLLMResponse, Shared
from settings import settings

app = typer.Typer()
console = Console()


@app.callback(invoke_without_command=True)
def _default(
    ctx: typer.Context,
    verbose: bool = typer.Option(False, "--verbose", help="Enable verbose mode"),
    theme: str = typer.Option("green", "--theme", help="Theme color"),
):
    if ctx.invoked_subcommand is None:
        search(verbose=verbose, theme=theme)


@app.command()
def search(verbose: bool = False, theme: str = "green"):
    agent = Agent()
    openai_client = OpenAIClient()

    try:
        rendered = render("introduction", Shared())
        with (
            console.status("Preparing", spinner="point", spinner_style=theme)
            if verbose
            else nullcontext()
        ):
            response = openai_client.parse(
                system_prompt=rendered.system,
                user_prompt=rendered.user,
                response_model=IntroductionNodeLLMResponse,
            )
        console.print(
            Panel(
                renderable=welcome_message.format(
                    model=settings.model, app_name=settings.app_name
                ),
                border_style=theme,
                title_align="left",
                width=80,
            )
        )
        prompt = typer.prompt(
            f"\n{response.greeting}\n",
            prompt_suffix=">",
        )
        while True:
            try:
                answer, follow_up_question = agent.run(
                    prompt, verbose=verbose, theme=theme
                )
                if answer:
                    console.print(
                        Panel(
                            renderable=Markdown(answer),
                            title="Answer",
                            border_style="bright_black",
                        )
                    )
                    follow_up = follow_up_question if follow_up_question else ""
                    prompt = typer.prompt(f"\n{follow_up}\n", prompt_suffix=">")
                else:
                    console.print(
                        Panel(
                            "[yellow]No answer produced[/yellow]",
                            title="Answer",
                            border_style="red",
                        )
                    )
            except (KeyboardInterrupt, typer.Abort):
                console.print("\n[bright_black]Goodbye![/bright_black]")
                return
            except Exception as e:
                console.print(
                    Panel(
                        renderable=f"[red]An error occurred:[/red] {e}",
                        title="Error",
                        border_style="red",
                    )
                )
                agent.reset()
                prompt = Prompt.ask("\nLet's start over. What would you like to ask?\n")

    except (KeyboardInterrupt, typer.Abort):
        console.print("\n[bright_black]Goodbye![/bright_black]")


if __name__ == "__main__":
    app()

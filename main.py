import typer
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.prompt import Prompt

from agent import Agent
from prompts import welcome_message
from settings import settings

app = typer.Typer()
console = Console()


@app.command()
def search(verbose: bool = False):
    agent = Agent()
    console.print(
        Panel(
            renderable=welcome_message.format(
                model=settings.model, app_name=settings.app_name
            ),
            border_style="green",
            title_align="left",
            width=80,
        )
    )
    try:
        prompt = Prompt.ask("\nHi! :wave: What's on your mind?\n")
        while True:
            try:
                answer, follow_up_question = agent.run(prompt, verbose=verbose)
                if answer:
                    console.print(
                        Panel(
                            renderable=Markdown(answer),
                            title="Answer",
                            border_style="bright_black",
                        )
                    )
                    follow_up = follow_up_question if follow_up_question else ""
                    prompt = Prompt.ask(f"\n{follow_up}\n")
                else:
                    console.print(
                        Panel(
                            "[yellow]No answer produced[/yellow]",
                            title="Answer",
                            border_style="red",
                        )
                    )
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

    except KeyboardInterrupt:
        console.print("\n[bright_black]Goodbye![/bright_black]")


if __name__ == "__main__":
    app()

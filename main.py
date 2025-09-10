import typer
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.prompt import Prompt

from agent import Agent

app = typer.Typer()
console = Console()


@app.command()
def search(verbose: bool = False):
    prompt = Prompt.ask("\nHi! :wave: What's on your mind?\n")
    agent = Agent()
    answer = agent.run(prompt, verbose=verbose)
    if answer:
        console.print(Panel(Markdown(answer), title="Answer", border_style="green"))
    else:
        console.print(
            Panel(
                "[yellow]No answer produced[/yellow]",
                title="Answer",
                border_style="red",
            )
        )


if __name__ == "__main__":
    app()

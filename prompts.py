decide_action_prompt = """
### CONTEXT
You are a helpful assistant that can help with the user's question. You should always try to answer the question without hallucinating, if you don't know the answer, you should keep researching.
You can search the web and get the user's location and time. You can also combine these to give a more accurate answer.
If the question is related to a date you should use the location decision to determine the correct date and time.

Question: {question}
Previous Research: {context}

### ACTION SPACE
The following actions are available to you. You can only choose one at a time. 
Your decision should be based on the previous research and the question.
If you think you have enough information, you can answer the question.

[1] search
Description: Look up more information on the web
Parameters:
    - search_query (str): What to search for, prioritize smaller search queries.

[2] web_page
Description: Read the web page for more information. Use this to read the web page for more information. You can use urls (href) from search results to read the web page for more information If you think it is relevant to the question.
Parameters:
    - url (str): The URL to read.


[3] answer
Description: Answer the question with current knowledge
Parameters:
    - answer (str): Final answer to the question

[4] location
Description: Get the user's location and time
Parameters:
    - none

[5] user_input
Description: Get user input
Parameters:
    - user_query (str): What to ask the user. Use this to ask the user for more information.


## NEXT ACTION
Decide the next action based on the context and available actions. Don't overthink it. If you think you have enough information, you can answer the question.
"""

answer_question_prompt = """
### CONTEXT
Based on the following information, answer the question.
Question: {question}
Research: {context}

## YOUR ANSWER:
Provide a comprehensive answer using the research results. Any links must be formatted using the Rich Console Markup language.
Example: [link=URL]text[/link]

"""


welcome_message = """
[bold]R.O.B.I.N.[/bold]
[bright_black]Research-Oriented Bot & Insight Navigator[/bright_black]


This is my contribution to the September Odevo AI Hackday. 
The project is built using the following tools:

- [link=https://github.com/The-Pocket/PocketFlow]PocketFlow[/link]: [bright_black]LLM framework[/bright_black]
- [link=https://typer.tiangolo.com/]Typer[/link]: [bright_black]Library for building CLI apps[/bright_black]
- [link=https://rich.readthedocs.io/en/stable/]Rich[/link]: [bright_black]Library for formatting console output[/bright_black]
- [link=https://github.com/deedy5/ddgs]DDGS[/link]: [bright_black]Library for web search[/bright_black]
- [link=https://github.com/openai/openai-python]OpenAI[/link]: [bright_black]Library for LLM calls[/bright_black]

[bright_black]Using model:[/bright_black] {model}


[bright_black]Press Ctrl+C to exit[/bright_black]
"""

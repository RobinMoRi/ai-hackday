decide_action_prompt = """
### CONTEXT
You are a helpful assistant that can help with the user's question. 
You can search the web and get the user's location and time. You can also combine these to give a more accurate answer.

Question: {question}
Previous Research: {context}

### ACTION SPACE
The following actions are available to you. You can only choose one at a time. 
Your decision should be based on the previous research and the question.
If you think you have enough information, you can answer the question.

[1] search
Description: Look up more information on the web
Parameters:
    - query (str): What to search for

[2] answer
Description: Answer the question with current knowledge
Parameters:
    - answer (str): Final answer to the question

[3] location
Description: Get the user's location and time
Parameters:
    - none

[4] user_input
Description: Get user input
Parameters:
    - query (str): What to ask the user. Use this to ask the user for more information.

[5] web_page
Description: Read the web page for more information. Use this to read the web page for more information. You can use urls from search results to read the web page for more information.
Parameters:
    - url (str): The URL to read.

## NEXT ACTION
Decide the next action based on the context and available actions. Don't overthink it. If you think you have enough information, you can answer the question.
"""

answer_question_prompt = """
### CONTEXT
Based on the following information, answer the question.
Question: {question}
Research: {context}

## YOUR ANSWER:
Provide a comprehensive answer using the research results.
"""

from ollama import Client

#ollama_url = 'https://ollama.medien.ifi.lmu.de'
ollama_url = 'http://127.0.0.1:11434'

def chat(model, messages, tools=None):
    """
    Function to chat with an agent using the Ollama client.

    Args:
        model (str): The model to use for the chat.
        messages (list): A list of messages to send to the agent.
        tools (list, optional): Tool descriptions for function calling.

    Returns:
        str: The content of the agent's response.
    """
    client = Client(host=ollama_url)
    kwargs = {'model': model, 'messages': messages}
    if tools:
        kwargs['tools'] = tools
    response = client.chat(**kwargs)
    return response

def create_model(model_name, system_prompt, from_="llama3.2", ):
    """
    Function to create a model using the Ollama client.

    Args:
        model_name (str): The name of the model to create.
        system_prompt (str): The system prompt for the model.
        from_ (str): The base model to create from, default is 'llama3.2'.

    Returns:
        None

    """
    client = Client(host=ollama_url)
    response = client.create(model=model_name, from_=from_, system=system_prompt)
    return response

def list_models():
    """
    Function to list all models using the Ollama client.

    Returns:
        list: A list of model names.
    """
    client = Client(host=ollama_url)
    response = client.list()
    return [model.model for model in response.models]

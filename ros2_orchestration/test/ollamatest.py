from ollama import Client

client = Client(
    # host='https://ollama.medien.ifi.lmu.de',
    host = 'http://127.0.0.1:11434'
)
response = client.chat(model='llama3.2', messages=[
    {
    'role': 'user',
    'content': 'Why is the sky blue?',
    }
    ,])
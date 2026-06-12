import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=os.environ["OPENROUTER_API_KEY"],
)

def call_model(prompt: str) -> str:
    """
    Make a single chat completion call.
    Print the full response object first and understand its structure.
    Then return just the assistant's text.
    """
    response = client.chat.completions.create(
        model="deepseek/deepseek-v4-flash",
        messages=[
            {"role":"developer","content":"talk like a 2 year old baby, u have the knowledge of a 2 year old only, u do not know any capitals"},
            {"role": "user", "content": prompt}
        ],
    )
    # TODO: try adding a system prompt with different instructions and guidelines
    # TODO: inspect `response` before you extract anything from it
    # What's in response.choices? What's in response.usage?
    print(response.__pydantic_fields__.keys())
    print(response.choices[0].__pydantic_fields__.keys())
    print(response.usage.__pydantic_fields__.keys())
    print(response.usage.total_tokens)
    print(response.model)
    return response.choices[0].message.content

if __name__ == "__main__":
    print(call_model("What is the capital of Australia?"))
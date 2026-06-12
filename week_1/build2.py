import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=os.environ["OPENROUTER_API_KEY"],
)

def run_chatbot():
    context="You are a helpful assistant. Be precise and concicse in your answers. Try to engage with the user in a professional level."
    messages=[
        {
            "role":"developer","content":context
        }
    ]
    last_used_tokens=0
    total_used_tokens=0
    """
    A terminal chatbot that holds a coherent multi-turn conversation.

    Your implementation should:
    - Start with a system message that sets the assistant's behaviour.
    - Maintain a `messages` list with alternating user/assistant turns.
    - Append the assistant's reply to `messages` after each call.
    - Resend the full history on every API call.
    - Allow the user to type 'exit' or 'quit' to end the session.

    Stretch:
    - Add a '/reset' command that clears history so you can feel context loss live.
    - Add a '/tokens' command that prints response.usage after the last call.
    """

    print("Chat started. Type 'exit' to quit.\n")

    while True:
        # TODO: take user input
        message=input("USER: ")
        if message.strip().lower()=="exit" or message.strip().lower()=="quit":
            messages=[
                {"role":"developer","content":context}
            ]
            print("The chat has ended")
            break
        if message=="/reset":
            messages=[
                {"role":"developer","content":context}
            ]
            print("Context reset")
            continue
        if message=="/tokens":
            print("Tokens used in last message: ",last_used_tokens)
            print("Total tokens used: ",total_used_tokens)
            continue 
        # TODO: append the user turn to messages
        messages.append({"role":"user","content":message})
        # TODO: call the API with the full messages list
        response=client.chat.completions.create(
        model="deepseek/deepseek-v4-flash",
        messages=messages
        )
        # TODO: extract the assistant's reply
        reply=response.choices[0].message.content
        # TODO: append the assistant turn to messages
        messages.append({"role":"assistant","content":reply})
        # TODO: print the reply
        print(reply)
        last_used_tokens=response.usage.total_tokens
        total_used_tokens+=last_used_tokens
        continue
    pass

if __name__ == "__main__":
    run_chatbot()
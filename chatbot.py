import os
from openai import OpenAI
from dotenv import load_dotenv
import sys

load_dotenv()

client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=os.environ["OPENROUTER_API_KEY"],
)
class chatbot:
    def __init__(self,model="deepseek/deepseek-v4-flash"):
        self.model=model
        self.context="You are a helpful assistant. Be precise and concicse in your answers. Try to engage with the user in a professional level. You will be provided the last 10 message history. When prompted to summarise the conversation, summarise previous messages into a single text"
        self.last_used_tokens=0
        self.total_used_tokens=0
        self.n=0
        self.start_system()
        pass

    def start_system(self):
        while True:
            action=self.main_menu()
            if action=="run":
                self.messages=[
                    {"role":"system","content":self.context}
                ]
                self.roleprompt()
                self.run()
            elif action=="exit":
                self.quit()

    def main_menu(self):
        print("Type 'chat' to start the chat.\nType 'exit' to quit the bot.\nType /reset to reset chat history.\nType 'back' to return to main menu")
        inireply=input("").strip().lower()
        if inireply=="chat":
            return "run"
        elif inireply=="exit":
            return "exit"
        elif inireply=="/reset":
            self.reset()
            return ""
        elif inireply=="back":
            return ""
        else:
            print("Invalid command")
            return "" 

    def run(self):
        while True:
            self.message=input("USER: ")
            if self.message=="exit" or self.message=="quit":
                self.quit()
                break
            if self.message=="/reset":
                self.reset()
                self.roleprompt()
                continue
            if self.message=="/tokens":
                print("Tokens used in last message: ",self.last_used_tokens)
                print("Total tokens used: ",self.total_used_tokens)
                continue 
            if self.message=="back":
                break
            self.messages.append({"role":"user","content":self.message})
            self.response=self.sendrequest()
            self.n+=1
            self.reply=self.response.choices[0].message.content
            self.messages.append({"role":"assistant","content":self.reply})
            print("ASSISTANT: ",self.reply)
            self.last_used_tokens=self.response.usage.total_tokens
            self.total_used_tokens+=self.last_used_tokens
            if self.n==10 or self.last_used_tokens>120000:
                self.summarise()
            continue
        pass
    
    def sendrequest(self):
        return client.chat.completions.create(
            model="deepseek/deepseek-v4-flash",
            messages=self.messages,
            extra_body={"route":"fallback","models":["qwen/qwen3-235b-a22b:free","x-ai/grok-3-mini-beta:free","meta-llama/llama-4-scout:free"]}
            )
    
    def reset(self):
        self.messages=[
            {"role":"system","content":self.context}
        ]
        print("Chat history has been erased")
        self.n=0
        self.total_used_tokens=0
        pass

    def quit(self):
        self.messages=[
            {"role":"system","content":self.context}
        ]
        print("The chat has ended")
        sys.exit()
    
    def summarise(self):
        print("Reached chat limit. Compacting conversation history...")
        self.messages.append({"role":"user","content":"Summarise the chat history into a single text only and all important information and context needed in the conversation further"})
        self.response=self.sendrequest()
        self.n=1
        self.summary=self.response.choices[0].message.content
        self.messages=[{"role":"system","content":self.context},{"role":"system","content":f"Here is the chat till now summarised: {self.summary}"},self.role_promp]
        summary_tokens = self.response.usage.total_tokens
        self.last_used_tokens = summary_tokens
        self.total_used_tokens += summary_tokens
        pass
    
    def roleprompt(self):
        print("Enter the specific role you want the chatbot to play. Type 'assistant' for a normal bot, 'code' for it to specifically focus on coding or any custom command.")
        self.role=input("")
        self.role_promp={"role":"system","content":f"Your role for this conversation is {self.role}. Focus on this domain/role only. Tell the user to restart the conversation using '/reset' if he/she wants a different expertise."}
        self.messages.append(self.role_promp)
        pass

if __name__ == "__main__":
    chatbot()
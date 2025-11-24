"""Test llama-4-scout model directly"""
import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

client = OpenAI(
    api_key=os.getenv("JETSTREAM_API_KEY"),
    base_url=os.getenv("JETSTREAM_BASE_URL")
)

print("Testing llama-4-scout...")
try:
    response = client.chat.completions.create(
        model="llama-4-scout",
        messages=[{"role": "user", "content": "Say 'Hello from llama-4-scout!'"}],
        max_tokens=50,
        temperature=0.7
    )
    print(f"Response: {response.choices[0].message.content}")
except Exception as e:
    print(f"Error: {e}")

"""Quick test to list available models on Jetstream"""
import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

client = OpenAI(
    api_key=os.getenv("JETSTREAM_API_KEY"),
    base_url=os.getenv("JETSTREAM_BASE_URL")
)

print("Fetching available models from Jetstream...")
try:
    models = client.models.list()
    print(f"\nAvailable models ({len(models.data)}):")
    for model in models.data:
        print(f"  - {model.id}")
except Exception as e:
    print(f"Error: {e}")

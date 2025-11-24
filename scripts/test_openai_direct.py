"""Direct test of Jetstream connection"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from dotenv import load_dotenv
load_dotenv()

print("Testing OpenAI package and Jetstream connection...")
print(f"LLM_PROVIDER: {os.getenv('LLM_PROVIDER')}")
print(f"JETSTREAM_BASE_URL: {os.getenv('JETSTREAM_BASE_URL')}")
print(f"OPENAI_MODEL: {os.getenv('OPENAI_MODEL')}")

try:
    from openai import OpenAI
    import openai
    print(f"\n✅ OpenAI package version: {openai.__version__}")
    
    # Test creating client
    client = OpenAI(
        api_key=os.getenv("JETSTREAM_API_KEY"),
        base_url=os.getenv("JETSTREAM_BASE_URL")
    )
    print("✅ OpenAI client created successfully (no proxies error!)")
    
    # Test simple completion
    print("\nSending test request to Jetstream...")
    response = client.chat.completions.create(
        model=os.getenv("OPENAI_MODEL", "DeepSeek-R1"),
        messages=[{"role": "user", "content": "Say 'Hello from Jetstream!' and nothing else."}],
        timeout=30
    )
    
    print(f"\n✅ SUCCESS! Response: {response.choices[0].message.content}")
    
except Exception as e:
    print(f"\n❌ ERROR: {e}")
    import traceback
    traceback.print_exc()

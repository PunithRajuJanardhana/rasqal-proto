"""
Test Jetstream OpenWebUI with correct /api/chat/completions endpoint.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from dotenv import load_dotenv
load_dotenv()

def test_openwebui_correct():
    print("=" * 70)
    print("Jetstream OpenWebUI Test (Correct Endpoint)")
    print("=" * 70)
    
    api_key = os.getenv("JETSTREAM_API_KEY")
    
    print(f"\nAPI Key: {'✓ set' if api_key else '✗ NOT SET'}")
    
    if not api_key:
        print("\n❌ ERROR: JETSTREAM_API_KEY not set")
        return False
    
    try:
        from openai import OpenAI
        print("✓ openai package available\n")
    except ImportError:
        print("❌ openai package not installed")
        return False
    
    # Correct OpenWebUI configuration
    base_url = "https://llm.jetstream-cloud.org/api"
    
    # Test with different available models
    models_to_test = [
        "llama3.1-8b",
        "DeepSeek-R1",
        "llama-4-scout",
        "gpt-oss-120b"
    ]
    
    print(f"Testing URL: {base_url}")
    print(f"Endpoint will be: {base_url}/chat/completions\n")
    
    test_prompt = "Generate a brief multiple choice question about race conditions in concurrent programming with 4 answer choices."
    
    for model in models_to_test:
        print(f"Testing model: {model}...")
        
        try:
            client = OpenAI(
                api_key=api_key,
                base_url=base_url,
                timeout=20
            )
            
            response = client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": test_prompt}],
                max_tokens=400
            )
            
            result = response.choices[0].message.content
            
            print(f"✅ SUCCESS!\n")
            print(f"Response preview:")
            print("-" * 70)
            print(result[:500])
            if len(result) > 500:
                print("... (truncated)")
            print("-" * 70)
            
            print(f"\n{'='*70}")
            print("✅ JETSTREAM IS WORKING!")
            print(f"{'='*70}")
            print(f"Configuration in .env:")
            print(f"  LLM_PROVIDER=openai")
            print(f"  JETSTREAM_BASE_URL={base_url}")
            print(f"  OPENAI_MODEL={model}")
            print(f"  JETSTREAM_API_KEY=sk-08e9...")
            print(f"\nRestart your server:")
            print(f"  uvicorn app.main:app --reload --env-file .env --port 8001")
            print(f"{'='*70}")
            return True
            
        except Exception as e:
            error_str = str(e)[:250]
            print(f"❌ Failed: {error_str}\n")
            continue
    
    print(f"{'='*70}")
    print("❌ All models failed")
    print("\nCheck:")
    print("  - VPN connected?")
    print("  - API key valid?")
    print("  - Model names correct?")
    print(f"{'='*70}")
    return False

if __name__ == "__main__":
    success = test_openwebui_correct()
    sys.exit(0 if success else 1)

"""
Help diagnose Jetstream configuration.
This script tests common Jetstream endpoint patterns.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from dotenv import load_dotenv
load_dotenv()

def test_endpoint(base_url, api_key, model):
    """Test a specific endpoint configuration."""
    try:
        from openai import OpenAI
        client = OpenAI(api_key=api_key, base_url=base_url, timeout=10)
        response = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": "Say 'test successful' if you can read this."}],
            max_tokens=20
        )
        return True, response.choices[0].message.content
    except Exception as e:
        return False, str(e)

def main():
    api_key = os.getenv("JETSTREAM_API_KEY")
    
    print("=" * 70)
    print("Jetstream Configuration Finder")
    print("=" * 70)
    print(f"\nAPI Key: {api_key[:20]}..." if api_key else "❌ No API key found")
    
    if not api_key:
        print("\nSet JETSTREAM_API_KEY in .env first!")
        return
    
    # Common Jetstream endpoint patterns
    endpoints = [
        ("https://jetstream-cloud.org/api/v1", ["gpt-3.5-turbo", "llama-2-7b-chat"]),
        ("https://polaris.jetstream-cloud.org/v1", ["gpt-3.5-turbo", "gemini-1.5-flash"]),
        ("https://api.jetstream-cloud.org/v1", ["gpt-4", "gpt-3.5-turbo"]),
        ("https://jetstream2.exosphere.app/v1", ["gpt-3.5-turbo"]),
    ]
    
    print("\nTesting common Jetstream endpoints...\n")
    
    for base_url, models in endpoints:
        print(f"Testing: {base_url}")
        for model in models:
            print(f"  Model: {model}...", end=" ")
            success, result = test_endpoint(base_url, api_key, model)
            if success:
                print(f"✅ SUCCESS!")
                print(f"  Response: {result}")
                print(f"\n{'='*70}")
                print("✅ FOUND WORKING CONFIGURATION:")
                print(f"  JETSTREAM_BASE_URL={base_url}")
                print(f"  OPENAI_MODEL={model}")
                print(f"  LLM_PROVIDER=openai")
                print(f"{'='*70}")
                return
            else:
                error_msg = result[:80] if len(result) > 80 else result
                print(f"❌ {error_msg}")
        print()
    
    print("=" * 70)
    print("❌ No working configuration found")
    print("\nNext steps:")
    print("1. Contact your professor for:")
    print("   - Exact Jetstream API endpoint URL")
    print("   - Available model names")
    print("   - Any special authentication requirements")
    print("2. Check if your key is active/not expired")
    print("3. Verify network access (VPN required?)")
    print("=" * 70)

if __name__ == "__main__":
    main()

"""
Test Jetstream with the official endpoints provided by your team.
Tests OpenWebUI proxy and direct model endpoints.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from dotenv import load_dotenv
load_dotenv()

def test_jetstream_endpoints():
    print("=" * 70)
    print("Jetstream Official Endpoint Test")
    print("=" * 70)
    
    api_key = os.getenv("JETSTREAM_API_KEY")
    
    print(f"\nAPI Key: {'✓ set' if api_key else '✗ NOT SET'}")
    
    if not api_key:
        print("\n❌ ERROR: JETSTREAM_API_KEY not set in .env")
        return False
    
    try:
        from openai import OpenAI
        print("✓ openai package available\n")
    except ImportError:
        print("❌ openai package not installed")
        return False
    
    # Test configurations from your team
    test_configs = [
        {
            "name": "OpenWebUI Proxy (Recommended)",
            "base_url": "https://llm.jetstream-cloud.org/api/v1",
            "models": ["DeepSeek-R1", "llama-4-scout", "gpt-oss-120b"]
        },
        {
            "name": "DeepSeek R1 Direct",
            "base_url": "https://llm.jetstream-cloud.org/sglang/v1",
            "models": ["DeepSeek-R1"]
        },
        {
            "name": "Llama 4 Scout Direct",
            "base_url": "https://llm.jetstream-cloud.org/llama-4-scout/v1",
            "models": ["llama-4-scout"]
        },
        {
            "name": "GPT-OSS-120B Direct",
            "base_url": "https://llm.jetstream-cloud.org/gpt-oss-120b/v1",
            "models": ["gpt-oss-120b"]
        }
    ]
    
    test_prompt = "Generate a simple multiple choice question about race conditions in concurrent programming. Include the question stem and 4 answer choices. Keep it brief."
    
    for config in test_configs:
        print(f"\n{'='*70}")
        print(f"Testing: {config['name']}")
        print(f"URL: {config['base_url']}")
        print(f"{'='*70}")
        
        for model in config['models']:
            print(f"\nModel: {model}...")
            
            try:
                client = OpenAI(
                    api_key=api_key,
                    base_url=config['base_url'],
                    timeout=15
                )
                
                response = client.chat.completions.create(
                    model=model,
                    messages=[{"role": "user", "content": test_prompt}],
                    max_tokens=300
                )
                
                result = response.choices[0].message.content
                
                print(f"✅ SUCCESS!")
                print(f"\nResponse preview:")
                print("-" * 70)
                print(result[:400])
                if len(result) > 400:
                    print("... (truncated)")
                print("-" * 70)
                
                print(f"\n{'='*70}")
                print("✅ WORKING CONFIGURATION FOUND!")
                print(f"{'='*70}")
                print(f"Add to .env:")
                print(f"  LLM_PROVIDER=openai")
                print(f"  JETSTREAM_BASE_URL={config['base_url']}")
                print(f"  OPENAI_MODEL={model}")
                print(f"  JETSTREAM_API_KEY={api_key[:20]}...")
                print(f"{'='*70}")
                return True
                
            except Exception as e:
                error_str = str(e)[:200]
                print(f"❌ Failed: {error_str}")
                continue
    
    print(f"\n{'='*70}")
    print("❌ None of the endpoints worked")
    print("\nPossible issues:")
    print("  - API key invalid or expired")
    print("  - Network/firewall blocking Jetstream")
    print("  - VPN required?")
    print(f"{'='*70}")
    return False

if __name__ == "__main__":
    success = test_jetstream_endpoints()
    sys.exit(0 if success else 1)

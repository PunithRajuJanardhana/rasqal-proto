"""
Test Jetstream using OpenAI-compatible API endpoint.
Many university Jetstream instances expose OpenAI-compatible endpoints.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from dotenv import load_dotenv
load_dotenv()

def test_openai_compatible():
    print("=" * 60)
    print("Jetstream OpenAI-Compatible Test")
    print("=" * 60)
    
    key = os.getenv("JETSTREAM_API_KEY")
    base_url = os.getenv("JETSTREAM_BASE_URL", "https://polaris.jetstream-cloud.org:8001/v1")
    
    print(f"\nConfiguration:")
    print(f"  API Key: {'✓ set' if key else '✗ NOT SET'}")
    print(f"  Base URL: {base_url}")
    
    if not key:
        print("\n❌ ERROR: JETSTREAM_API_KEY not set")
        return False
    
    # Try OpenAI client with custom base URL
    try:
        from openai import OpenAI
        print(f"\n✓ openai package available")
    except ImportError:
        print(f"\n❌ openai package not installed")
        print(f"   Run: python -m pip install openai")
        return False
    
    try:
        client = OpenAI(
            api_key=key,
            base_url=base_url
        )
        
        print(f"\nAttempting API call to {base_url}...")
        response = client.chat.completions.create(
            model="gemini-1.5-flash",  # or whatever model Jetstream exposes
            messages=[{
                "role": "user",
                "content": "Generate one simple MCQ about race conditions. Return JSON with: stem, choices (4 options), correct_index."
            }],
            temperature=0.7,
            max_tokens=500
        )
        
        result = response.choices[0].message.content
        print(f"\n✓ SUCCESS! Jetstream responded:")
        print("-" * 60)
        print(result)
        print("-" * 60)
        return True
        
    except Exception as e:
        print(f"\n❌ ERROR: {type(e).__name__}: {e}")
        print(f"\nTroubleshooting:")
        print(f"  1. Verify base URL is correct")
        print(f"  2. Check if key works in browser/Postman")
        print(f"  3. Try different model names (gpt-3.5-turbo, llama-2, etc.)")
        return False

if __name__ == "__main__":
    success = test_openai_compatible()
    print("\n" + "=" * 60)
    if success:
        print("✓ Jetstream OpenAI-compatible API works!")
        print("  Update .env: LLM_PROVIDER=openai")
    else:
        print("✗ Test failed")
    print("=" * 60)
    sys.exit(0 if success else 1)

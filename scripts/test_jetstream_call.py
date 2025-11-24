"""
Test script to validate Jetstream API connection and key.
Run this to check if your Jetstream key works before using the full app.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from dotenv import load_dotenv
load_dotenv()

def test_jetstream():
    print("=" * 60)
    print("Jetstream Connection Test")
    print("=" * 60)
    
    # Check environment variables
    provider = os.getenv("LLM_PROVIDER")
    key = os.getenv("JETSTREAM_API_KEY") or os.getenv("GEMINI_API_KEY")
    model = os.getenv("GEMINI_MODEL", "gemini-1.5-flash-latest")
    timeout = os.getenv("LLM_TIMEOUT_SECONDS", "12")
    
    print(f"\nEnvironment check:")
    print(f"  LLM_PROVIDER: {provider}")
    print(f"  JETSTREAM_API_KEY: {'✓ set' if key else '✗ NOT SET'}")
    print(f"  GEMINI_MODEL: {model}")
    print(f"  LLM_TIMEOUT_SECONDS: {timeout}")
    
    if not key:
        print("\n❌ ERROR: JETSTREAM_API_KEY not set in environment")
        print("   Add it to .env file or set it in your shell")
        return False
    
    # Check if google-generativeai is installed
    try:
        import google.generativeai as genai
        print(f"\n✓ google-generativeai package is installed")
    except ImportError as e:
        print(f"\n❌ ERROR: google-generativeai not installed")
        print(f"   Run: python -m pip install google-generativeai")
        return False
    
    # Try to configure and make a simple test call
    print(f"\nAttempting Jetstream API call...")
    print(f"  Model: {model}")
    
    try:
        genai.configure(api_key=key)
        model_obj = genai.GenerativeModel(model)
        
        # Simple test prompt
        test_prompt = "Generate one simple MCQ about race conditions in concurrent programming. Return JSON with keys: stem, choices (array of 4 strings), correct_index (0-3)."
        
        print(f"  Sending test prompt...")
        response = model_obj.generate_content(
            test_prompt,
            request_options={"timeout": int(timeout)}
        )
        
        result = response.text if hasattr(response, 'text') else str(response)
        print(f"\n✓ SUCCESS! Jetstream responded:")
        print("-" * 60)
        print(result[:500])  # Print first 500 chars
        if len(result) > 500:
            print(f"... (truncated, total length: {len(result)} chars)")
        print("-" * 60)
        return True
        
    except Exception as e:
        print(f"\n❌ ERROR: Jetstream call failed")
        print(f"   {type(e).__name__}: {e}")
        print(f"\nPossible causes:")
        print(f"  - Invalid API key")
        print(f"  - Network/firewall blocking Google API endpoints")
        print(f"  - Model name '{model}' not accessible with your key")
        print(f"  - Timeout too short (current: {timeout}s)")
        return False

if __name__ == "__main__":
    success = test_jetstream()
    print("\n" + "=" * 60)
    if success:
        print("✓ Jetstream is configured correctly!")
        print("  You can now use use_llm=true in the API endpoint")
    else:
        print("✗ Jetstream test failed - fix the errors above")
    print("=" * 60)
    sys.exit(0 if success else 1)

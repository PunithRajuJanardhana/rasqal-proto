"""Test MCQ generation directly"""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from dotenv import load_dotenv
load_dotenv()

from app.gen_llm import generate_mcq_from_lo

# Test with a learning objective from Module 1 (Concurrency)
lo_text = "Understand the concept of race conditions in concurrent programming"
module_name = "Concurrency and Synchronization"

print(f"Testing MCQ generation...")
print(f"LLM_PROVIDER: {os.getenv('LLM_PROVIDER')}")
print(f"JETSTREAM_BASE_URL: {os.getenv('JETSTREAM_BASE_URL')}")
print(f"OPENAI_MODEL: {os.getenv('OPENAI_MODEL')}")
print(f"\nGenerating question for: {lo_text}\n")

try:
    stem, choices, correct = generate_mcq_from_lo(lo_text, module_name=module_name)
    print(f"✅ Generated Question:")
    print(f"\nStem: {stem}")
    print(f"\nChoices:")
    for i, choice in enumerate(choices):
        marker = "✓" if choice == correct else " "
        print(f"  [{marker}] {i+1}. {choice}")
    print(f"\nCorrect Answer: {correct}")
except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()

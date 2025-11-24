"""Direct test of question generation with llama-4-scout"""
import sys
sys.path.insert(0, 'c:/Users/punit/Desktop/rasqal-mvp-new')

from app.gen_llm import generate_mcq_from_lo
from dotenv import load_dotenv

load_dotenv()

print("Generating question with llama-4-scout...")
print("This should be much faster than DeepSeek-R1\n")

try:
    stem, choices, answer = generate_mcq_from_lo(
        lo_text='Understand race conditions',
        module_name='Concurrency & Threads'
    )
    
    print(f"✓ SUCCESS!\n")
    print(f"Question: {stem}\n")
    print("Choices:")
    for i, choice in enumerate(choices, 1):
        mark = "[✓ CORRECT]" if choice == answer else "[         ]"
        print(f"  {mark} {choice}")
    print(f"\nCorrect answer: {answer}")
    
except Exception as e:
    print(f"✗ ERROR: {e}")
    import traceback
    traceback.print_exc()

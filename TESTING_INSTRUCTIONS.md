# RASQAL Jetstream Integration - Testing Instructions

## Prerequisites

1. **VPN Connection**: Connect to ASUS Cisco VPN (required for Jetstream access)
2. **Python 3.13**: Ensure Python 3.13 is installed
3. **Git**: Clone the repository if you haven't already

## Setup Instructions

### 1. Clone the Repository (if not already done)

```powershell
git clone https://github.com/PunithRajuJanardhana/rasqal-proto.git
cd rasqal-proto
```

### 2. Create Virtual Environment

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

You should see `(venv)` prefix in your terminal.

### 3. Install Dependencies

```powershell
pip install -r requirements.txt
```

### 4. Create `.env` File

Create a file named `.env` in the project root with the following content:

```env
# LLM Provider: 'openai' for Jetstream, 'gemini' for Google, 'offline' for deterministic
LLM_PROVIDER=openai

# Jetstream Configuration
JETSTREAM_API_KEY=sk-08e9a75aff9b4c73b778eb78fc9393f2
JETSTREAM_BASE_URL=https://llm.jetstream-cloud.org/api
OPENAI_MODEL=llama-4-scout

LLM_TIMEOUT_SECONDS=120
```

**Note**: The API key is shared for the project. Keep it secure and don't commit `.env` to Git.

## Testing the Integration

### Quick Test 1: Verify Jetstream Connection

Test that you can connect to Jetstream and list available models:

```powershell
python .\scripts\test_models.py
```

**Expected Output**:
```
Fetching available models from Jetstream...

Available models (3):
  - llama-4-scout
  - DeepSeek-R1
  - gpt-oss-120b
```

### Quick Test 2: Test Direct LLM Call

Test basic Jetstream communication:

```powershell
python .\scripts\test_llama.py
```

**Expected Output**:
```
Testing llama-4-scout...
Response: Hello from llama-4-scout!
```

### Quick Test 3: Test Question Generation (Direct)

Test the question generation function directly (bypasses API):

```powershell
python .\scripts\test_llama_generation.py
```

**Expected Output** (takes ~10-20 seconds):
```
Generating question with llama-4-scout...
This should be much faster than DeepSeek-R1

✓ SUCCESS!

Question: What is a race condition in the context of concurrency?

Choices:
  [✓ CORRECT] A situation where two or more threads access a shared resource simultaneously...
  [         ] A type of synchronization technique used to avoid deadlocks
  [         ] A scenario where a single thread executes instructions...
  [         ] A method for prioritizing threads in a multi-threaded system

Correct answer: A situation where two or more threads access a shared resource simultaneously...
```

## Running the Web Application

### Step 1: Start the Server

In your terminal (with venv activated):

```powershell
uvicorn app.main:app --reload --env-file .env --port 8001
```

**Expected Output**:
```
INFO:     Will watch for changes in these directories: ['C:\\Users\\...\\rasqal-proto']
INFO:     Loading environment from '.env'
INFO:     Uvicorn running on http://127.0.0.1:8001 (Press CTRL+C to quit)
INFO:     Started reloader process [xxxxx] using WatchFiles
INFO:     Started server process [xxxxx]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
```

**Keep this terminal open** - the server needs to run continuously.

### Step 2: Test the Web Interface

1. Open a web browser
2. Navigate to: `http://127.0.0.1:8001/modules/select`
3. You should see the module selection page

### Step 3: Generate Questions via Web UI

1. Click on a module (e.g., "Concurrency & Threads")
2. Click "Generate Questions" button
3. Enter number of questions (recommend **1-2** for testing)
4. Click "Generate"
5. **Wait 2-5 minutes** - this is normal for LLM generation
6. You should see newly generated questions displayed

## Testing via API (PowerShell)

### Test 4: Full API Test

Open a **new PowerShell window** (keep server running in the first one):

```powershell
cd rasqal-proto
.\venv\Scripts\Activate.ps1
.\scripts\test_api.ps1
```

**Expected Output** (takes 2-3 minutes):
```
=== Testing Jetstream Question Generation ===

1. Checking if server is running on port 8001...
Server is running!

2. Generating 2 questions for Module 1 (Concurrency)...
Generated 2 questions:
Question ID: 1
Stem: What is a race condition in concurrent programming?
Choices:
  [CORRECT] A situation where two threads access shared data simultaneously...
  [ ] A method for synchronizing threads
  ...
```

### Test 5: Generate via Direct API Call

Generate a single question using PowerShell (faster for quick testing):

```powershell
$result = Invoke-RestMethod -Uri "http://127.0.0.1:8001/api/modules/1/generate_json?use_llm=true&count=1" -TimeoutSec 180
$result | ConvertTo-Json -Depth 10
```

## Troubleshooting

### Issue: "Server is NOT running"

**Solution**: Make sure you started the server with:
```powershell
uvicorn app.main:app --reload --env-file .env --port 8001
```

### Issue: "The operation has timed out"

**Causes**:
1. Not connected to VPN
2. Server wasn't restarted after changing `.env`
3. LLM is genuinely slow (llama-4-scout takes 30-60 seconds per question)

**Solutions**:
- Verify VPN connection
- Restart the server (Ctrl+C, then run uvicorn command again)
- Increase timeout or reduce question count

### Issue: "Module 'openai' not found"

**Solution**: Make sure venv is activated and dependencies installed:
```powershell
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### Issue: Questions are generic/low quality

**Solution**: You might be getting offline fallback questions. Check:
1. `.env` has `LLM_PROVIDER=openai`
2. Server was restarted after creating/changing `.env`
3. Check server logs for "Using custom OpenAI-compatible endpoint" message

### Issue: Port 8001 already in use

**Solution**: Either:
- Stop the other application using port 8001
- Or change port: `uvicorn app.main:app --reload --env-file .env --port 8002`

## Performance Notes

- **llama-4-scout**: Fast model, ~30-60 seconds per question, good quality
- **DeepSeek-R1**: Slower model, ~60-90 seconds per question, excellent reasoning
- **Generating 5 questions**: Takes 5-10 minutes total
- **Recommendation**: Test with 1-2 questions first

## Model Comparison

To try different models, edit `.env`:

```env
# Fast but good quality (recommended)
OPENAI_MODEL=llama-4-scout

# Slower but best reasoning
OPENAI_MODEL=DeepSeek-R1

# Balanced
OPENAI_MODEL=gpt-oss-120b
```

After changing, **restart the server** (Ctrl+C, then run uvicorn again).

## Success Criteria

✅ **Integration is working if**:
1. `test_models.py` lists 3 available models
2. `test_llama.py` returns "Hello from llama-4-scout!"
3. `test_llama_generation.py` generates a technical question about race conditions
4. Web interface shows generated questions (not offline fallback)
5. Questions are contextually relevant to the module's learning objectives

## Sample Generated Question Quality

**Good LLM-generated question**:
```
Question: In concurrent programming, what defines a race condition?

Choices:
  [✓] A situation where two or more threads access a shared resource simultaneously,
      resulting in unpredictable behavior
  [ ] A type of synchronization technique used to avoid deadlocks
  [ ] A scenario where a single thread executes instructions without interruption
  [ ] A method for prioritizing threads in a multi-threaded system
```

**Offline fallback question** (if LLM fails):
```
Question: Understand the concept of race condition in concurrency.

Choices:
  [✓] Understanding race conditions involves...
  [ ] Distractor about mutual exclusion
  [ ] Distractor about semaphores
  [ ] Distractor about deadlocks
```

If you see the second type, LLM integration is not working properly.

## Getting Help

If you encounter issues:

1. Check server logs in the uvicorn terminal for error messages
2. Verify VPN connection status
3. Ensure `.env` file exists and has correct values
4. Try running test scripts individually to isolate the problem
5. Check if `(venv)` prefix appears in your terminal

## Database Management

To clear all questions and start fresh:

```powershell
python .\scripts\clear_questions.py
```

To check current database state:

```powershell
python .\scripts\check_module.py
```

## Next Steps After Testing

Once you've verified the integration works:

1. Try generating questions for different modules (Networking, Testing)
2. Compare quality between llama-4-scout and DeepSeek-R1
3. Test with different question counts (1, 2, 5)
4. Provide feedback on question quality and system usability

---

**Questions or Issues?** Contact Punit or check the GitHub repository issues page.

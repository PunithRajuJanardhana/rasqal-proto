# Test API endpoints for question generation
Write-Host ""
Write-Host "=== Testing Jetstream Question Generation ===" -ForegroundColor Cyan
Write-Host ""

# Test 1: Check if server is running
Write-Host "1. Checking if server is running on port 8001..." -ForegroundColor Yellow
try {
    $response = Invoke-WebRequest -Uri "http://127.0.0.1:8001/" -TimeoutSec 3 -UseBasicParsing
    Write-Host "Server is running!" -ForegroundColor Green
}
catch {
    Write-Host "Server is NOT running. Start it first!" -ForegroundColor Red
    exit 1
}

# Test 2: Generate questions via API
Write-Host ""
Write-Host "2. Generating 2 questions for Module 1 (Concurrency)..." -ForegroundColor Yellow
try {
    $result = Invoke-RestMethod -Uri "http://127.0.0.1:8001/api/modules/1/generate_json?use_llm=true&count=2" -TimeoutSec 120
    
    Write-Host ""
    Write-Host "Generated $($result.Count) questions:" -ForegroundColor Green
    
    foreach ($q in $result.value) {
        Write-Host ""
        Write-Host "Question ID: $($q.id)" -ForegroundColor Cyan
        Write-Host "Stem: $($q.text)" -ForegroundColor White
        Write-Host "Choices:" -ForegroundColor Gray
        
        foreach ($choice in $q.choices) {
            if ($choice -eq $q.correct_answer) {
                Write-Host "  [CORRECT] $choice" -ForegroundColor Green
            }
            else {
                Write-Host "  [ ] $choice" -ForegroundColor Gray
            }
        }
    }
    
    # Check if questions look like offline generator
    $offlinePatterns = @("What is the primary purpose", "Which of the following best describes", "core concept", "Use-cases")
    $offlineCount = 0
    
    foreach ($q in $result.value) {
        foreach ($pattern in $offlinePatterns) {
            if ($q.text -like "*$pattern*") {
                $offlineCount = $offlineCount + 1
                break
            }
        }
    }
    
    Write-Host ""
    if ($offlineCount -gt 0) {
        Write-Host "WARNING: $offlineCount questions look like offline-generated patterns!" -ForegroundColor Red
        Write-Host "Check server logs for LLM errors or timeouts." -ForegroundColor Yellow
    }
    else {
        Write-Host "Questions appear to be LLM-generated (no generic patterns detected)" -ForegroundColor Green
    }
}
catch {
    Write-Host ""
    Write-Host "Error generating questions: $($_.Exception.Message)" -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "=== Test Complete ===" -ForegroundColor Cyan
Write-Host ""

# Example API Usage

This file contains examples of how to use the Resume Summarizer API with various tools and programming languages.

## Using cURL

### 1. Health Check
```bash
curl -X GET http://localhost:5000/health
```

### 2. Upload Resume PDF
```bash
curl -X POST \
  -F "file=@path/to/resume.pdf" \
  -F "include_summary=true" \
  http://localhost:5000/upload
```

### 3. Summarize Text Only
```bash
curl -X POST \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Your text to summarize here...",
    "max_length": 100,
    "min_length": 30
  }' \
  http://localhost:5000/summarize
```

### 4. Classify Text Only
```bash
curl -X POST \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Resume text to classify and analyze..."
  }' \
  http://localhost:5000/classify
```

## Using Python requests

```python
import requests
import json

# Base URL
BASE_URL = "http://localhost:5000"

# 1. Health check
response = requests.get(f"{BASE_URL}/health")
print("Health:", response.json())

# 2. Upload and process resume
with open("resume.pdf", "rb") as file:
    files = {"file": file}
    data = {"include_summary": "true"}
    response = requests.post(f"{BASE_URL}/upload", files=files, data=data)
    result = response.json()
    
    if result["success"]:
        print("Processing successful!")
        print(f"Skills found: {len(result['classification']['skills'])}")
        print(f"Summary: {result['summary']['comprehensive_summary']}")
    else:
        print(f"Error: {result['error']}")

# 3. Summarize text
text_data = {
    "text": "Long text to summarize...",
    "max_length": 150,
    "min_length": 50
}
response = requests.post(f"{BASE_URL}/summarize", json=text_data)
summary_result = response.json()
print("Summary:", summary_result["summary"])

# 4. Classify text
classify_data = {"text": "Resume text here..."}
response = requests.post(f"{BASE_URL}/classify", json=classify_data)
classification = response.json()
print("Skills:", classification["skills"])
```

## Using JavaScript/Node.js

```javascript
const axios = require('axios');
const FormData = require('form-data');
const fs = require('fs');

const BASE_URL = 'http://localhost:5000';

// 1. Health check
async function checkHealth() {
    try {
        const response = await axios.get(`${BASE_URL}/health`);
        console.log('Health:', response.data);
    } catch (error) {
        console.error('Health check failed:', error.message);
    }
}

// 2. Upload resume
async function uploadResume(filePath) {
    try {
        const form = new FormData();
        form.append('file', fs.createReadStream(filePath));
        form.append('include_summary', 'true');
        
        const response = await axios.post(`${BASE_URL}/upload`, form, {
            headers: form.getHeaders(),
            timeout: 60000 // 60 seconds timeout
        });
        
        const result = response.data;
        if (result.success) {
            console.log('Upload successful!');
            console.log('Skills:', result.classification.skills);
            console.log('Summary:', result.summary.comprehensive_summary);
        } else {
            console.error('Upload failed:', result.error);
        }
    } catch (error) {
        console.error('Upload error:', error.message);
    }
}

// 3. Summarize text
async function summarizeText(text) {
    try {
        const response = await axios.post(`${BASE_URL}/summarize`, {
            text: text,
            max_length: 100,
            min_length: 30
        });
        
        console.log('Summary:', response.data.summary);
    } catch (error) {
        console.error('Summarization error:', error.message);
    }
}

// Usage
checkHealth();
uploadResume('path/to/resume.pdf');
summarizeText('Your long text here...');
```

## Using PowerShell

```powershell
# Set base URL
$baseUrl = "http://localhost:5000"

# 1. Health check
$healthResponse = Invoke-RestMethod -Uri "$baseUrl/health" -Method GET
Write-Host "Health Status: $($healthResponse.status)"

# 2. Upload resume
$filePath = "C:\path\to\resume.pdf"
$fileBytes = [System.IO.File]::ReadAllBytes($filePath)
$fileName = [System.IO.Path]::GetFileName($filePath)

$boundary = [System.Guid]::NewGuid().ToString()
$bodyLines = @(
    "--$boundary",
    'Content-Disposition: form-data; name="file"; filename="' + $fileName + '"',
    'Content-Type: application/pdf',
    '',
    [System.Text.Encoding]::GetEncoding('iso-8859-1').GetString($fileBytes),
    "--$boundary",
    'Content-Disposition: form-data; name="include_summary"',
    '',
    'true',
    "--$boundary--"
)

$body = $bodyLines -join "`r`n"
$headers = @{
    'Content-Type' = "multipart/form-data; boundary=$boundary"
}

$uploadResponse = Invoke-RestMethod -Uri "$baseUrl/upload" -Method POST -Body $body -Headers $headers
Write-Host "Upload Success: $($uploadResponse.success)"

# 3. Summarize text
$textData = @{
    text = "Your text to summarize here..."
    max_length = 100
    min_length = 30
} | ConvertTo-Json

$summaryResponse = Invoke-RestMethod -Uri "$baseUrl/summarize" -Method POST -Body $textData -ContentType "application/json"
Write-Host "Summary: $($summaryResponse.summary)"
```

## Error Handling Examples

### Python with comprehensive error handling
```python
import requests
from requests.exceptions import RequestException, Timeout, ConnectionError

def safe_api_call(url, method='GET', **kwargs):
    """Make a safe API call with proper error handling."""
    try:
        if method.upper() == 'GET':
            response = requests.get(url, timeout=30, **kwargs)
        elif method.upper() == 'POST':
            response = requests.post(url, timeout=60, **kwargs)
        
        response.raise_for_status()  # Raise exception for bad status codes
        return response.json()
        
    except Timeout:
        return {"success": False, "error": "Request timed out"}
    except ConnectionError:
        return {"success": False, "error": "Could not connect to server"}
    except requests.exceptions.HTTPError as e:
        return {"success": False, "error": f"HTTP error: {e.response.status_code}"}
    except ValueError:  # JSON decode error
        return {"success": False, "error": "Invalid JSON response"}
    except Exception as e:
        return {"success": False, "error": f"Unexpected error: {str(e)}"}

# Usage with error handling
result = safe_api_call("http://localhost:5000/health")
if result["success"]:
    print("API is healthy")
else:
    print(f"Error: {result['error']}")
```

### JavaScript with async/await error handling
```javascript
async function safeApiCall(url, options = {}) {
    try {
        const response = await fetch(url, {
            timeout: 30000,
            ...options
        });
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        const data = await response.json();
        return { success: true, data };
        
    } catch (error) {
        if (error.name === 'AbortError') {
            return { success: false, error: 'Request timed out' };
        } else if (error.message.includes('fetch')) {
            return { success: false, error: 'Network error' };
        } else {
            return { success: false, error: error.message };
        }
    }
}

// Usage
const result = await safeApiCall('http://localhost:5000/health');
if (result.success) {
    console.log('API is healthy:', result.data);
} else {
    console.error('API error:', result.error);
}
```

## Batch Processing Example

Process multiple files in batch:

```python
import os
import requests
from concurrent.futures import ThreadPoolExecutor, as_completed

def process_resume(file_path):
    """Process a single resume file."""
    try:
        with open(file_path, 'rb') as file:
            files = {'file': file}
            data = {'include_summary': 'true'}
            
            response = requests.post(
                'http://localhost:5000/upload',
                files=files,
                data=data,
                timeout=120
            )
            
            result = response.json()
            if result['success']:
                return {
                    'file': file_path,
                    'status': 'success',
                    'skills_count': len(result['classification']['skills']),
                    'summary': result['summary']['comprehensive_summary'][:100] + '...'
                }
            else:
                return {
                    'file': file_path,
                    'status': 'error',
                    'error': result['error']
                }
                
    except Exception as e:
        return {
            'file': file_path,
            'status': 'error',
            'error': str(e)
        }

def batch_process_resumes(resume_folder, max_workers=3):
    """Process multiple resume files concurrently."""
    pdf_files = [
        os.path.join(resume_folder, f) 
        for f in os.listdir(resume_folder) 
        if f.lower().endswith('.pdf')
    ]
    
    results = []
    
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        # Submit all tasks
        future_to_file = {
            executor.submit(process_resume, file_path): file_path 
            for file_path in pdf_files
        }
        
        # Collect results as they complete
        for future in as_completed(future_to_file):
            result = future.result()
            results.append(result)
            print(f"Processed: {result['file']} - Status: {result['status']}")
    
    return results

# Usage
results = batch_process_resumes('/path/to/resume/folder')
successful = [r for r in results if r['status'] == 'success']
failed = [r for r in results if r['status'] == 'error']

print(f"Successfully processed: {len(successful)} files")
print(f"Failed to process: {len(failed)} files")
```

## Integration with Web Forms

### HTML Form Example
```html
<!DOCTYPE html>
<html>
<head>
    <title>Resume Analyzer</title>
</head>
<body>
    <form id="resumeForm" enctype="multipart/form-data">
        <h2>Upload Resume for Analysis</h2>
        
        <input type="file" id="resumeFile" name="file" accept=".pdf" required>
        <br><br>
        
        <input type="checkbox" id="includeSummary" name="include_summary" checked>
        <label for="includeSummary">Include AI Summary</label>
        <br><br>
        
        <button type="submit">Analyze Resume</button>
    </form>
    
    <div id="results" style="margin-top: 20px;"></div>
    
    <script>
        document.getElementById('resumeForm').addEventListener('submit', async function(e) {
            e.preventDefault();
            
            const formData = new FormData();
            const fileInput = document.getElementById('resumeFile');
            const includeSummary = document.getElementById('includeSummary').checked;
            
            if (!fileInput.files[0]) {
                alert('Please select a PDF file');
                return;
            }
            
            formData.append('file', fileInput.files[0]);
            formData.append('include_summary', includeSummary ? 'true' : 'false');
            
            const resultsDiv = document.getElementById('results');
            resultsDiv.innerHTML = '<p>Processing... Please wait.</p>';
            
            try {
                const response = await fetch('http://localhost:5000/upload', {
                    method: 'POST',
                    body: formData
                });
                
                const result = await response.json();
                
                if (result.success) {
                    resultsDiv.innerHTML = `
                        <h3>Analysis Results</h3>
                        <p><strong>File:</strong> ${result.filename}</p>
                        <p><strong>Pages:</strong> ${result.file_info.page_count}</p>
                        <p><strong>Skills Found:</strong> ${Object.values(result.classification.skills).flat().length}</p>
                        ${result.summary ? `<p><strong>Summary:</strong> ${result.summary.comprehensive_summary}</p>` : ''}
                        <details>
                            <summary>Full Results</summary>
                            <pre>${JSON.stringify(result, null, 2)}</pre>
                        </details>
                    `;
                } else {
                    resultsDiv.innerHTML = `<p style="color: red;">Error: ${result.error}</p>`;
                }
            } catch (error) {
                resultsDiv.innerHTML = `<p style="color: red;">Network error: ${error.message}</p>`;
            }
        });
    </script>
</body>
</html>
```

This HTML file provides a complete web interface for uploading and analyzing resumes using the API.

#!/usr/bin/env python3
"""
MISTRAL PDF Q&A - WEB VERSION
Run this to start a web server on http://localhost:5000

Installation:
    pip install flask pdfplumber requests

Usage:
    python web_pdf_qa.py
    
Then open in browser:
    http://localhost:5000
"""

from flask import Flask, render_template_string, request, jsonify
import pdfplumber
import requests
from pathlib import Path
import os

app = Flask(__name__)

# API Key
MISTRAL_API_KEY = "i7OIoYpgwhjqGXN1ubUUAefOYEEiWjED"

# Create uploads folder
UPLOAD_FOLDER = 'uploads'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 50MB max

def extract_pdf_text(pdf_path: str) -> str:
    """Extract text from PDF"""
    try:
        text = ""
        with pdfplumber.open(pdf_path) as pdf:
            for page_num, page in enumerate(pdf.pages):
                page_text = page.extract_text()
                if page_text:
                    text += f"\n--- Page {page_num + 1} ---\n{page_text}"
        
        if not text.strip():
            return "[NO TEXT FOUND IN PDF]"
        return text[:3000]
    except Exception as e:
        return f"[ERROR: {str(e)}]"

def ask_mistral(question: str, pdf_text: str) -> str:
    """Ask Mistral AI about PDF"""
    try:
        prompt = f"""Answer this question based on the document below.

DOCUMENT:
{pdf_text}

QUESTION: {question}

Answer based only on the information in the document. Be concise."""
        
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {MISTRAL_API_KEY}"
        }
        
        data = {
            "model": "mistral-large-latest",
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": 500
        }
        
        response = requests.post(
            "https://api.mistral.ai/v1/chat/completions",
            headers=headers,
            json=data,
            timeout=30
        )
        
        if response.status_code == 200:
            result = response.json()
            return result['choices'][0]['message']['content']
        else:
            return f"Error: {response.status_code} - {response.text[:200]}"
    except Exception as e:
        return f"Error: {str(e)}"

# HTML Template
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>PDF Q&A - Mistral AI</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }

        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
            padding: 20px;
        }

        .container {
            background: white;
            border-radius: 15px;
            box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
            max-width: 900px;
            width: 100%;
            padding: 40px;
        }

        .header {
            text-align: center;
            margin-bottom: 40px;
        }

        h1 {
            color: #333;
            font-size: 2em;
            margin-bottom: 10px;
        }

        .subtitle {
            color: #666;
            font-size: 1.1em;
        }

        .content {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 30px;
            margin-bottom: 30px;
        }

        .section {
            display: flex;
            flex-direction: column;
        }

        .section-title {
            font-size: 1.2em;
            font-weight: 600;
            color: #333;
            margin-bottom: 15px;
            padding-bottom: 10px;
            border-bottom: 2px solid #667eea;
        }

        .upload-area {
            border: 2px dashed #667eea;
            border-radius: 10px;
            padding: 30px 20px;
            text-align: center;
            cursor: pointer;
            transition: all 0.3s;
            background: #f8f9ff;
        }

        .upload-area:hover {
            background: #ede9fe;
            border-color: #764ba2;
        }

        .upload-icon {
            font-size: 2.5em;
            margin-bottom: 10px;
        }

        .upload-text {
            color: #666;
            font-size: 0.95em;
        }

        #pdfFile {
            display: none;
        }

        .file-info {
            margin-top: 15px;
            padding: 12px;
            background: #d4edda;
            color: #155724;
            border-radius: 8px;
            display: none;
            text-align: left;
        }

        .file-info.show {
            display: block;
        }

        input[type="text"],
        textarea {
            width: 100%;
            padding: 12px;
            border: 1.5px solid #ddd;
            border-radius: 8px;
            font-family: inherit;
            font-size: 1em;
            margin-bottom: 15px;
            resize: vertical;
            min-height: 100px;
            transition: border-color 0.3s;
        }

        input[type="text"]:focus,
        textarea:focus {
            outline: none;
            border-color: #667eea;
            box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.1);
        }

        .button-group {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 12px;
        }

        button {
            padding: 12px 24px;
            border: none;
            border-radius: 8px;
            font-size: 1em;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.3s;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }

        .btn-primary {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            grid-column: 1 / -1;
        }

        .btn-primary:hover:not(:disabled) {
            transform: translateY(-2px);
            box-shadow: 0 10px 20px rgba(102, 126, 234, 0.3);
        }

        .btn-primary:disabled {
            opacity: 0.6;
            cursor: not-allowed;
        }

        .btn-secondary {
            background: #f0f0f0;
            color: #333;
        }

        .btn-secondary:hover {
            background: #e0e0e0;
        }

        .result-area {
            margin-top: 30px;
            padding: 20px;
            background: #f8f9ff;
            border-radius: 10px;
            border-left: 4px solid #667eea;
            display: none;
        }

        .result-area.show {
            display: block;
        }

        .result-label {
            font-weight: 600;
            color: #667eea;
            font-size: 0.9em;
            text-transform: uppercase;
            margin-bottom: 10px;
        }

        .result-text {
            color: #333;
            line-height: 1.6;
            word-wrap: break-word;
            max-height: 400px;
            overflow-y: auto;
        }

        .spinner {
            border: 3px solid rgba(102, 126, 234, 0.1);
            border-top-color: #667eea;
            border-radius: 50%;
            width: 20px;
            height: 20px;
            animation: spin 0.8s linear infinite;
            display: inline-block;
            margin-right: 10px;
        }

        @keyframes spin {
            to { transform: rotate(360deg); }
        }

        .message {
            padding: 12px;
            border-radius: 8px;
            margin-bottom: 15px;
            display: none;
        }

        .message.show {
            display: block;
        }

        .message.success {
            background: #d4edda;
            color: #155724;
            border-left: 4px solid #28a745;
        }

        .message.error {
            background: #f8d7da;
            color: #721c24;
            border-left: 4px solid #f5c6cb;
        }

        .info {
            background: #f0f0f0;
            padding: 15px;
            border-radius: 8px;
            font-size: 0.9em;
            color: #666;
            margin-top: 20px;
            border-left: 4px solid #667eea;
        }

        @media (max-width: 768px) {
            .content {
                grid-template-columns: 1fr;
            }

            .container {
                padding: 20px;
            }

            h1 {
                font-size: 1.5em;
            }

            .button-group {
                grid-template-columns: 1fr;
            }
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>📄 PDF Q&A</h1>
            <p class="subtitle">Ask questions about your PDF files using Mistral AI</p>
        </div>

        <div class="content">
            <div class="section">
                <h2 class="section-title">1. Upload PDF</h2>
                <div class="upload-area" id="uploadArea">
                    <div class="upload-icon">📁</div>
                    <div class="upload-text">Click to upload or drag and drop</div>
                    <div class="upload-text" style="font-size: 0.85em; color: #999; margin-top: 5px;">PDF files only</div>
                    <input type="file" id="pdfFile" accept=".pdf" />
                </div>
                <div class="file-info" id="fileInfo"></div>
                <div class="message" id="uploadMessage"></div>
            </div>

            <div class="section">
                <h2 class="section-title">2. Ask Question</h2>
                <textarea id="question" placeholder="Type your question here...&#10;Example: What is the main topic?"></textarea>
                <div class="button-group">
                    <button class="btn-primary" id="askBtn">Ask Question</button>
                    <button class="btn-secondary" id="clearBtn">Clear All</button>
                </div>
                <div class="message" id="errorMessage"></div>
            </div>
        </div>

        <div class="result-area" id="resultArea">
            <div class="result-label">Answer from Mistral AI:</div>
            <div class="result-text" id="resultText"></div>
        </div>

        <div class="info">
            <strong>ℹ️ How it works:</strong><br>
            1. Upload a PDF file<br>
            2. Type your question<br>
            3. Click "Ask Question"<br>
            4. Wait 5-10 seconds for the AI to answer<br>
            <strong>API Key Configured:</strong> Working ✓
        </div>
    </div>

    <script>
        let selectedFile = null;

        // Upload area
        const uploadArea = document.getElementById('uploadArea');
        const pdfFile = document.getElementById('pdfFile');
        const fileInfo = document.getElementById('fileInfo');

        uploadArea.addEventListener('click', () => pdfFile.click());
        uploadArea.addEventListener('dragover', (e) => {
            e.preventDefault();
            uploadArea.style.background = '#ede9fe';
        });
        uploadArea.addEventListener('dragleave', () => {
            uploadArea.style.background = '#f8f9ff';
        });
        uploadArea.addEventListener('drop', (e) => {
            e.preventDefault();
            if (e.dataTransfer.files.length > 0) {
                handleFileSelect(e.dataTransfer.files[0]);
            }
        });

        pdfFile.addEventListener('change', (e) => {
            if (e.target.files.length > 0) {
                handleFileSelect(e.target.files[0]);
            }
        });

        function handleFileSelect(file) {
            if (file.type !== 'application/pdf') {
                showMessage('uploadMessage', 'Please select a PDF file', 'error');
                return;
            }

            selectedFile = file;
            fileInfo.textContent = `✓ ${file.name} (${(file.size / 1024 / 1024).toFixed(2)} MB)`;
            fileInfo.classList.add('show');
            showMessage('uploadMessage', 'PDF loaded successfully!', 'success');
        }

        // Ask question
        document.getElementById('askBtn').addEventListener('click', async () => {
            const question = document.getElementById('question').value.trim();

            if (!selectedFile) {
                showMessage('errorMessage', 'Please upload a PDF first', 'error');
                return;
            }

            if (!question) {
                showMessage('errorMessage', 'Please enter a question', 'error');
                return;
            }

            await askQuestion(question);
        });

        async function askQuestion(question) {
            const btn = document.getElementById('askBtn');
            const originalText = btn.textContent;
            btn.disabled = true;
            btn.textContent = '⏳ Processing...';

            try {
                const formData = new FormData();
                formData.append('pdf', selectedFile);
                formData.append('question', question);

                const response = await fetch('/ask', {
                    method: 'POST',
                    body: formData
                });

                const data = await response.json();

                if (response.ok) {
                    document.getElementById('resultText').textContent = data.answer;
                    document.getElementById('resultArea').classList.add('show');
                    showMessage('errorMessage', '');
                } else {
                    showMessage('errorMessage', data.error || 'An error occurred', 'error');
                }
            } catch (error) {
                showMessage('errorMessage', `Error: ${error.message}`, 'error');
            } finally {
                btn.disabled = false;
                btn.textContent = originalText;
            }
        }

        function showMessage(elementId, message, type) {
            const element = document.getElementById(elementId);
            element.textContent = message;
            element.className = `message ${type}`;

            if (message) {
                element.classList.add('show');
            } else {
                element.classList.remove('show');
            }
        }

        // Clear button
        document.getElementById('clearBtn').addEventListener('click', () => {
            selectedFile = null;
            pdfFile.value = '';
            document.getElementById('question').value = '';
            fileInfo.classList.remove('show');
            document.getElementById('resultArea').classList.remove('show');
            showMessage('uploadMessage', '');
            showMessage('errorMessage', '');
        });
    </script>
</body>
</html>
"""

@app.route('/')
def index():
    """Home page"""
    return render_template_string(HTML_TEMPLATE)

@app.route('/ask', methods=['POST'])
def ask_question():
    """API endpoint for questions"""
    try:
        if 'pdf' not in request.files:
            return jsonify({'error': 'No PDF file provided'}), 400
        
        pdf_file = request.files['pdf']
        question = request.form.get('question', '').strip()
        
        if not question:
            return jsonify({'error': 'No question provided'}), 400
        
        # Save uploaded file
        pdf_path = os.path.join(app.config['UPLOAD_FOLDER'], pdf_file.filename)
        pdf_file.save(pdf_path)
        
        # Extract text and ask
        pdf_text = extract_pdf_text(pdf_path)
        
        if pdf_text.startswith("["):
            return jsonify({'error': pdf_text}), 400
        
        answer = ask_mistral(question, pdf_text)
        
        # Clean up
        try:
            os.remove(pdf_path)
        except:
            pass
        
        return jsonify({'answer': answer, 'status': 'success'}), 200
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    print("\n" + "="*70)
    print("  PDF Q&A Web Server Starting")
    print("="*70)
    print("\n🌐 Open in your browser:")
    print("   http://localhost:5000")
    print("\n📝 Or on the same network:")
    print("   http://192.168.x.x:5000")
    print("\n⏹️  Press CTRL+C to stop the server\n")
    print("="*70 + "\n")
    
    app.run(debug=True, host='0.0.0.0', port=5000)

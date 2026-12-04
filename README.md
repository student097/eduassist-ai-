# 🎓 EduAssist AI — Smart University Student Support System

**Your Intelligent University Learning Companion**

EduAssist AI is a Python **Streamlit** web application designed for university students. It pairs an academic user interface with an **n8n Cloud** automation workflow powered by **Google Gemini** over a secure HTTP POST webhook.

---

## Features

- **Academic Homepage & Responsive Layout**: Clean, modern interface optimized for both desktop browsers and mobile screens.
- **Subject-Aware Assistance**: Tailored support across five core university domains:
  - Mathematics
  - Computer Science
  - Statistics
  - Physics
  - General Studies
- **Session Conversation History**: Keeps your Q&A thread organized during your study session with subject badges, timestamps, Markdown, code highlighting, and LaTeX equation rendering.
- **Live Loading & Helpful Error Handling**: Displays clear feedback while waiting for n8n/Gemini and actionable troubleshooting guidance if the webhook fails or isn't configured yet.
- **Quick Clear Chat**: Reset your study conversation at any time with a single click.
- **Secure Secrets Management**: Stores your n8n production webhook URL in `.streamlit/secrets.toml` without hardcoding credentials.

---

## Project Structure

```text
.
├── app.py                          # Main Streamlit application
├── requirements.txt                # Python dependencies (streamlit, requests)
├── .streamlit/
│   └── secrets.toml.example        # Template for your n8n webhook secret
└── README.md                       # Setup & deployment guide
```

---

## 1. Local Setup (Beginner-Friendly)

### Prerequisites

- **Python 3.9 or higher** ([Download Python](https://www.python.org/downloads/))
- An active **n8n Cloud** account with a Google Gemini workflow (see Section 2 below)

### Step 1: Open a Terminal in the Project Folder

Navigate to the folder containing `app.py`.

### Step 2: Create and Activate a Virtual Environment

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

**Windows (Command Prompt or PowerShell):**
```powershell
python -m venv .venv
.venv\Scripts\activate
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Configure Your Streamlit Secrets

Create `.streamlit/secrets.toml` by copying the example file:

**macOS / Linux:**
```bash
cp .streamlit/secrets.toml.example .streamlit/secrets.toml
```

**Windows:**
```powershell
copy .streamlit\secrets.toml.example .streamlit\secrets.toml
```

Open `.streamlit/secrets.toml` and replace the placeholder with your **n8n Production Webhook URL**:

```toml
N8N_WEBHOOK_URL = "https://your-n8n-instance.app.n8n.cloud/webhook/eduassist-ai"
```

> **Important:** Never commit `.streamlit/secrets.toml` to GitHub. It is already listed in `.gitignore`.

### Step 5: Run the App

```bash
streamlit run app.py
```

Your browser will open automatically at `http://localhost:8501`.

---

## 2. Configuring Your n8n Cloud Workflow

EduAssist AI sends an HTTP `POST` request to your n8n webhook with this exact JSON body:

```json
{
  "question": "Student question",
  "subject": "Selected subject"
}
```

And expects a JSON response containing an `"answer"` field:

```json
{
  "answer": "Detailed, student-friendly academic explanation..."
}
```

### Recommended n8n Workflow Nodes

1. **Webhook Node (Trigger)**
   - **HTTP Method**: `POST`
   - **Path**: e.g. `eduassist-ai`
   - **Respond**: `Using 'Respond to Webhook' Node`
2. **Google Gemini / AI Agent Node**
   - Connect your Google Gemini API credentials inside n8n Cloud.
   - Pass the incoming student input in your prompt:
     - Subject: `{{ $json.body.subject }}`
     - Question: `{{ $json.body.question }}`
   - System prompt idea:
     > *"You are EduAssist AI, an expert university tutor specializing in {{ $json.body.subject }}. Give clear, step-by-step explanations with examples and formulas in Markdown."*
3. **Respond to Webhook Node**
   - **Respond With**: `JSON`
   - **Response Body**:
     ```json
     {
       "answer": "{{ $json.text }}"
     }
     ```
     *(Adjust `$json.text` or `$json.output` to match the output field name of your Gemini node.)*
4. **Activate the Workflow**
   - Switch the workflow toggle in the top-right corner of n8n to **Active**.
   - Copy the **Production URL** (not the Test URL) into `.streamlit/secrets.toml`.

---

## 3. Preparing for GitHub & Deploying to Streamlit Community Cloud

### Step A: Push to GitHub (Without Secrets)

Ensure `.streamlit/secrets.toml` is **not** committed (add `.streamlit/secrets.toml` to `.gitignore`). Then run:

```bash
git init
git add app.py requirements.txt README.md .streamlit/secrets.toml.example .gitignore
git status   # Confirm .streamlit/secrets.toml does NOT appear
git commit -m "Initial commit: EduAssist AI Streamlit app"
git branch -M main
git remote add origin https://github.com/<your-username>/<your-repo>.git
git push -u origin main
```

### Step B: Deploy on Streamlit Community Cloud (Free)

1. Go to [share.streamlit.io](https://share.streamlit.io/) and sign in with GitHub.
2. Click **Create app** (or **New app**) → **Deploy a public app from GitHub**.
3. Select your repository, branch (`main`), and set **Main file path** to `app.py`.
4. Click **Advanced settings… → Secrets** and paste your production webhook URL:
   ```toml
   N8N_WEBHOOK_URL = "https://your-n8n-instance.app.n8n.cloud/webhook/eduassist-ai"
   ```
5. Click **Save** and **Deploy**.

---

## Troubleshooting

| Symptom | Likely Cause | Fix |
| :--- | :--- | :--- |
| **HTTP 404 from webhook** | Workflow is inactive or using the Test URL | Turn the workflow **Active** in n8n and copy the **Production URL**. |
| **Missing `"answer"` field** | n8n response JSON uses a different key | Update the **Respond to Webhook** node to return `{"answer": "..."}`. |
| **Secrets file not found** | `.streamlit/secrets.toml` was not created | Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml`. |
| **Request timed out** | Long Gemini generation or slow workflow | Retry the question or simplify the prompt inside n8n. |

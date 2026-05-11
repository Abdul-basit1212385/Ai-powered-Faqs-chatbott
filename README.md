# AI-Powered FAQ Chatbot (Groq + NLP)

This project is a Flask-based FAQ chatbot that:
- matches user questions against a CSV FAQ dataset using TF-IDF + cosine similarity,
- returns the most relevant answer,
- optionally improves final wording using Groq API.

## Features
- Real-time web chat interface
- NLP preprocessing (normalization + stopword filtering)
- Semantic FAQ retrieval with confidence score
- Unknown-question fallback response
- Optional Groq response enhancement
- Admin panel to:
  - add/delete FAQs
  - upload CSV dataset

## Project Structure
- `app.py` - Flask app and API routes
- `services/faq_service.py` - FAQ loading, vectorization, similarity search
- `services/groq_client.py` - Groq API integration
- `services/text_processing.py` - input preprocessing
- `templates/` - HTML templates
- `static/` - CSS/JS assets
- `data/faqs.csv` - FAQ dataset

## Setup
1. Create virtual environment:
   - Windows PowerShell:
     - `python -m venv .venv`
     - `.venv\Scripts\Activate.ps1`
2. Install dependencies:
   - `pip install -r requirements.txt`
3. Configure environment:
   - Copy `.env.example` to `.env`
   - Add your `GROQ_API_KEY`
4. Run:
   - `python app.py`

Open:
- Chat UI: `http://127.0.0.1:5000/`
- Admin panel: `http://127.0.0.1:5000/admin`

## API Endpoints
- `POST /api/chat`
  - request: `{ "message": "How do I reset password?", "use_groq": true }`
  - response: `{ "answer": "...", "score": 0.83 }`
- `POST /api/admin/faqs`
- `DELETE /api/admin/faqs/<index>`
- `POST /api/admin/upload` (multipart CSV file)

import csv
import io
import os
import re

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request

from services.faq_service import FAQEntry, FAQService
from services.groq_client import enhance_response_with_groq

load_dotenv()

app = Flask(__name__)

faq_service = FAQService(
    csv_path=os.getenv("FAQ_DATA_PATH", "data/faqs.csv"),
    similarity_threshold=float(os.getenv("SIMILARITY_THRESHOLD", "0.35")),
    additional_csv_paths=[
        os.getenv("LIKE_COLLEGE_DATA_PATH", "data/like_college.csv")
    ],
)

UNKNOWN_RESPONSE = "Sorry, I could not find a relevant answer."


def _is_low_quality_faq_dataset(rows: list[FAQEntry]) -> bool:
    """Reject datasets where most 'questions' look like IDs, not natural language."""
    if not rows:
        return True

    sample = rows[: min(len(rows), 200)]
    alpha_like = 0
    for item in sample:
        # Natural-language questions should contain alphabetic words.
        if re.search(r"[a-zA-Z]{3,}", item.question):
            alpha_like += 1

    alpha_ratio = alpha_like / len(sample)
    return alpha_ratio < 0.6


@app.get("/")
def home():
    return render_template("index.html")


@app.get("/admin")
def admin():
    return render_template("admin.html", faqs=faq_service.base_faqs)


@app.post("/api/chat")
def chat():
    payload = request.get_json(silent=True) or {}
    question = (payload.get("message") or "").strip()
    use_groq = bool(payload.get("use_groq", True))

    if not question:
        return jsonify({"answer": "Please enter a question.", "score": 0.0}), 400

    answer, score = faq_service.find_best_answer(question)
    if not answer:
        return jsonify({"answer": UNKNOWN_RESPONSE, "score": score}), 200

    final_answer = (
        enhance_response_with_groq(question, answer) if use_groq else answer
    )
    return jsonify({"answer": final_answer, "score": score}), 200


@app.post("/api/admin/faqs")
def add_faq():
    payload = request.get_json(silent=True) or {}
    question = (payload.get("question") or "").strip()
    answer = (payload.get("answer") or "").strip()

    if not question or not answer:
        return jsonify({"error": "Question and answer are required."}), 400

    faq_service.add_faq(question, answer)
    return jsonify({"message": "FAQ added successfully."}), 201


@app.delete("/api/admin/faqs/<int:index>")
def delete_faq(index: int):
    deleted = faq_service.delete_faq(index)
    if not deleted:
        return jsonify({"error": "Invalid FAQ index."}), 404
    return jsonify({"message": "FAQ deleted successfully."}), 200


@app.post("/api/admin/upload")
def upload_faq_csv():
    if "file" not in request.files:
        return jsonify({"error": "CSV file is required."}), 400

    file = request.files["file"]
    if not file.filename.lower().endswith(".csv"):
        return jsonify({"error": "Only CSV files are supported."}), 400

    content = file.read().decode("utf-8-sig", errors="ignore")
    parsed = []

    # Try header-based parsing first, but accept common column name variants.
    reader = csv.DictReader(io.StringIO(content))
    fieldnames = [name.strip().lower() for name in (reader.fieldnames or [])]
    question_aliases = {"question", "questions", "query", "user_question", "prompt"}
    answer_aliases = {"answer", "answers", "response", "reply", "solution"}

    question_key = None
    answer_key = None
    for original_key in (reader.fieldnames or []):
        normalized = original_key.strip().lower()
        if normalized in question_aliases and not question_key:
            question_key = original_key
        if normalized in answer_aliases and not answer_key:
            answer_key = original_key

    if question_key and answer_key:
        for row in reader:
            question = (row.get(question_key) or "").strip()
            answer = (row.get(answer_key) or "").strip()
            if question and answer:
                parsed.append(FAQEntry(question=question, answer=answer))

    # Fallback: if headers are unsupported or missing, use first 2 CSV columns.
    if not parsed:
        rows = list(csv.reader(io.StringIO(content)))
        if rows:
            first_row = [cell.strip().lower() for cell in rows[0]]
            looks_like_header = (
                len(first_row) >= 2
                and (
                    first_row[0] in question_aliases
                    or first_row[1] in answer_aliases
                    or ("question" in first_row[0] and "answer" in first_row[1])
                )
            )
            data_rows = rows[1:] if looks_like_header else rows
            for row in data_rows:
                if len(row) < 2:
                    continue
                question = row[0].strip()
                answer = row[1].strip()
                if question and answer:
                    parsed.append(FAQEntry(question=question, answer=answer))

    if not parsed:
        return jsonify(
            {
                "error": "No valid rows found in CSV. Use either question/answer headers or place question and answer in the first two columns."
            }
        ), 400

    if _is_low_quality_faq_dataset(parsed):
        return jsonify(
            {
                "error": "Uploaded CSV seems invalid for FAQ chat. The question column mostly contains IDs/numbers instead of real question text."
            }
        ), 400

    faq_service.replace_all(parsed)
    return jsonify({"message": "FAQ dataset updated."}), 200


if __name__ == "__main__":
    debug_mode = os.getenv("FLASK_DEBUG", "true").lower() == "true"
    app.run(host="0.0.0.0", port=5000, debug=debug_mode)

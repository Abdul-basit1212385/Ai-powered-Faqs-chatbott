import csv
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Tuple

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from services.text_processing import preprocess_text


@dataclass
class FAQEntry:
    question: str
    answer: str


class FAQService:
    def __init__(
        self,
        csv_path: str,
        similarity_threshold: float = 0.35,
        additional_csv_paths: Optional[List[str]] = None,
    ) -> None:
        self.csv_path = Path(csv_path)
        self.additional_csv_paths = [
            Path(p) for p in (additional_csv_paths or []) if p
        ]
        self.similarity_threshold = similarity_threshold
        self.faqs: List[FAQEntry] = []
        self.base_faqs: List[FAQEntry] = []
        self.additional_faqs: List[FAQEntry] = []
        self.vectorizer = TfidfVectorizer()
        self._faq_vectors = None
        self.reload()

    def reload(self) -> None:
        self.base_faqs = self._read_csv(self.csv_path)
        self.additional_faqs = []
        for p in self.additional_csv_paths:
            self.additional_faqs.extend(self._read_csv(p))

        self.faqs = [*self.base_faqs, *self.additional_faqs]
        self._rebuild_vectors()

    def _read_csv(self, path: Path) -> List[FAQEntry]:
        if not path.exists():
            return []

        rows: List[FAQEntry] = []
        with path.open("r", encoding="utf-8", newline="") as file:
            reader = csv.DictReader(file)
            for row in reader:
                question = (row.get("question") or "").strip()
                answer = (row.get("answer") or "").strip()
                if question and answer:
                    rows.append(FAQEntry(question=question, answer=answer))
        return rows

    def _write_csv(self) -> None:
        self.csv_path.parent.mkdir(parents=True, exist_ok=True)
        with self.csv_path.open("w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=["question", "answer"])
            writer.writeheader()
            for faq in self.base_faqs:
                writer.writerow({"question": faq.question, "answer": faq.answer})

    def _rebuild_vectors(self) -> None:
        if not self.faqs:
            self._faq_vectors = None
            return
        processed_questions = [preprocess_text(faq.question) for faq in self.faqs]
        self._faq_vectors = self.vectorizer.fit_transform(processed_questions)

    def find_best_answer(self, user_question: str) -> Tuple[Optional[str], float]:
        if not user_question or not self.faqs or self._faq_vectors is None:
            return None, 0.0

        processed_query = preprocess_text(user_question)
        if not processed_query:
            return None, 0.0

        query_vector = self.vectorizer.transform([processed_query])
        similarities = cosine_similarity(query_vector, self._faq_vectors)[0]
        best_idx = similarities.argmax()
        score = float(similarities[best_idx])

        if score < self.similarity_threshold:
            return None, score
        return self.faqs[best_idx].answer, score

    def add_faq(self, question: str, answer: str) -> None:
        self.base_faqs.append(
            FAQEntry(question=question.strip(), answer=answer.strip())
        )
        self._write_csv()
        self.reload()

    def delete_faq(self, index: int) -> bool:
        if index < 0 or index >= len(self.base_faqs):
            return False
        del self.base_faqs[index]
        self._write_csv()
        self.reload()
        return True

    def replace_all(self, faqs: List[FAQEntry]) -> None:
        self.base_faqs = faqs
        self._write_csv()
        self.reload()

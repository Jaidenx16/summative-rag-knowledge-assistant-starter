from flask import Flask, jsonify, request
from flask_cors import CORS
import requests

from config import Config
from rag_service import answer_question

app = Flask(__name__)
CORS(app, resources={r"/api/*": {"origins": Config.CLIENT_ORIGIN}})


@app.get("/api/health")
def health():
    """Check that the backend is running."""
    return jsonify(
        {
            "status": "ok",
            "message": "Backend is running.",
        }
    ), 200


@app.post("/api/ask")
def ask_question():
    """Answer a question using the knowledge base."""
    data = request.get_json(silent=True)
    question = data.get("question") if isinstance(data, dict) else None

    if not isinstance(question, str) or not question.strip():
        return jsonify({"error": "Question is required."}), 400

    question = question.strip()
    try:
        return jsonify(answer_question(question)), 200
    except requests.RequestException:
        return jsonify(
            {
                "error": (
                    "Could not connect to Ollama. Check that it is running and "
                    "the configured models are installed."
                )
            }
        ), 502


if __name__ == "__main__":
    app.run(debug=True, port=5555)

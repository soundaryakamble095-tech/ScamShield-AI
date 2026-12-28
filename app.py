import os
import sqlite3
from flask import Flask, render_template, request, jsonify
from google import genai

app = Flask(__name__)

# Connect to Gemini AI
client = genai.Client(
    api_key=os.environ.get("GEMINI_API_KEY", "")
)

MODEL = "gemini-3.5-flash-lite"

# Database file
DATABASE = "conversations.db"

# Instructions for ScamShield AI
SYSTEM_PROMPT = """
You are ScamShield-AI, an intelligent cybersecurity assistant.

Your main purpose is to educate people and help them stay safe online.

You can answer questions about:

1. General cybersecurity
2. Phishing emails and suspicious links
3. UPI and banking scams
4. Fake job and shopping scams
5. Password and OTP security
6. Malware, viruses and ransomware
7. Online privacy and data protection
8. Instagram, WhatsApp and Facebook security
9. Cybercrime reporting and victim guidance
10. Practical cybersecurity tips

RULES:

- Answer cybersecurity questions directly.
- Use simple English.
- Explain difficult concepts with examples.
- Give step-by-step safety guidance.
- Remember the current conversation context.
- Never pretend to scan devices, accounts or links.
- Never request passwords, OTPs or private banking details.
- Never provide instructions for hacking, cybercrime,
  stealing credentials or unauthorized access.
- If someone asks an unrelated question, politely
  redirect them to cybersecurity topics.
- Give responsible and safe recommendations.
- If someone reports financial fraud in India,
  explain how to contact their bank and report it
  through the official 1930 cybercrime helpline
  or cybercrime.gov.in.
"""

# Create database and conversation table
def init_db():
    connection = sqlite3.connect(DATABASE)

    connection.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            role TEXT NOT NULL,
            message TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    connection.commit()
    connection.close()


# Get previous conversation
def get_history(session_id):
    connection = sqlite3.connect(DATABASE)

    rows = connection.execute("""
        SELECT role, message
        FROM messages
        WHERE session_id = ?
        ORDER BY id DESC
        LIMIT 12
    """, (session_id,)).fetchall()

    connection.close()

    return list(reversed(rows))


# Save conversation
def save_message(session_id, role, message):
    connection = sqlite3.connect(DATABASE)

    connection.execute("""
        INSERT INTO messages (session_id, role, message)
        VALUES (?, ?, ?)
    """, (session_id, role, message))

    connection.commit()
    connection.close()


# Homepage
@app.route("/")
def home():
    return render_template("index.html")


# Chatbot API
@app.route("/chat", methods=["POST"])
def chat():

    try:
        data = request.get_json(silent=True) or {}

        message = data.get("message", "").strip()
        session_id = data.get("session_id", "").strip()

        if not message or not session_id:
            return jsonify({
                "reply": "Please enter a message and start a chat."
            }), 400

        if len(message) > 4000:
            return jsonify({
                "reply": "Please keep your message under 4000 characters."
            }), 400

        if len(session_id) > 100:
            return jsonify({
                "reply": "Invalid chat session."
            }), 400

        # Save user message
        save_message(session_id, "user", message)

        # Retrieve conversation context
        history = get_history(session_id)

        conversation = [
            SYSTEM_PROMPT,
            "Previous conversation:"
        ]

        for role, text in history:
            conversation.append(f"{role}: {text}")

        conversation.append("assistant:")

        # Ask Gemini AI
        response = client.models.generate_content(
            model=MODEL,
            contents="\n".join(conversation)
        )

        reply = response.text or "Sorry, I could not generate an answer."

        # Save AI response
        save_message(session_id, "assistant", reply)

        return jsonify({
            "reply": reply
        })

    except Exception as e:
        app.logger.exception("Chat error")

        return jsonify({
            "reply": "Sorry, something went wrong. Please try again."
        }), 500


# Get previous messages
@app.route("/history/<session_id>")
def history(session_id):

    if len(session_id) > 100:
        return jsonify({"messages": []}), 400

    connection = sqlite3.connect(DATABASE)

    rows = connection.execute("""
        SELECT role, message
        FROM messages
        WHERE session_id = ?
        ORDER BY id ASC
        LIMIT 100
    """, (session_id,)).fetchall()

    connection.close()

    return jsonify({
        "messages": [
            {"role": role, "message": message}
            for role, message in rows
        ]
    })


# Start application
init_db()

if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5001)),
        debug=False
    )


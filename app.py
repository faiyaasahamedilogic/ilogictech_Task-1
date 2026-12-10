from datetime import date
import json
import os

from dotenv import load_dotenv
from flask import Flask, render_template, request
from groq import Groq

# Load secret keys from .env into environment variables
load_dotenv()

app = Flask(__name__)

EMPTY_EXPENSE = {
    "amount": "",
    "currency": "INR",
    "date": "",
    "category": "",
    "vendor": "unknown",
    "note": "",
}


def extract_expense_with_ai(raw_text: str) -> dict:
    """Send one line of expense text to Groq and return a 6-field dict."""
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key or api_key == "paste_your_groq_api_key_here":
        raise ValueError("GROQ_API_KEY is not set in .env")

    today_str = date.today().isoformat()
    prompt = f"""Extract expense details from the user's text.
Today's date is {today_str}. Use it to convert words like "today" or "yesterday" into YYYY-MM-DD.

Return ONLY a JSON object with these exact 6 keys:
- "amount": number (e.g. 450)
- "currency": string (default "INR" if not mentioned)
- "date": string in YYYY-MM-DD format (default "{today_str}" if not mentioned)
- "category": string (e.g. "Food", "Transport", "Shopping", "Bills", "Other")
- "vendor": string (store/restaurant name, or "unknown" if not mentioned)
- "note": string (short description)

User text: {raw_text}"""

    client = Groq(api_key=api_key)
    response = client.chat.completions.create(
        model="openai/gpt-oss-20b",
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_object"},
        temperature=0,
    )

    content = response.choices[0].message.content
    data = json.loads(content)

    # Ensure all 6 keys exist so the HTML table never breaks
    return {
        "amount": data.get("amount", ""),
        "currency": data.get("currency", "INR") or "INR",
        "date": data.get("date", today_str) or today_str,
        "category": data.get("category", ""),
        "vendor": data.get("vendor", "unknown") or "unknown",
        "note": data.get("note", raw_text),
    }


@app.route("/", methods=["GET"])
def index():
    return render_template("index.html", expense=None, saved=None, error=None, raw_text="")


@app.route("/extract", methods=["POST"])
def extract():
    raw_text = request.form.get("raw_text", "").strip()
    if not raw_text:
        return render_template(
            "index.html",
            expense=None,
            saved=None,
            error="Please type an expense first.",
            raw_text="",
        )

    try:
        expense = extract_expense_with_ai(raw_text)
        error = None
    except Exception as exc:
        # Fallback: show friendly error + empty table so user can still enter it manually
        error = f"AI extraction failed ({exc}). You can fill in the table manually below."
        expense = {**EMPTY_EXPENSE, "date": date.today().isoformat(), "note": raw_text}

    return render_template(
        "index.html",
        expense=expense,
        saved=None,
        error=error,
        raw_text=raw_text,
    )


@app.route("/save", methods=["POST"])
def save():
    # Still just prints to terminal for now — next step adds SQLite!
    submitted_data = dict(request.form)
    print("Saved to server:", submitted_data)
    return render_template(
        "index.html",
        expense=None,
        saved=submitted_data,
        error=None,
        raw_text="",
    )


if __name__ == "__main__":
    app.run(debug=True)

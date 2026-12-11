from datetime import date, datetime
import json
import os
import sqlite3

from dotenv import load_dotenv
from flask import Flask, redirect, render_template, request, url_for
from groq import Groq

# Load secret keys from .env into environment variables
load_dotenv()

app = Flask(__name__)

DB_PATH = "expenses.db"

EMPTY_EXPENSE = {
    "amount": "",
    "currency": "INR",
    "date": "",
    "category": "",
    "vendor": "unknown",
    "note": "",
}


def get_db_connection():
    """Open a connection to expenses.db with dictionary-like row access."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create the expenses table if it does not exist yet."""
    conn = get_db_connection()
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            amount REAL NOT NULL,
            currency TEXT NOT NULL,
            date TEXT NOT NULL,
            category TEXT NOT NULL,
            vendor TEXT NOT NULL,
            note TEXT NOT NULL
        )
        """
    )
    conn.commit()
    conn.close()


def validate_expense(form_data):
    """Validate and clean submitted form fields. Returns (data_dict, error_str)."""
    raw_values = {
        "amount": form_data.get("amount", "").strip(),
        "currency": form_data.get("currency", "").strip() or "INR",
        "date": form_data.get("date", "").strip(),
        "category": form_data.get("category", "").strip() or "Other",
        "vendor": form_data.get("vendor", "").strip() or "unknown",
        "note": form_data.get("note", "").strip(),
    }

    try:
        amount_val = float(raw_values["amount"])
        if amount_val <= 0:
            return raw_values, "Amount must be greater than 0."
    except ValueError:
        return raw_values, "Amount must be a valid number (for example: 450)."

    try:
        datetime.strptime(raw_values["date"], "%Y-%m-%d")
    except ValueError:
        return raw_values, "Date must be in YYYY-MM-DD format (for example: 2026-12-10)."

    cleaned = {**raw_values, "amount": amount_val}
    return cleaned, None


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


init_db()


@app.route("/", methods=["GET"])
def index():
    return render_template("index.html", expense=None, error=None, raw_text="")


@app.route("/extract", methods=["POST"])
def extract():
    raw_text = request.form.get("raw_text", "").strip()
    if not raw_text:
        return render_template(
            "index.html",
            expense=None,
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
        error=error,
        raw_text=raw_text,
    )


@app.route("/save", methods=["POST"])
def save():
    cleaned, error = validate_expense(request.form)
    if error:
        # Re-show the editable table with the user's typed values preserved
        return render_template(
            "index.html",
            expense=cleaned,
            error=error,
            raw_text="",
        )

    conn = get_db_connection()
    conn.execute(
        """
        INSERT INTO expenses (amount, currency, date, category, vendor, note)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            cleaned["amount"],
            cleaned["currency"],
            cleaned["date"],
            cleaned["category"],
            cleaned["vendor"],
            cleaned["note"],
        ),
    )
    conn.commit()
    conn.close()

    return redirect(url_for("list_expenses"))


@app.route("/list", methods=["GET"])
def list_expenses():
    conn = get_db_connection()
    expenses = conn.execute(
        "SELECT id, amount, currency, date, category, vendor, note FROM expenses ORDER BY id DESC"
    ).fetchall()
    conn.close()
    return render_template("list.html", expenses=expenses)


if __name__ == "__main__":
    app.run(debug=True)

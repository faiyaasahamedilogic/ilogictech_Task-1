# Project Journey — Smart Expense Logger

**Goal:** Complete the Smart Expense Logger (Flask + Groq AI + SQLite) with full understanding—no comprehension debt.

---

## What We Built & Learned

### 1. Browser ↔ Flask Loop (Practice App)
- Built a minimal 3-route Flask app (`/` → `/extract` → `/save`) using hardcoded data first.
- **Key concept:** Routes (`/`, `/extract`, `/save`) are like doorbells on `app.py`. When an HTML `<form action="/save" method="post">` is submitted, the browser sends a snapshot of the current `<input>` values in the table to Flask, which reads them from `request.form`.

### 2. Groq AI Extraction & Error Handling
- Kept `GROQ_API_KEY` out of source code by storing it in `.env` (loaded via `python-dotenv` and `os.getenv("GROQ_API_KEY")`) and ignoring `.env` in `.gitignore`.
- Passed `date.today().isoformat()` into the prompt so the AI can convert relative words like `"yesterday"` into `YYYY-MM-DD`.
- Wrapped the Groq API call and `json.loads(...)` in `try / except` so if Groq fails or returns unreadable output, the app shows a friendly error message and an empty editable table for manual entry instead of crashing.

### 3. Debugging Lesson: `404 model_not_found`
- **Problem:** `llama-3.3-70b-versatile` returned `Error code: 404 - model_not_found`.
- **4-step debugging process:**
  1. Read the error code and message (`model_not_found` → key worked, model ID wasn't available on this account).
  2. Query the API for available models (`c.models.list().data`).
  3. Test a candidate (`openai/gpt-oss-20b`) in isolation with `python -c "..."` to confirm it returns clean JSON.
  4. Update `app.py` and re-test in the browser.

### 4. Server Validation, SQLite, `/list`, & Styling
- **Startup (`init_db`):** Automatically creates `expenses.db` and the `expenses` table (`CREATE TABLE IF NOT EXISTS`).
- **Validation (`validate_expense`):** Checks that `amount` is a positive number and `date` is a valid `YYYY-MM-DD` date before touching the database; re-shows the editable table with the user's values if invalid.
- **SQL Injection Prevention:** Uses `?` placeholders in `INSERT INTO expenses ... VALUES (?, ?, ?, ?, ?, ?)` so SQLite keeps the SQL command separate from user data.
- **Post/Redirect/Get (`redirect(url_for("list_expenses"))`):** After saving, redirects to `/list` so refreshing the browser reloads the list instead of re-submitting and duplicating the expense.
- **List View & Styling:** Added `templates/list.html` (`ORDER BY id DESC`) and `static/style.css` for clean layout and table styling.

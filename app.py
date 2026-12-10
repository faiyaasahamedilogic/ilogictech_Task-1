from flask import Flask, render_template, request

app = Flask(__name__)


@app.route("/", methods=["GET"])
def index():
    return render_template("index.html", expense=None, saved=None)


@app.route("/extract", methods=["POST"])
def extract():
    raw_text = request.form.get("raw_text", "")
    print("User typed:", raw_text)

    # Hardcoded fake expense for now (no AI yet)
    fake_expense = {
        "amount": 450,
        "currency": "INR",
        "date": "2026-12-09",
        "category": "Food",
        "vendor": "unknown",
        "note": "lunch with client",
    }
    return render_template("index.html", expense=fake_expense, saved=None)


@app.route("/save", methods=["POST"])
def save():
    # request.form holds whatever is currently inside the table's <input> boxes
    submitted_data = dict(request.form)
    print("Saved to server:", submitted_data)
    return render_template("index.html", expense=None, saved=submitted_data)


if __name__ == "__main__":
    app.run(debug=True)

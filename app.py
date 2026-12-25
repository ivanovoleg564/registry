import os, json
from datetime import datetime
from calendar import monthrange
from flask import Flask, render_template, request, redirect, send_from_directory

app = Flask(__name__)
os.makedirs("data/uploads", exist_ok=True)
DB = "data/db.json"


def load():
    if not os.path.exists(DB):
        return []
    with open(DB, encoding="utf-8") as f:
        return json.load(f)


def save(data):
    with open(DB, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)


def add_months(d, m):
    y = d.year + (d.month - 1 + m) // 12
    mo = (d.month - 1 + m) % 12 + 1
    return datetime(y, mo, min(d.day, monthrange(y, mo)[1]))


@app.route("/")
def index():
    items = []
    for r in load():
        end = add_months(datetime.fromisoformat(r["purchase_date"]), r["warranty_months"])
        items.append({**r, "end": end.strftime("%Y-%m-%d"),
                      "days": (end - datetime.now()).days})
    return render_template("index.html", items=items)


@app.route("/add", methods=["GET", "POST"])
def add():
    if request.method == "GET":
        return render_template("form.html", errors=[], form={})

    f = request.form
    name = f["name"].strip()
    serial = f["serial"].strip()
    pdate = f["purchase_date"]
    months = int(f["warranty_months"])
    data = load()

    errors = []
    if not name or not serial:
        errors.append("Заполните все поля")
    if not 1 <= months <= 600:
        errors.append("Гарантия 1-600 мес.")
    if any(x["serial"] == serial for x in data):
        errors.append("Серийник уже есть")
    try:
        if datetime.fromisoformat(pdate) > datetime.now():
            errors.append("Дата из будущего")
    except ValueError:
        errors.append("Неверная дата")

    if errors:
        return render_template("form.html", errors=errors, form=f)

    receipt = None
    file = request.files.get("receipt")
    if file and file.filename:
        receipt = serial + os.path.splitext(file.filename)[1]
        file.save("data/uploads/" + receipt)

    new_id = max([x["id"] for x in data], default=0) + 1
    data.append({"id": new_id, "name": name, "serial": serial,
                 "purchase_date": pdate, "warranty_months": months,
                 "receipt": receipt})
    save(data)
    return redirect("/")


@app.route("/delete/<int:item_id>", methods=["POST"])
def delete(item_id):
    save([x for x in load() if x["id"] != item_id])
    return redirect("/")


@app.route("/receipt/<filename>")
def receipt(filename):
    return send_from_directory("data/uploads", filename)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
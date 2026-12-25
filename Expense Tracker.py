import html
import json
import math
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs

# Expenses are saved in this file, in the same folder as the code
DATA_FILE = Path(__file__).with_name("expenses.json")


def load_expenses():
    if DATA_FILE.exists():
        return json.loads(DATA_FILE.read_text(encoding="utf-8"))
    return []


def save_expenses(expenses):
    DATA_FILE.write_text(json.dumps(expenses, indent=2), encoding="utf-8")


def build_page():
    expenses = load_expenses()
    total = sum(x["cost"] for x in expenses)
    rows = "".join(
        f"""<tr>
          <td>{html.escape(x["item"])}</td>
          <td>Rs. {x["cost"]:,.2f}</td>
          <td><form method="post">
            <button class="delete" name="delete" value="{i}">Delete</button>
          </form></td>
        </tr>"""
        for i, x in enumerate(expenses)
    )
    if not rows:
        rows = '<tr><td colspan="3">No expenses yet. Add your first one above.</td></tr>'

    return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Expense Tracker</title>
<style>
  body {{ font-family: Segoe UI, sans-serif; background: #eef1f7; color: #1d2647; }}
  main {{ max-width: 520px; margin: 40px auto; background: white; padding: 26px; border-radius: 14px; }}
  input {{ box-sizing: border-box; width: 100%; padding: 11px; margin-bottom: 10px; font-size: 16px; }}
  button {{ background: #1d2647; color: white; border: 0; padding: 11px 16px; border-radius: 7px; cursor: pointer; }}
  .delete {{ background: #b3261e; padding: 6px 10px; }}
  .total {{ font-size: 24px; font-weight: bold; background: #fff3c4; padding: 14px; }}
  table {{ width: 100%; border-collapse: collapse; }}
  td {{ padding: 9px 4px; border-bottom: 1px solid #ddd; overflow-wrap: anywhere; }}
</style>
</head>
<body>
<main>
  <h1>Expense Tracker</h1>
  <form method="post">
    <input name="item" placeholder="Item name" maxlength="60" required>
    <input name="cost" type="number" step="0.01" min="0.01" placeholder="Price (Rs)" required>
    <button>Add expense</button>
  </form>
  <p class="total">Total: Rs. {total:,.2f}</p>
  <table>{rows}</table>
</main>
</body>
</html>"""


class App(BaseHTTPRequestHandler):
    def do_GET(self):
        page = build_page().encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(page)

    def do_POST(self):
        size = int(self.headers.get("Content-Length", 0))
        data = parse_qs(self.rfile.read(size).decode())
        expenses = load_expenses()

        if "delete" in data:
            index = int(data["delete"][0])
            if 0 <= index < len(expenses):
                expenses.pop(index)
        else:
            item = data.get("item", [""])[0].strip()
            try:
                cost = float(data.get("cost", [""])[0])
            except ValueError:
                cost = 0
            if item and math.isfinite(cost) and cost > 0:
                expenses.append({"item": item, "cost": cost})

        save_expenses(expenses)
        # Go back to the home page, so refreshing does not add the item twice
        self.send_response(303)
        self.send_header("Location", "/")
        self.end_headers()


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", 0), App)  # 0 = pick any free port
    url = f"http://localhost:{server.server_port}"
    print("App is running at", url)
    print("Press Ctrl + C to stop.")
    webbrowser.open(url)
    server.serve_forever()
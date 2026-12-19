import json, os, requests
from flask import Flask, request

TOKEN = "9045296725:AAEkqwh3CffhCJWje-wmdoEzCBsrKXJWWAo"      # @BotFather থেকে নেওয়া টোকেন
ADMIN_ID = 8920329234         # আপনার নিজের টেলিগ্রাম ইউজার আইডি
API = f"https://api.telegram.org/bot{TOKEN}"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FILE = os.path.join(BASE_DIR, "buttons.json")
LOG = os.path.join(BASE_DIR, "messages.json")
STATE_FILE = os.path.join(BASE_DIR, "state.json")

DEFAULT = [
    {"label": f"বাটন {i}", "color": None,
     "steps": [f"বাটন {i} এর ১ম মেসেজ", f"বাটন {i} এর ২য় মেসেজ"]}
    for i in range(1, 6)
]
VALID_COLORS = {"primary", "success", "danger"}

app = Flask(__name__)


# ---------- ছোট helper ফাংশন ----------
def load():
    if os.path.exists(FILE):
        with open(FILE, encoding="utf-8") as f:
            return json.load(f)
    return DEFAULT


def save(data):
    with open(FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def log_load():
    if os.path.exists(LOG):
        with open(LOG, encoding="utf-8") as f:
            return json.load(f)
    return []


def log_add(user, button, step, text):
    logs = log_load()
    logs.append({"name": user.get("first_name", ""), "username": user.get("username"),
                 "id": user["id"], "button": button, "step": step, "text": text})
    with open(LOG, "w", encoding="utf-8") as f:
        json.dump(logs, f, ensure_ascii=False, indent=2)


def state_load():
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, encoding="utf-8") as f:
            return json.load(f)
    return {}


def state_save(s):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(s, f, ensure_ascii=False, indent=2)


def get_user_state(user_id):
    s = state_load()
    return s.get(str(user_id))


def set_user_state(user_id, value):
    s = state_load()
    if value is None:
        s.pop(str(user_id), None)
    else:
        s[str(user_id)] = value
    state_save(s)


def keyboard():
    data = load()
    labels = data
    rows = []
    row = []
    for b in labels:
        btn = {"text": b["label"]}
        if b.get("color"):
            btn["style"] = b["color"]
        row.append(btn)
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    return {"keyboard": rows, "resize_keyboard": True}


def send(chat_id, text, reply_markup=None):
    payload = {"chat_id": chat_id, "text": text}
    if reply_markup:
        payload["reply_markup"] = json.dumps(reply_markup)
    requests.post(f"{API}/sendMessage", json=payload, timeout=10)


# ---------- অ্যাডমিন কমান্ড ----------
def cmd_start(chat_id, user):
    set_user_state(user["id"], None)
    send(chat_id, "স্বাগতম! নিচের বাটন থেকে বেছে নিন 👇", keyboard())


def cmd_setbutton(chat_id, user, text):
    try:
        _, n, label = text.split(maxsplit=2)
        data = load()
        data[int(n) - 1]["label"] = label
        save(data)
        send(chat_id, "বাটন আপডেট ✅", keyboard())
    except Exception:
        send(chat_id, "ব্যবহার: /setbutton 2 নতুন লেখা")


def cmd_setcolor(chat_id, user, text):
    try:
        _, n, color = text.split()
        color = color.lower()
        if color == "none":
            color = None
        elif color not in VALID_COLORS:
            raise ValueError
        data = load()
        data[int(n) - 1]["color"] = color
        save(data)
        send(chat_id, "রং আপডেট ✅", keyboard())
    except Exception:
        send(chat_id, "ব্যবহার: /setcolor বাটন-নং primary/success/danger/none")


def cmd_setstep(chat_id, user, text):
    try:
        _, n, s, msg = text.split(maxsplit=3)
        data = load()
        steps = data[int(n) - 1]["steps"]
        s = int(s) - 1
        if s == len(steps):
            steps.append(msg)
        elif 0 <= s < len(steps):
            steps[s] = msg
        else:
            raise ValueError
        save(data)
        send(chat_id, "ধাপ আপডেট ✅")
    except Exception:
        send(chat_id, "ব্যবহার: /setstep বাটন-নং ধাপ-নং মেসেজ")


def cmd_delstep(chat_id, user, text):
    try:
        _, n, s = text.split()
        data = load()
        data[int(n) - 1]["steps"].pop(int(s) - 1)
        save(data)
        send(chat_id, "ধাপ মুছে গেছে ✅")
    except Exception:
        send(chat_id, "ব্যবহার: /delstep বাটন-নং ধাপ-নং")


def cmd_flow(chat_id, user):
    out = []
    for i, b in enumerate(load(), 1):
        out.append(f"{i}. [{b['label']}]")
        out += [f"   ধাপ {j}: {m}" for j, m in enumerate(b["steps"], 1)]
    send(chat_id, "\n".join(out))


def cmd_list(chat_id, user):
    logs = log_load()
    if not logs:
        send(chat_id, "এখনো কোনো মেসেজ আসেনি।")
        return
    lines = []
    for n, m in enumerate(logs, 1):
        who = m["name"] + (f" (@{m['username']})" if m.get("username") else "")
        lines.append(f"{n}. 👤 {who}\n   {m['button']} › ধাপ {m['step']}\n   💬 {m['text']}")
    chunk = ""
    for line in lines:
        if len(chunk) + len(line) > 3800:
            send(chat_id, chunk)
            chunk = ""
        chunk += line + "\n\n"
    if chunk:
        send(chat_id, chunk)


def cmd_clear(chat_id, user):
    if os.path.exists(LOG):
        os.remove(LOG)
    send(chat_id, "লিস্ট খালি করা হয়েছে ✅")


ADMIN_COMMANDS = {
    "/setbutton": cmd_setbutton,
    "/setcolor": cmd_setcolor,
    "/setstep": cmd_setstep,
    "/delstep": cmd_delstep,
}
ADMIN_COMMANDS_NOARG = {
    "/flow": cmd_flow,
    "/list": cmd_list,
    "/clear": cmd_clear,
}


# ---------- মূল মেসেজ হ্যান্ডলিং ----------
def handle_text(chat_id, user, text):
    # কমান্ড হ্যান্ডলিং (শুধু অ্যাডমিন)
    first_word = text.split()[0] if text.split() else ""
    if first_word in ADMIN_COMMANDS or first_word in ADMIN_COMMANDS_NOARG:
        if user["id"] != ADMIN_ID:
            return
        if first_word in ADMIN_COMMANDS:
            ADMIN_COMMANDS[first_word](chat_id, user, text)
        else:
            ADMIN_COMMANDS_NOARG[first_word](chat_id, user)
        return

    if text == "/start":
        cmd_start(chat_id, user)
        return

    data = load()

    # বাটন চাপা হলে নতুন ফ্লো শুরু
    for i, b in enumerate(data):
        if text == b["label"]:
            send(chat_id, b["steps"][0])
            if len(b["steps"]) > 1:
                set_user_state(user["id"], {"flow": [i, 1], "answers": []})
            else:
                set_user_state(user["id"], None)
            return

    # চলমান ফ্লোতে ইউজারের জবাব
    st = get_user_state(user["id"])
    if st and "flow" in st:
        i, step = st["flow"]
        log_add(user, data[i]["label"], step, text)
        st.setdefault("answers", []).append([data[i]["steps"][step - 1], text])
        send(chat_id, data[i]["steps"][step])
        if step + 1 < len(data[i]["steps"]):
            st["flow"] = [i, step + 1]
            set_user_state(user["id"], st)
        else:
            who = user.get("first_name", "") + (f" (@{user['username']})" if user.get("username") else "")
            lines = [f"✅ {who} '{data[i]['label']}' সম্পন্ন করেছে\n"]
            for n, (q, a) in enumerate(st.get("answers", []), 1):
                lines.append(f"{n}. ❓ {q}\n   💬 {a}\n")
            report = "\n".join(lines)
            for k in range(0, len(report), 3800):
                send(ADMIN_ID, report[k:k + 3800])
            set_user_state(user["id"], None)


# ---------- Flask route: টেলিগ্রাম এখানে POST করবে ----------
@app.route("/webhook", methods=["POST"])
def webhook():
    update = request.get_json(force=True, silent=True) or {}
    msg = update.get("message")
    if msg and "text" in msg:
        chat_id = msg["chat"]["id"]
        user = msg["from"]
        handle_text(chat_id, user, msg["text"])
    return "ok"


@app.route("/")
def home():
    return "Bot is running."

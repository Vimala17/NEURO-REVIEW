"""Flask API: login/signup, MRI analysis, case history. Run: python api.py"""
import base64, io, json, os, secrets, sqlite3, time
from functools import wraps
import numpy as np
from flask import Flask, jsonify, request, session
from PIL import Image
from werkzeug.security import check_password_hash, generate_password_hash
from common import heatmap, load_model, predict
from summarize import summarize

# case time India time lo (Linux server lo matrame; Windows lo system time vaadutundi)
if hasattr(time, "tzset"):
    os.environ["TZ"] = "Asia/Kolkata"
    time.tzset()

DB = "app_data.db"                                # users, cases ikkada save

# login cookie ni sign cheyadaniki secret key (okkasare create avuthundi)
if not os.path.exists(".secret_key"):
    open(".secret_key", "w").write(secrets.token_hex(32))

app = Flask(__name__)
app.config.update(SECRET_KEY=open(".secret_key").read(), MAX_CONTENT_LENGTH=50 * 1024 * 1024,
                  SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax")
model, threshold = load_model()


def db(sql, args=()):
    """Oka SQL run chesi rows istundi."""
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    with con:                                     # automatic commit
        cur = con.execute(sql, args)
        rows, last = cur.fetchall(), cur.lastrowid
    con.close()
    return rows, last


db("CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, username TEXT UNIQUE, name TEXT, password TEXT)")
db("CREATE TABLE IF NOT EXISTS cases(id INTEGER PRIMARY KEY, user_id INTEGER, code TEXT, created TEXT, "
   "status TEXT, data TEXT)")


def login_required(fn):
    """Login lekapothe 401."""
    @wraps(fn)
    def wrapper(*a, **k):
        if "uid" not in session:
            return jsonify(error="Please log in"), 401
        return fn(*a, **k)
    return wrapper


def start_session(uid, name):
    session.clear()
    session["uid"], session["name"] = uid, name
    return jsonify(name=name)


@app.post("/api/signup")
def signup():
    d = request.get_json(silent=True) or {}
    user = str(d.get("username", "")).strip().lower()
    name, pw = str(d.get("name", "")).strip(), str(d.get("password", ""))
    if len(user) < 3 or not name or len(pw) < 8:
        return jsonify(error="Username 3+ letters, name, and password 8+ characters required"), 400
    try:                                          # password hash ga save (plain kaadu)
        _, uid = db("INSERT INTO users(username,name,password) VALUES(?,?,?)",
                    (user, name, generate_password_hash(pw)))
    except sqlite3.IntegrityError:
        return jsonify(error="Username already exists"), 409
    return start_session(uid, name)


@app.post("/api/login")
def login():
    d = request.get_json(silent=True) or {}
    rows, _ = db("SELECT * FROM users WHERE username=?", (str(d.get("username", "")).strip().lower(),))
    if not rows or not check_password_hash(rows[0]["password"], str(d.get("password", ""))):
        time.sleep(1)                             # password guessing slow cheyadaniki
        return jsonify(error="Wrong username or password"), 401
    return start_session(rows[0]["id"], rows[0]["name"])


@app.post("/api/logout")
def logout():
    session.clear()
    return jsonify(ok=True)


@app.get("/api/me")
def me():
    return jsonify(name=session.get("name"))


def data_url(img):
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def looks_like_mri(img):
    """Basic check: grayscale image, chuttu dark background. Idi poorthi MRI detector kaadu."""
    a = np.array(img.resize((128, 128)), dtype=float)
    color = (a.max(axis=2) - a.min(axis=2)).mean()
    gray = a.mean(axis=2)
    border = np.concatenate([gray[0], gray[-1], gray[:, 0], gray[:, -1]])
    return color < 15 and np.median(border) < 60


@app.post("/api/analyze")
@login_required
def analyze():
    code = request.form.get("case_code", "").strip()[:40] or time.strftime("CASE-%Y%m%d-%H%M%S")
    results, skipped = [], []
    start = time.time()
    for f in request.files.getlist("files"):
        try:
            img = Image.open(f.stream).convert("RGB")
        except OSError:
            skipped.append(f.filename)
            continue
        if not looks_like_mri(img):               # MRI laaga lekapothe model ki pampam
            skipped.append(f.filename)
            continue
        r = predict(model, img, threshold)
        r["name"] = f"slice{len(results) + 1}"    # LLM ki file peru pampam (privacy)
        r["file"] = f.filename
        heat = heatmap(model, img)
        img.thumbnail((512, 512))                 # database chinnaga undadaniki
        r["image"], r["heatmap"] = data_url(img), data_url(heat)
        r["decision"] = ""                        # doctor agree / disagree
        results.append(r)
    if not results:
        return jsonify(error="No brain MRI slices found. Please upload MRI images."), 400
    model_done = time.time()
    text, source = summarize(results, request.form.get("use_llm") == "true")
    print(f"Time: model {model_done - start:.1f}s, summary {time.time() - model_done:.1f}s")
    data = {"results": results, "summary": text, "source": source, "notes": ""}
    created = time.strftime("%Y-%m-%d %H:%M")
    _, cid = db("INSERT INTO cases(user_id,code,created,status,data) VALUES(?,?,?,?,?)",
                (session["uid"], code, created, "draft", json.dumps(data)))
    return jsonify(id=cid, code=code, created=created, status="draft", skipped=skipped, **data)


@app.get("/api/cases")
@login_required
def cases():
    rows, _ = db("SELECT * FROM cases WHERE user_id=? ORDER BY id DESC", (session["uid"],))
    out = []
    for c in rows:
        res = json.loads(c["data"])["results"]
        out.append({"id": c["id"], "code": c["code"], "created": c["created"], "status": c["status"],
                    "slices": len(res), "flagged": sum(r["flagged"] for r in res)})
    return jsonify(out)


@app.get("/api/stats")
@login_required
def stats():
    """Dashboard kosam: ee doctor cases nundi lekkalu."""
    rows, _ = db("SELECT * FROM cases WHERE user_id=? ORDER BY id DESC", (session["uid"],))
    classes = {"glioma": 0, "meningioma": 0, "pituitary": 0, "notumor": 0}
    slices = flagged = agree = disagree = signed = 0
    days, queue = {}, []
    for c in rows:
        res = json.loads(c["data"])["results"]
        n = sum(r["flagged"] for r in res)
        slices += len(res)
        flagged += n
        days[c["created"][:10]] = days.get(c["created"][:10], 0) + 1
        for r in res:
            classes[r["class"]] += 1
            agree += r["decision"] == "agree"
            disagree += r["decision"] == "disagree"
        if c["status"] == "signed":
            signed += 1
        else:                                     # sign kani cases = worklist
            top = max(r["abnormal_prob"] for r in res)
            queue.append({"id": c["id"], "code": c["code"], "flagged": n, "slices": len(res), "top": top})
    queue.sort(key=lambda q: (-q["top"], -q["flagged"]))      # risk ekkuva mundu
    return jsonify(total=len(rows), signed=signed, slices=slices, flagged=flagged, agree=agree,
                   disagree=disagree, classes=classes, days=sorted(days.items())[-7:], queue=queue[:6])


@app.delete("/api/cases/<int:cid>")
@login_required
def delete_case(cid):
    c = own_case(cid)
    if not c:
        return jsonify(error="Case not found"), 404
    if c["status"] == "signed":                   # sign chesina report delete cheyakudadu
        return jsonify(error="Signed case cannot be deleted"), 409
    db("DELETE FROM cases WHERE id=?", (cid,))
    return jsonify(ok=True)


def own_case(cid):
    """Vere doctor case chudakunda user_id check."""
    rows, _ = db("SELECT * FROM cases WHERE id=? AND user_id=?", (cid, session["uid"]))
    return rows[0] if rows else None


@app.get("/api/cases/<int:cid>")
@login_required
def get_case(cid):
    c = own_case(cid)
    if not c:
        return jsonify(error="Case not found"), 404
    return jsonify(id=c["id"], code=c["code"], created=c["created"], status=c["status"], **json.loads(c["data"]))


@app.put("/api/cases/<int:cid>")
@login_required
def update_case(cid):
    c = own_case(cid)
    if not c:
        return jsonify(error="Case not found"), 404
    if c["status"] == "signed":                   # sign chesaka marchakudadu
        return jsonify(error="Signed case cannot be changed"), 409
    d = request.get_json(silent=True) or {}
    data = json.loads(c["data"])
    data["summary"] = str(d.get("summary", data["summary"]))
    data["notes"] = str(d.get("notes", data["notes"]))
    for r, dec in zip(data["results"], d.get("decisions", [])):
        r["decision"] = dec if dec in ("agree", "disagree") else ""
    status = "signed" if d.get("sign") else "draft"
    if status == "signed":
        if any(r["flagged"] and not r["decision"] for r in data["results"]):
            return jsonify(error="Review every flagged slice before signing"), 400
        data["signed_by"], data["signed_at"] = session["name"], time.strftime("%Y-%m-%d %H:%M")
    db("UPDATE cases SET status=?, data=? WHERE id=?", (status, json.dumps(data), cid))
    return jsonify(id=cid, code=c["code"], created=c["created"], status=status, **data)


if __name__ == "__main__":
    app.run(port=5000)                            # ee computer lo matrame
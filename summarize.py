"""Flags nundi doctor kosam short summary draft (Groq LLM tho)."""
import os
import time
import requests

if os.path.exists(".env"):                        # .env file unte
    for line in open(".env", encoding="utf-8-sig"):   # okkokka line chaduvu
        if "=" in line:                           # NAME=value unte
            name, value = line.split("=", 1)      # = daggara vidadeeyi
            os.environ[name.strip()] = value.strip().strip('"')  # .env value vaadu

URL = "https://api.groq.com/openai/v1/chat/completions"
LLM = "openai/gpt-oss-20b"                        # summary rase model


def facts(results):
    """Summary lo vaade nijalu (model output matrame)."""
    lines = [f"Slices reviewed: {len(results)}"]
    fl = [r for r in results if r["flagged"]]
    lines.append(f"Slices flagged: {len(fl)}")
    for r in fl:
        kind = r["class"] if r["class"] != "notumor" else "unclear"
        lines.append(f"- {r['name']}: pattern resembles {kind}, abnormal score {r['abnormal_prob']:.0%}"
                     + (" (low certainty)" if r["uncertain"] else ""))
    un = [r["name"] for r in results if r["uncertain"] and not r["flagged"]]
    if un:
        lines.append("Uncertain unflagged slices: " + ", ".join(un))
    return "\n".join(lines)


def template_summary(results):
    """LLM lekunda kuda panichese fixed summary."""
    return ("DRAFT for radiologist review\n\n" + facts(results) +
            "\n\nThis research prototype is not a diagnosis. Unflagged slices may still be abnormal. "
            "Please review all slices.")


def ask_llm(prompt, model=LLM, tries=6, timeout=90):
    """Groq ki prompt pampi reply teesukuntundi. Fail ayithe clear error."""
    key = os.environ.get("GROQ_API_KEY")          # key ni code lo rayam
    if not key:
        raise requests.RequestException("GROQ_API_KEY ledu. .env file chudandi.")
    error = "teliyadu"
    for attempt in range(tries):                  # enni sarlu try cheyali
        try:
            r = requests.post(URL, headers={"Authorization": f"Bearer {key}"},
                              json={"model": model, "temperature": 0,
                                    "messages": [{"role": "user", "content": prompt}]},
                              timeout=timeout)
        except (requests.ConnectionError, requests.Timeout) as e:   # internet problem
            error, wait = f"internet: {e}", 5
        else:
            if r.ok:
                text = (r.json()["choices"][0]["message"].get("content") or "").strip()
                if text:
                    return text
                error, wait = "khali reply", 5
            elif r.status_code == 429 or r.status_code >= 500:      # limit / server
                error = f"{r.status_code}: {r.text[:300]}"
                wait = float(r.headers.get("retry-after", 15))
                if wait > 180:                    # roju limit ayipoyindi
                    break
            else:                                 # 401 key tappu, 404 model ledu
                raise requests.RequestException(f"{r.status_code}: {r.text[:300]}")
        if attempt < tries - 1:
            print(f"Groq: {wait:.0f} seconds aagi malli try ({error[:80]})")
            time.sleep(wait)
    raise requests.RequestException(error)


def llm_summary(results, tries=6, timeout=90):
    """LLM rasina summary. Error unte bayataki cheptundi."""
    prompt = ("Write a short draft note (under 120 words) for a radiologist using ONLY these facts. "
              "Mention every flagged slice by its name. "
              "Mention ONLY the predicted class that is written for each slice. "
              "Never mention another tumour type unless it is listed as the pattern for that same slice. "
              "Never write 'also noted', 'also seen', or 'additional' unless the facts list that finding. "
              "Never call slices axial or consecutive. Say 'pituitary tumour pattern', not 'pituitary gland'. "
              "Do not add findings, locations, sizes or advice about treatment. Use cautious wording "
              "such as 'may' and say the radiologist must decide.\n\n" + facts(results))
    return ask_llm(prompt, tries=tries, timeout=timeout) + "\n\n(AI draft, not a diagnosis. Radiologist review required.)"


LABEL = {"glioma": "glioma", "meningioma": "meningioma", "pituitary": "pituitary tumour",
         "notumor": "no tumour"}


def detailed_report(results, note=""):
    """Neat report: model output nundi matrame, kotha vishayalu kalpinchadu."""
    flagged = [r for r in results if r["flagged"]]
    unsure = [r for r in results if r["uncertain"]]
    out = ["BRAIN MRI REVIEW - DRAFT REPORT",
           "",
           "1. OVERVIEW",
           f"   Slices reviewed : {len(results)}",
           f"   Flagged         : {len(flagged)}",
           f"   Not flagged     : {len(results) - len(flagged)}",
           f"   Uncertain       : {len(unsure)}",
           "",
           "2. SLICE-WISE MODEL OUTPUT"]
    for r in results:
        conf = "high" if r["confidence"] >= 0.95 else "moderate" if r["confidence"] >= 0.80 else "low"
        status = "FLAGGED" if r["flagged"] else "Not flagged"
        kind = "unclear" if r["flagged"] and r["class"] == "notumor" else LABEL[r["class"]]
        out += [f"   {r['name']} - {status}",
                f"     Suggested pattern : {kind}",
                f"     Abnormal score    : {r['abnormal_prob']:.1%}",
                f"     Model confidence  : {conf} ({r['confidence']:.1%})",
                "     Class scores      : " + ", ".join(f"{LABEL[c]} {v:.1%}" for c, v in r["probs"].items())]
    out += ["", "3. IMPRESSION (model suggestion only)"]
    if flagged:
        counts = {}
        for r in flagged:
            kind = "unclear" if r["class"] == "notumor" else LABEL[r["class"]]
            counts[kind] = counts.get(kind, 0) + 1
        top = max(flagged, key=lambda r: r["abnormal_prob"])
        out.append(f"   {len(flagged)} of {len(results)} slice(s) may be abnormal.")
        out.append("   Suggested patterns: " + ", ".join(f"{k} ({n})" for k, n in counts.items()) + ".")
        out.append(f"   Review {top['name']} first (highest abnormal score).")
    else:
        out.append("   No slice crossed the flag threshold. This does not rule out disease.")
    if note:
        out += ["", "4. AI-WRITTEN NOTE", note]
    out += ["", "REVIEW CHECKLIST",
            "   [ ] Flagged slices checked",
            "   [ ] Uncertain slices checked",
            "   [ ] Unflagged slices checked",
            "",
            "NOT ASSESSED BY THIS TOOL",
            "   Lesion size, position, spread, stroke, bleeding and other findings.",
            "",
            "This research prototype is not a diagnosis. The radiologist decides."]
    return "\n".join(out)


def summarize(results, use_llm=False):
    """(report, source) istundi. LLM fail ayithe note lekunda report."""
    if use_llm:
        try:
            return detailed_report(results, llm_summary(results, tries=1, timeout=15)), "llm"  # app lo ekkuva wait cheyakunda
        except requests.RequestException as e:
            print("Groq error:", e)
            return detailed_report(results), "template (Groq dorakaledu)"
    return detailed_report(results), "template"
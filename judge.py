"""Step 5: LLM summaries ni inko LLM tho score cheyadam (GROQ_API_KEY kavali)."""
import csv, json, random, re, sys
from pathlib import Path
from PIL import Image
from common import CLASSES, load_model, predict
from summarize import ask_llm, facts, summarize

RUBRIC = ["accurate", "complete", "no_invention", "clear", "cautious"]
JUDGE = sys.argv[1] if len(sys.argv) > 1 else "openai/gpt-oss-120b"   # vere model ivvachu


def judge(fact_text, summary):
    prompt = ("You are a strict grader. Score the SUMMARY against the FACTS from 1 (bad) to 5 (good) on: "
              "accurate, complete, no_invention (no findings beyond the facts), clear, cautious. "
              "Give no_invention 2 or lower if the summary mentions scan plane, slice order or anything not in FACTS. "
              "Reply with JSON only, using exactly those keys.\n\nFACTS:\n" + fact_text +
              "\n\nSUMMARY:\n" + summary)
    found = re.search(r"\{.*\}", ask_llm(prompt, JUDGE), re.S)
    scores = json.loads(found.group())
    return {k: int(scores[k]) for k in RUBRIC}


def main():
    model, thr = load_model()
    files = sorted(Path("data/test").glob("*/*.jpg"))
    random.seed(1)
    rows = []
    for case in range(1, 11):                     # 10 mock cases, okkoti 6 slices
        results = []
        for f in random.sample(files, 6):
            r = predict(model, Image.open(f), thr)
            r["name"] = f"slice{len(results) + 1}"   # label peru LLM ki teliyakudadu
            results.append(r)
        text, source = summarize(results, use_llm=True)
        if source != "llm":
            sys.exit("Groq pani cheyaledu. GROQ_API_KEY set chesara, internet unda chudandi.")
        try:
            s = judge(facts(results), text)
        except (AttributeError, ValueError, KeyError, TypeError):
            print("case", case, "judge reply chadavaleka skip"); continue
        rows.append({"case": case, "facts": facts(results), "summary": text, **s,
                     **{"human_" + k: "" for k in RUBRIC}})   # meeru cheti tho nimpandi
        print("case", case, s)
    if not rows:
        sys.exit("Okka score kuda raaledu.")
    with open("results/judge_scores.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=rows[0].keys())
        w.writeheader(); w.writerows(rows)
    for k in RUBRIC:
        print(k, round(sum(r[k] for r in rows) / len(rows), 2))


if __name__ == "__main__":
    main()
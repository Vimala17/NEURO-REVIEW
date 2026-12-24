"""Summaries lo flagged slices anni unnaya, kalpinchina padalu unnaya ani check."""
import csv, re

rows = list(csv.DictReader(open("results/judge_scores.csv", encoding="utf-8-sig")))
for row in rows:
    flagged = re.findall(r"- (slice\d+):", row["facts"])          # flag ayina slices
    text = row["summary"].lower()
    said = set(re.findall(r"\d+", " ".join(re.findall(r"slices?[\s\-\u2011\u202f(]*\d+(?:(?:\s*,\s*|\s*and\s*|\s*&\s*)\d+)*", text))))
    missing = [s for s in flagged if s[5:] not in said]           # summary lo lenivi
    invented = re.findall(r"\b(?:cm|mm|left lobe|right lobe|left hemisphere|right hemisphere|lobe|axial|consecutive|surgery|chemotherapy|biopsy)\b", text)
    print(f"case {row['case']}: flagged {len(flagged)}, missing {missing or 'none'}, "
          f"invented words {invented or 'none'}")
    print(row["summary"], "\n" + "-" * 60)
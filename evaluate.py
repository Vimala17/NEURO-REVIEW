"""Step 3: model chudani test data meeda results. samples folder kuda tayaru."""
import json, shutil
from pathlib import Path
from PIL import Image
from sklearn.metrics import classification_report, confusion_matrix
from common import CLASSES, load_model, predict

model, thr = load_model()
true, pred, flags, missed = [], [], [], []
done = {c: 0 for c in CLASSES}
Path("results").mkdir(exist_ok=True)
Path("samples").mkdir(exist_ok=True)
for c in CLASSES:
    for f in sorted(Path("data/test", c).glob("*.jpg")):
        r = predict(model, Image.open(f), thr)
        true.append(c); pred.append(r["class"]); flags.append(r["flagged"])
        if c != "notumor" and not r["flagged"]:
            missed.append(f.name)
        if done[c] < 3:                           # demo kosam 3 images
            shutil.copy(f, Path("samples", f.name)); done[c] += 1

tp = sum(f and t != "notumor" for f, t in zip(flags, true))       # tumor, flag chesindi
fn = sum(not f and t != "notumor" for f, t in zip(flags, true))   # tumor, miss
fp = sum(f and t == "notumor" for f, t in zip(flags, true))       # normal, tappuga flag
tn = sum(not f and t == "notumor" for f, t in zip(flags, true))   # normal, correct
m = {"test_images": len(true), "threshold": thr,
     "flag_caught": tp, "flag_missed": fn, "false_flags": fp, "correct_normal": tn,
     "sensitivity": tp / (tp + fn), "specificity": tn / (tn + fp),
     "class_accuracy": sum(a == b for a, b in zip(true, pred)) / len(true)}
report = classification_report(true, pred, labels=CLASSES, digits=3)
cm = confusion_matrix(true, pred, labels=CLASSES)
out = json.dumps(m, indent=2) + "\n\n" + report + "\nConfusion matrix (rows=true)\n" + str(CLASSES) + "\n" + str(cm)
out += "\n\nMissed tumor slices:\n" + "\n".join(missed)
Path("results/test_report.txt").write_text(out)
Path("results/metrics.json").write_text(json.dumps(m, indent=2))
print(out)

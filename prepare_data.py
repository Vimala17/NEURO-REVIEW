"""Step 1: duplicates teesesi data ni train/val/test ga split chestundi."""
import hashlib, shutil, sys
from pathlib import Path
import numpy as np
from PIL import Image
from sklearn.model_selection import train_test_split
from common import CLASSES

# dataset folder (command lo ivvachu)
src = Path(sys.argv[1] if len(sys.argv) > 1 else "Mars-Shot-X-Dataset-/Training")
if not src.is_dir():
    sys.exit(f"Dataset folder dorakaledu: {src}")

files, labels, seen = [], [], set()
for c in CLASSES:
    for f in sorted((src / c).glob("*.jpg")):
        # chinna thumbnail fingerprint: same picture ni pattukuntundi
        t = np.array(Image.open(f).convert("L").resize((32, 32)))
        key = hashlib.md5((t // 8).tobytes()).hexdigest()
        if key not in seen:
            seen.add(key)
            files.append(f)
            labels.append(c)

# 70% train, 15% val, 15% test. random_state: prathisari same split
train, rest, _, y_rest = train_test_split(files, labels, test_size=0.3, stratify=labels, random_state=42)
val, test = train_test_split(rest, test_size=0.5, stratify=y_rest, random_state=42)

shutil.rmtree("data", ignore_errors=True)         # paatha split teesey
for name, group in [("train", train), ("val", val), ("test", test)]:
    for f in group:
        out = Path("data") / name / f.parent.name
        out.mkdir(parents=True, exist_ok=True)
        shutil.copy(f, out / f.name)
    print(name, len(group))

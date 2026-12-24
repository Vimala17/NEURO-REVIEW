"""Anni files vaade common code: image tayyari, model, prediction."""
import numpy as np
import torch                      # deep learning library
from torch import nn              # neural network layers
from PIL import Image             # images open cheyadaniki

CLASSES = ["glioma", "meningioma", "notumor", "pituitary"]  # 4 classes (folder names)
SIZE = 128                                                  # anni images 128x128
MODEL_PATH = "models/brain_cnn.pt"                          # trained model file


def preprocess(img):
    """Image ni model ki ivvadaniki tayyaru chestundi."""
    a = np.array(img.convert("L"))                # grayscale (black & white)
    ys, xs = np.where(a > 15)                     # nalupu kani (brain) pixels
    if len(ys):                                   # brain unte
        a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]  # chuttu nalupu cut
    h, w = a.shape
    s = max(h, w)                                 # square size
    sq = np.zeros((s, s), dtype=np.uint8)         # nalupu square
    sq[(s - h) // 2:(s - h) // 2 + h, (s - w) // 2:(s - w) // 2 + w] = a  # madhyalo pettu
    return np.array(Image.fromarray(sq).resize((SIZE, SIZE)))  # resize


def to_tensor(arr):
    """0-255 numbers ni -1 to 1 tensor ga marustundi."""
    return (torch.from_numpy(arr).float() / 255.0 - 0.5) / 0.5


def block(i, o):
    """Convolution block: features nerchukoni, size sagam chestundi."""
    return nn.Sequential(nn.Conv2d(i, o, 3, padding=1, bias=False), nn.BatchNorm2d(o),
                         nn.ReLU(), nn.MaxPool2d(2))


class BrainCNN(nn.Module):
    def __init__(self):
        super().__init__()
        self.features = nn.Sequential(block(1, 32), block(32, 64), block(64, 128), block(128, 192))
        self.head = nn.Sequential(nn.AdaptiveAvgPool2d(1), nn.Flatten(), nn.Dropout(0.3),
                                  nn.Linear(192, len(CLASSES)))  # chivariki 4 scores

    def forward(self, x):
        return self.head(self.features(x))


def load_model(path=MODEL_PATH):
    """Save chesina model ni, flag threshold ni load chestundi."""
    ck = torch.load(path, map_location="cpu", weights_only=True)
    model = BrainCNN()
    model.load_state_dict(ck["model"])
    model.eval()                                  # prediction mode
    return model, ck["threshold"]


def predict(model, img, threshold):
    """Oka slice ki: class, probabilities, flag."""
    x = to_tensor(preprocess(img))[None, None]    # [batch, channel, h, w]
    with torch.no_grad():                         # training kadu
        p = torch.softmax(model(x), 1)[0]         # scores -> probabilities
    abnormal = 1 - p[CLASSES.index("notumor")].item()  # abnormal chance
    top = CLASSES[int(p.argmax())]
    flagged = abnormal >= threshold
    # confidence takkuva unte doctor jagrattaga chudali
    uncertain = p.max().item() < 0.80 or (flagged and top == "notumor")
    return {"class": top, "abnormal_prob": abnormal, "confidence": p.max().item(),
            "flagged": flagged, "uncertain": uncertain,
            "probs": {c: p[i].item() for i, c in enumerate(CLASSES)}}   # prathi class chance


def heatmap(model, img):
    """Grad-CAM: model ekkada chusindo red color lo chupistundi."""
    arr = preprocess(img)
    x = to_tensor(arr)[None, None]
    f = model.features(x)                         # feature maps
    f.retain_grad()
    out = model.head(f)
    model.zero_grad()
    out[0, out.argmax()].backward()               # predicted class ki gradient
    cam = torch.relu((f.grad.mean((2, 3), keepdim=True) * f).sum(1))[0].detach()
    cam = (cam / (cam.max() + 1e-8)).numpy()
    cam = np.array(Image.fromarray((cam * 255).astype(np.uint8)).resize((SIZE, SIZE))) / 255.0
    rgb = np.stack([arr] * 3, -1).astype(float)
    a = (0.5 * cam)[..., None]
    return Image.fromarray((rgb * (1 - a) + np.array([255, 0, 0]) * a).astype(np.uint8))
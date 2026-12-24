"""Run: python -m pytest -q"""
from PIL import Image
from common import load_model, predict, preprocess
from summarize import summarize


def test_blank_image_shape():
    assert preprocess(Image.new("RGB", (300, 200))).shape == (128, 128)


def test_predict_and_summary():
    model, thr = load_model()
    r = predict(model, Image.open(next(__import__("pathlib").Path("samples").glob("*.jpg"))), thr)
    assert 0 <= r["abnormal_prob"] <= 1
    r["name"] = "a.jpg"
    text, source = summarize([r])
    assert source == "template" and "not a diagnosis" in text

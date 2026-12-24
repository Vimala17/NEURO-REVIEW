"""Groq key pani chestundo ledo okka request tho check."""
import requests
from summarize import LLM, ask_llm
from judge import JUDGE

for m in [LLM, JUDGE]:
    try:
        print(m, "->", ask_llm("Reply with the single word OK.", m))
    except requests.RequestException as e:
        print(m, "-> ERROR:", e)

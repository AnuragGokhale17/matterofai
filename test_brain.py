from groq import Groq
from config import GROQ_API_KEY
from brain import USER_PROMPT_TEMPLATE, SYSTEM_PROMPT
import re, json
client = Groq(api_key=GROQ_API_KEY)
prompt = USER_PROMPT_TEMPLATE.format(trending_context="", trending_instruction="").strip()
response = client.chat.completions.create(
    model="llama-3.3-70b-versatile",
    messages=[{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": prompt}],
    temperature=0.92, max_tokens=1600
)
raw = response.choices[0].message.content
print("RAW OUTPUT:\n", raw)
match = re.search(r'\{.*\}', raw, re.DOTALL)
if match:
    print("MATCHED:\n", match.group(0))
    try:
        json.loads(match.group(0))
        print("JSON parse SUCCESS")
    except Exception as e:
        print("JSON parse FAILED:", e)

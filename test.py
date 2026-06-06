# test.py
import os
import json
import requests
from dotenv import load_dotenv   # <‑‑ new import

# Load variables from the .env file placed in the project root
load_dotenv()                     # <‑‑ this reads .env into os.environ

token = os.getenv("INSTAGRAM_ACCESS_TOKEN")
account_id = os.getenv("INSTAGRAM_ACCOUNT_ID")

# Simple sanity check – fail early with a clear message
if not token:
    raise RuntimeError("INSTAGRAM_ACCESS_TOKEN is missing – check your .env")
if not account_id:
    raise RuntimeError("INSTAGRAM_ACCOUNT_ID is missing – check your .env")

url = f"https://graph.facebook.com/v17.0/{account_id}"
params = {"fields": "id,username", "access_token": token}
resp = requests.get(url, params=params).json()
print(json.dumps(resp, indent=2))


# import os
# import requests
# import time

API_KEY = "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"

# BASE_URL = "https://integrate.api.nvidia.com/v1"

# headers = {
#     "Authorization": f"Bearer {API_KEY}"
# }

# # TEST 1: Check API authentication and model catalog
# print("\n========== TEST 1: MODELS ==========")

# try:
#     start = time.time()

#     response = requests.get(
#         f"{BASE_URL}/models",
#         headers=headers,
#         timeout=20
#     )

#     print("Status:", response.status_code)
#     print("Time:", round(time.time() - start, 2), "seconds")
#     print("Response:", response.text[:1000])

# except Exception as e:
#     print("Models API Error:", repr(e))


# # TEST 2: Check actual inference
# print("\n========== TEST 2: CHAT COMPLETION ==========")

# payload = {
#     "model": "nvidia/nemotron-3.5-bolt-e4b",
#     "messages": [
#         {
#             "role": "user",
#             "content": "Reply with only: Hello"
#         }
#     ],
#     "max_tokens": 30,
#     "temperature": 0,
#     "stream": False
# }

# try:
#     start = time.time()

#     response = requests.post(
#         f"{BASE_URL}/chat/completions",
#         headers=headers,
#         json=payload,
#         timeout=(15, 90)
#     )

#     print("Status:", response.status_code)
#     print("Time:", round(time.time() - start, 2), "seconds")
#     print("Response:", response.text[:2000])

# except Exception as e:
#     print("Inference API Error:", repr(e))


# import os
# import requests

# url = "https://integrate.api.nvidia.com/v1/chat/completions"

# headers = {
#     "Authorization": f"Bearer {API_KEY}",
#     "Content-Type": "application/json",
# }

# payload = {
#     "model": "google/gemma-3-12b-it",
#     "messages": [
#         {
#             "role": "user",
#             "content": "Write a professional job application email for Junior LLM Developer at Aster Labs, Noida. Skills: Python, RAG and ChromaDB. Address it to hrtestemail123@gmail.com."
#         }
#     ],
#     "max_tokens": 500,
#     "temperature": 0.3,
#     "stream": False
# }

# response = requests.post(
#     url,
#     headers=headers,
#     json=payload,
#     timeout=(15, 90)
# )

# print("Status:", response.status_code)
# print(response.text)

# import os, requests

# for model in ["nvidia/nemotron-3.5-bolt-e4b",
#               "stg/nvidia/nemotron-3.5-bolt-e4b",
#               "nvidia/nemotron-3-super-120b-a12b"]:
#     try:
#         r = requests.post(
#             "https://integrate.api.nvidia.com/v1/chat/completions",
#             headers={"Authorization": f"Bearer {API_KEY}"},
#             json={"model": model, "max_tokens": 20,
#                   "messages": [{"role": "user", "content": "Say hi"}]},
#             timeout=(10, 90))
#         print(model, r.status_code, r.text[:200])
#     except requests.RequestException as e:
#         print(model, type(e).__name__)

# import os, requests

# base = "https://integrate.api.nvidia.com/v1"
# auth = {"Authorization": f"Bearer {API_KEY}"}
# models = requests.get(f"{base}/models", headers=auth, timeout=20).json()["data"]
# skip = ("embed", "rerank", "guard", "safety", "detector", "pii", "parse", "clip")

# for m in (m["id"] for m in models):
#     if any(word in m.lower() for word in skip):
#         continue
#     try:
#         r = requests.post(f"{base}/chat/completions", headers=auth, timeout=(10, 30),
#             json={"model": m, "max_tokens": 20,
#                   "messages": [{"role": "user", "content": "Say hi"}]})
#         print(m, r.status_code, flush=True)
#         if r.status_code == 200: print("WORKS:", m); break
#         if r.status_code == 429: print("Rate limited, wait and retry"); break
#     except requests.RequestException as e:
#         print(m, type(e).__name__, flush=True)

import os
from langchain_nvidia_ai_endpoints import ChatNVIDIA

client = ChatNVIDIA(
    model="nvidia/nemotron-3-nano-omni-30b-a3b-reasoning",
    api_key=API_KEY,
    temperature=0.3,
    max_completion_tokens=2048,
    timeout=120,
)

prompt = """Write a concise, professional job application email.
Role: Junior LLM Developer
Company: Aster Labs, Noida (Hybrid)
Skills: Python, RAG, ChromaDB
Applicant: Adarsh Bhagat, AI/ML Engineer
Do not invent projects, employers or years of experience.
End by requesting an interview. Output only the subject and body."""

response = client.invoke(prompt)
print(response.content)
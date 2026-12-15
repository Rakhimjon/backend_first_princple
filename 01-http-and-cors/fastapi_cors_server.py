"""
Topic 01: Production FastAPI Equivalent with CORS Middleware

Compare this with `raw_http_server.py`:
FastAPI's `CORSMiddleware` performs the exact same checks under the hood:
1. Intercepts incoming requests.
2. If method == "OPTIONS" and headers contain "Origin", it responds with preflight headers.
3. For regular requests, it attaches "Access-Control-Allow-Origin" to the response headers.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="Backend First Principles - Topic 01")

# Configure CORS Middleware
# TANQIDIY: ["*"] + allow_credentials=True birga ISHLAMAYDI.
# Brauzer: "Credential is not supported if CORS header is '*'" deb bloklaydi.
# Starlette ham ogohlantiradi. Productionda origin aniq yoziladi.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://myapp.com"],  # prod: aniq domain ro'yxati
    allow_credentials=True,         # cookie/auth bo'lsa True, bo'lmasa False
    allow_methods=["GET", "POST"],  # ["*"] emas, keraklisi
    allow_headers=["Content-Type", "Authorization"],  # ["*"] emas
)


@app.get("/api/data")
def get_data():
    return {
        "message": "Hello from FastAPI!",
        "architecture": "FastAPI on top of Starlette ASGI with CORSMiddleware",
    }


if __name__ == "__main__":
    import uvicorn
    # Runs on port 8000
    uvicorn.run("fastapi_cors_server:app", host="127.0.0.1", port=8000, reload=True)

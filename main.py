import os
import secrets
import tempfile
from pathlib import Path
from typing import Literal

import edge_tts
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field
from starlette.background import BackgroundTask


APP_NAME = "ARFAN TTS API"
API_KEY = os.getenv("API_KEY", "").strip()
MAX_TEXT_LENGTH = int(os.getenv("MAX_TEXT_LENGTH", "3000"))

app = FastAPI(
    title=APP_NAME,
    description="Text-to-speech API powered by Microsoft Edge TTS.",
    version="1.0.1",
)

origins = [x.strip() for x in os.getenv("CORS_ORIGINS", "*").split(",") if x.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if origins == ["*"] else origins,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type"],
)

# This registers HTTP Bearer authentication in OpenAPI.
# Swagger UI will show one Authorize button at the top of the page.
bearer_scheme = HTTPBearer(
    scheme_name="BearerAuth",
    description="Paste your API key only. Swagger adds the 'Bearer' prefix automatically.",
    auto_error=False,
)

class SpeechRequest(BaseModel):
    text: str = Field(min_length=1)
    voice: str = "fa-IR-DilaraNeural"
    rate: str = "+0%"
    volume: str = "+0%"
    pitch: str = "+0Hz"
    format: Literal["mp3"] = "mp3"

async def require_api_key(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
):
    if not API_KEY:
        raise HTTPException(status_code=503, detail="API_KEY is not configured on the server.")
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=401, detail="Missing Bearer token.")
    if not secrets.compare_digest(credentials.credentials, API_KEY):
        raise HTTPException(status_code=401, detail="Invalid API key.")
    return credentials.credentials

@app.get("/")
async def root():
    return {"service": APP_NAME, "status": "online", "docs": "/docs"}

@app.get("/health")
async def health():
    return {"status": "ok"}

@app.get("/v1/voices", dependencies=[Depends(require_api_key)])
async def voices():
    try:
        items = await edge_tts.list_voices()
        return [
            {
                "name": item["ShortName"],
                "gender": item["Gender"],
                "locale": item["Locale"],
                "friendly_name": item.get("FriendlyName", ""),
            }
            for item in items
        ]
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Could not load voices: {type(exc).__name__}") from exc

@app.post("/v1/audio/speech", dependencies=[Depends(require_api_key)])
async def create_speech(payload: SpeechRequest):
    text = payload.text.strip()
    if not text:
        raise HTTPException(status_code=422, detail="Text cannot be empty.")
    if len(text) > MAX_TEXT_LENGTH:
        raise HTTPException(
            status_code=413,
            detail=f"Text is too long. Maximum length is {MAX_TEXT_LENGTH} characters.",
        )

    for field_name, value in (("rate", payload.rate), ("volume", payload.volume)):
        if not value.endswith("%") or len(value) > 6:
            raise HTTPException(status_code=422, detail=f"Invalid {field_name} value.")
    if not payload.pitch.endswith("Hz") or len(payload.pitch) > 8:
        raise HTTPException(status_code=422, detail="Invalid pitch value.")

    temp = tempfile.NamedTemporaryFile(prefix="arfan-tts-", suffix=".mp3", delete=False)
    temp_path = Path(temp.name)
    temp.close()

    try:
        communicator = edge_tts.Communicate(
            text,
            payload.voice,
            rate=payload.rate,
            volume=payload.volume,
            pitch=payload.pitch,
        )
        await communicator.save(str(temp_path))
        if not temp_path.exists() or temp_path.stat().st_size == 0:
            raise RuntimeError("The TTS provider returned an empty audio file.")
        return FileResponse(
            path=temp_path,
            media_type="audio/mpeg",
            filename="speech.mp3",
            background=BackgroundTask(lambda: temp_path.unlink(missing_ok=True)),
            headers={"Cache-Control": "no-store"},
        )
    except Exception as exc:
        temp_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=502,
            detail=f"TTS provider error: {type(exc).__name__}",
        ) from exc

"""Whisper Large v3 via DeepInfra — source-interview transcription.

Per the PDF spec for project_23, this needs to handle whisper-level audio
and background noise from clandestine source-interview settings. The
diarisation here is best-effort (alternating speakers) — production should
plug pyannote.audio in front of the same persistence layer.
"""
from __future__ import annotations

import os
from typing import Any, Dict, List, Optional

import openai

from app.config import get_settings


class WhisperService:
    def __init__(self) -> None:
        settings = get_settings()
        env_mock = os.environ.get("MOCK_WHISPER", "").lower() in {"1", "true", "yes"}
        self.mock_mode = env_mock or bool(getattr(settings, "MOCK_WHISPER", False))

        if self.mock_mode:
            self.client: Optional[openai.AsyncOpenAI] = None
            self.model = "mock-whisper"
            self.provider = "mock"
        elif getattr(settings, "DEEPINFRA_API_KEY", ""):
            self.client = openai.AsyncOpenAI(
                api_key=settings.DEEPINFRA_API_KEY,
                base_url=getattr(settings, "DEEPINFRA_BASE_URL", "https://api.deepinfra.com/v1/openai"),
            )
            self.model = settings.WHISPER_MODEL or "openai/whisper-large-v3"
            self.provider = "deepinfra"
        elif getattr(settings, "OPENAI_API_KEY", ""):
            self.client = openai.AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
            self.model = settings.WHISPER_MODEL or "whisper-1"
            self.provider = "openai"
        else:
            self.client = None
            self.model = "mock-whisper"
            self.provider = "mock"
            self.mock_mode = True

    async def transcribe_with_diarization(self, audio_file_path: str) -> Dict[str, Any]:
        if self.mock_mode or self.client is None:
            return _mock_interview()
        try:
            with open(audio_file_path, "rb") as f:
                resp = await self.client.audio.transcriptions.create(
                    model=self.model,
                    file=f,
                    language="en",
                    temperature=0.0,
                )
        except FileNotFoundError:
            return {"error": f"Audio file not found: {audio_file_path}"}
        except Exception as e:
            return {"error": f"Transcription failed ({self.provider}): {e}"}
        text = getattr(resp, "text", "") or ""
        return {
            "transcript": text,
            "segments": _alternating_diarize(text),
            "speaker_count": 2,
            "status": "completed",
            "provider": self.provider,
            "model": self.model,
        }


def _alternating_diarize(text: str) -> List[dict]:
    parts = [p.strip() for p in text.replace("?", ".").replace("!", ".").split(".") if p.strip()]
    return [
        {
            "speaker": "source" if i % 2 == 0 else "journalist",
            "text": p + ".",
            "order": i,
        }
        for i, p in enumerate(parts)
    ]


def _mock_interview() -> Dict[str, Any]:
    """Domain-flavoured canned transcript — clandestine source interview."""
    transcript = (
        "I can confirm what you've been hearing. The wire transfers went through the "
        "Cayman entity in late March, but the paperwork was backdated by six months. "
        "Did you bring the document I asked for? "
        "Yes, here's the schedule of payments. The signatures match the ones in the leak. "
        "Good. Don't quote me directly — keep me as a senior official."
    )
    return {
        "transcript": transcript,
        "segments": _alternating_diarize(transcript),
        "speaker_count": 2,
        "status": "completed",
        "provider": "mock",
        "model": "mock-whisper",
    }

"""Speech port: ASR, translation (NMT) and TTS. Bhashini (ULCA pipeline API) is the real
provider; the mock lets the IVR run end to end in Kannada and English without keys.

IMPORTANT: numbers are always confirmed on the keypad. ASR output is a hint for
the dialogue, never a committed value (see voice/flow.py).
"""

from __future__ import annotations

import base64
from dataclasses import dataclass, field
from typing import Protocol

import httpx

from adapters.http import request


@dataclass(frozen=True)
class Transcript:
    text: str
    confidence: float  # 0..1; below the threshold the IVR switches to keypad entry
    language: str


class SpeechPort(Protocol):
    def asr(self, audio: bytes, language: str) -> Transcript: ...
    def tts(self, text: str, language: str) -> bytes: ...
    def translate(self, text: str, source: str, target: str) -> str: ...


@dataclass
class MockSpeech:
    """Deterministic: 'audio' bytes are UTF-8 text with an optional '|<confidence>' suffix."""

    down: bool = False  # chaos hook
    calls: list[str] = field(default_factory=list)

    def asr(self, audio: bytes, language: str) -> Transcript:
        self.calls.append("asr")
        if self.down:
            raise ConnectionError("mock ASR unavailable")
        text, _, conf = audio.decode("utf-8", "replace").partition("|")
        return Transcript(text.strip(), float(conf) if conf else 0.95, language)

    def tts(self, text: str, language: str) -> bytes:
        self.calls.append("tts")
        if self.down:
            raise ConnectionError("mock TTS unavailable")
        return f"[{language}] {text}".encode()

    def translate(self, text: str, source: str, target: str) -> str:
        self.calls.append("nmt")
        return text if source == target else f"[{source}->{target}] {text}"


class BhashiniSpeech:
    """ULCA pipeline: one config call returns the inference endpoint and per-task service ids,
    then compute calls run ASR / NMT / TTS. Endpoint shapes follow Bhashini's public docs;
    field accuracy for Kannada on 2G audio is NOT validated (docs/LIMITS.md)."""

    CONFIG_URL = "https://meity-auth.ulcacontrib.org/ulca/apis/v0/model/getModelsPipeline"

    def __init__(self, user_id: str, api_key: str, pipeline_id: str = "64392f96daac500b55c543cd",
                 client: httpx.Client | None = None):
        self.user_id, self.api_key, self.pipeline_id, self.client = user_id, api_key, pipeline_id, client
        self._cfg: dict[tuple[str, str], tuple[str, str, str]] = {}

    def _config(self, task: str, src: str, tgt: str | None = None) -> tuple[str, str, str]:
        k = (task, f"{src}-{tgt}")
        if k not in self._cfg:
            lang = {"sourceLanguage": src, **({"targetLanguage": tgt} if tgt else {})}
            r = request("bhashini", "POST", self.CONFIG_URL, client=self.client,
                        headers={"userID": self.user_id, "ulcaApiKey": self.api_key},
                        json={"pipelineTasks": [{"taskType": task, "config": {"language": lang}}],
                              "pipelineRequestConfig": {"pipelineId": self.pipeline_id}})
            j = r.json()
            ep = j["pipelineInferenceAPIEndPoint"]
            sid = j["pipelineResponseConfig"][0]["config"][0]["serviceId"]
            self._cfg[k] = (ep["callbackUrl"], ep["inferenceApiKey"]["value"], sid)
        return self._cfg[k]

    def _compute(self, task: str, src: str, tgt: str | None, payload: dict) -> dict:
        url, key, sid = self._config(task, src, tgt)
        lang = {"sourceLanguage": src, **({"targetLanguage": tgt} if tgt else {})}
        r = request("bhashini", "POST", url, client=self.client, headers={"Authorization": key},
                    json={"pipelineTasks": [{"taskType": task, "config": {"language": lang, "serviceId": sid}}],
                          "inputData": payload})
        return r.json()["pipelineResponse"][0]

    def asr(self, audio: bytes, language: str) -> Transcript:
        out = self._compute("asr", language, None, {"audio": [{"audioContent": base64.b64encode(audio).decode()}]})
        text = out["output"][0]["source"]
        # Bhashini does not return a calibrated confidence for every model; treat absent as low.
        conf = float(out["output"][0].get("confidence", 0.5))
        return Transcript(text, conf, language)

    def tts(self, text: str, language: str) -> bytes:
        out = self._compute("tts", language, None, {"input": [{"source": text}]})
        return base64.b64decode(out["audio"][0]["audioContent"])

    def translate(self, text: str, source: str, target: str) -> str:
        out = self._compute("translation", source, target, {"input": [{"source": text}]})
        return out["output"][0]["target"]

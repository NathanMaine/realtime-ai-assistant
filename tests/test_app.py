"""Tests for app.py. Speech models, diarization and TTS are faked; the LLM is a local stub server.

Run from the repository root: pytest tests
"""
import base64
import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import MagicMock, create_autospec

import pytest

ROOT = Path(__file__).resolve().parent.parent
os.chdir(ROOT)  # app.py mounts ./static relative to the working directory
sys.path.insert(0, str(ROOT))

import app  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from pyannote.audio import Pipeline  # noqa: E402
from pyannote.audio.pipelines.speaker_diarization import DiarizeOutput  # noqa: E402
from pyannote.core import Annotation, Segment  # noqa: E402

NOTES = {"summary": "Ship on Friday.", "actions": [{"task": "Ship", "assignee": "Sam", "due": "Friday"}]}
PCM = b"\x10\x00" * 16000  # one second of 16 kHz 16-bit mono


class StubLLM(BaseHTTPRequestHandler):
    reply = json.dumps(NOTES)
    status = 200
    reject_json_mode = False
    seen = []

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        StubLLM.seen.append((self.path, self.headers.get("Authorization"), body))
        payload = json.dumps({"choices": [{"message": {"content": StubLLM.reply}}]}).encode()
        rejected = StubLLM.reject_json_mode and "response_format" in body
        self.send_response(400 if rejected else StubLLM.status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, *args):
        pass


@pytest.fixture
def llm(monkeypatch):
    server = ThreadingHTTPServer(("127.0.0.1", 0), StubLLM)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    StubLLM.reply, StubLLM.status, StubLLM.seen = json.dumps(NOTES), 200, []
    StubLLM.reject_json_mode = False
    monkeypatch.setattr(app, "LLM_BASE_URL", f"http://127.0.0.1:{server.server_port}/v1", raising=False)
    monkeypatch.setattr(app, "LLM_API_KEY", None, raising=False)
    yield StubLLM
    server.shutdown()
    server.server_close()


@pytest.fixture(autouse=True)
def fake_models(monkeypatch):
    model = MagicMock()
    model.transcribe.return_value = {
        "text": " we ship on friday",
        "segments": [{"start": 0.0, "end": 0.9, "text": " we ship on friday"}],
    }
    monkeypatch.setattr(app, "get_whisper_model", lambda: model)
    monkeypatch.setattr(app, "get_tts_engine", MagicMock())
    monkeypatch.setattr(app, "process_vad_frame", lambda frame: True)
    monkeypatch.setattr(app, "HF_TOKEN", None)
    monkeypatch.setattr(app, "diarization_pipeline", None)


def run_meeting():
    """Send one second of audio over the WebSocket and return every reply up to recording_stopped."""
    with TestClient(app.app).websocket_connect("/ws") as ws:
        ws.send_text("start_recording")
        assert ws.receive_json() == {"status": "recording_started"}
        ws.send_text("audio:" + base64.b64encode(PCM).decode())
        ws.send_text("stop_recording")
        replies = []
        while True:
            replies.append(ws.receive_json())
            if replies[-1] == {"status": "recording_stopped"}:
                return replies[:-1]


def test_meeting_is_summarized_by_the_local_server(llm):
    replies = run_meeting()
    assert replies == [{"transcription": "we ship on friday", **NOTES}]
    path, auth, body = llm.seen[0]
    assert path == "/v1/chat/completions"
    assert auth is None
    assert body["model"] == app.LLM_MODEL
    assert "we ship on friday" in body["messages"][0]["content"]


def test_defaults_point_at_a_local_server():
    env = {k: v for k, v in os.environ.items() if not k.startswith("LLM_")}
    env["XAI_API_KEY"] = "dummy"  # a leftover cloud key must not change the destination
    code = "import app; print(app.LLM_BASE_URL, app.LLM_MODEL, app.LLM_API_KEY)"
    import subprocess

    out = subprocess.run([sys.executable, "-c", code], env=env, cwd=ROOT, capture_output=True, text=True, timeout=120)
    assert out.stdout.strip().splitlines()[-1] == "http://localhost:11434/v1 llama3.1:8b None"


def test_unreachable_server_is_reported_not_faked(monkeypatch):
    monkeypatch.setattr(app, "LLM_BASE_URL", "http://127.0.0.1:1/v1", raising=False)
    [reply] = run_meeting()
    assert "http://127.0.0.1:1/v1" in reply["error"] and "LLM_BASE_URL" in reply["error"]
    assert reply["transcription"] == "we ship on friday"
    assert "summary" not in reply and "actions" not in reply


def test_http_error_names_the_url_and_model(llm):
    llm.status = 404
    [reply] = run_meeting()
    assert "404" in reply["error"] and app.LLM_BASE_URL in reply["error"] and "LLM_MODEL" in reply["error"]


def test_legacy_chunk_message_reports_errors_too(monkeypatch):
    monkeypatch.setattr(app, "LLM_BASE_URL", "http://127.0.0.1:1/v1", raising=False)
    with TestClient(app.app).websocket_connect("/ws") as ws:
        ws.send_text("chunk:" + base64.b64encode(app.create_wav_from_pcm(PCM)).decode())
        assert "LLM_BASE_URL" in ws.receive_json()["error"]


@pytest.mark.parametrize("reply", [
    "Here are the notes:\n```json\n" + json.dumps(NOTES) + "\n```",
    json.dumps(NOTES),
])
def test_json_is_read_from_a_chatty_reply(llm, reply):
    llm.reply = reply
    assert run_meeting()[0]["actions"] == NOTES["actions"]


def test_missing_action_fields_become_empty_strings(llm):
    llm.reply = json.dumps({"summary": "s", "actions": [{"task": "t", "due": None}, "junk"]})
    assert run_meeting()[0]["actions"] == [{"task": "t", "assignee": "", "due": ""}]


@pytest.mark.parametrize("reply", ["no json here", "{broken", json.dumps({"actions": []}), json.dumps([1])])
def test_unusable_reply_is_an_error(llm, reply):
    llm.reply = reply
    [result] = run_meeting()
    assert "expected JSON" in result["error"] and "summary" not in result


def test_diarization_uses_the_pyannote_4_api(llm, monkeypatch):
    turns = Annotation()
    turns[Segment(0.0, 1.0)] = "SPEAKER_00"
    pipeline = MagicMock(return_value=DiarizeOutput(speaker_diarization=turns, exclusive_speaker_diarization=turns))
    # autospec of the installed signature: an unknown keyword such as use_auth_token raises
    loader = create_autospec(Pipeline.from_pretrained, return_value=pipeline)
    monkeypatch.setattr(app.Pipeline, "from_pretrained", loader)
    monkeypatch.setattr(app, "HF_TOKEN", "dummy")

    assert run_meeting()[0]["transcription"] == "SPEAKER_00: we ship on friday"
    assert loader.call_args.kwargs == {"token": "dummy"}


def test_no_recording_is_left_on_disk(llm, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)  # recordings are written relative to the working directory
    run_meeting()
    assert list(tmp_path.rglob("*")) == []


def test_json_mode_is_requested(llm):
    run_meeting()
    assert llm.seen[0][2]["response_format"] == {"type": "json_object"}


def test_server_without_json_mode_still_answers(llm):
    llm.reject_json_mode = True
    assert run_meeting() == [{"transcription": "we ship on friday", **NOTES}]
    assert ["response_format" in body for _, _, body in llm.seen] == [True, False]


def test_audio_and_speech_are_not_logged(llm, capsys):
    run_meeting()
    log = capsys.readouterr().out
    assert base64.b64encode(PCM).decode()[:40] not in log
    assert PCM[:20].hex() not in log
    assert "we ship on friday" not in log


def test_pyannote_usage_reporting_is_off_by_default():
    from pyannote.audio.telemetry.metrics import is_metrics_enabled

    assert not is_metrics_enabled()

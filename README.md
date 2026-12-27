# Real-Time AI Meeting Assistant

<!-- current-status:start -->
## Current status

Last update applied: 2026-12-27.

**Changed in this update**

- Runs on pyannote.audio 4, with its usage reporting off.
- Summaries come from your own OpenAI-compatible server, replacing the xAI API (and the placeholder reply used without a key).
- No debug recordings are kept, and audio and transcripts are no longer logged.
- Corrected the setup and security notes, and updated `.gitignore`.

**Checked**

- Python 3.12 on macOS (Apple silicon): a clean install and 18 tests pass.
- With Llama 3.1 8B Instruct (Q4_K_M) on Ollama, 10 of 10 summary requests returned usable notes.

**Known issues**

- pyannote.audio 4 needs torch 2.8 or newer, which has no builds for Intel Macs.
- The server listens on all network interfaces with no login or origin check. Run it only on a network you trust.

**Not checked**

- A real microphone, the real speaker model, LM Studio and vLLM.
<!-- current-status:end -->

## Overview
This is a FastAPI-based application with WebSocket support that transcribes live audio from your microphone, summarizes meeting content, and extracts action items using a local AI model.

# Real-Time AI Meeting Assistant

## Overview
This is a FastAPI-based application with WebSocket support that provides continuous voice activity detection (VAD), real-time audio transcription, intelligent summarization, and action item extraction using a local AI model.

## Description
The Real-Time AI Meeting Assistant is an advanced FastAPI-based application designed to revolutionize meeting productivity through continuous audio monitoring, intelligent speech detection, and real-time AI processing. Powered by OpenAI Whisper for speech-to-text, WebRTC VAD for voice activity detection, and a local OpenAI-compatible AI server (Ollama by default) for natural language processing, this tool offers seamless real-time collaboration assistance.

### Key Features

**🎤 Continuous Audio Monitoring**: Advanced Voice Activity Detection (VAD) with automatic speech/silence detection for uninterrupted recording
**📝 Real-Time Transcription**: Live speech-to-text conversion using OpenAI Whisper with optimized performance
**🧠 Intelligent Summarization**: AI-powered meeting summaries from your local AI model
**📋 Action Item Extraction**: Automatic identification and organization of tasks, assignees, and deadlines
**🔊 Audio Feedback**: Text-to-speech summaries for accessibility and hands-free operation
**🌐 Modern Web Interface**: Responsive UI with real-time WebSocket communication
**🎯 Speaker Diarization**: Optional speaker identification using pyannote.audio (requires Hugging Face token)

### Technical Highlights
- **Platform**: Ubuntu 24.04.3 LTS with Python 3.12+
- **Hardware**: Optimized for high-performance systems (Lenovo ThinkPad P16 Gen 2 with NVIDIA RTX 5000)
- **Audio Processing**: WebRTC VAD with configurable sensitivity, 16kHz PCM audio processing
- **Real-Time Communication**: WebSocket-based bidirectional communication
- **AI Stack**: OpenAI Whisper, a local LLM, pyannote.audio for diarization
- **Performance**: GPU acceleration support with torch, modular architecture with resource caching

## Features
- **Continuous Recording**: Voice Activity Detection automatically starts/stops recording based on speech detection
- **Real-Time Processing**: Live audio transcription with immediate feedback
- **Smart Segmentation**: Intelligent audio segmentation based on silence detection (configurable 1.5s threshold)
- **Multi-Format Support**: Handles WebM, WAV, and raw PCM audio formats
- **Error Handling**: Comprehensive error handling with fallback mechanisms
- **Privacy**: Recordings are deleted after transcription; audio and transcripts are not written to the log
- **Cross-Browser Compatibility**: Works with modern browsers supporting Web Audio API and MediaRecorder

## Installation
1. Clone the repository: `git clone https://github.com/dentity007/realtime-ai-assistant.git`
2. Navigate: `cd realtime-ai-assistant`
3. Create virtual environment: `python3 -m venv .venv`
4. Activate: `source .venv/bin/activate`
5. Install dependencies: `pip install -r requirements.txt`
6. Start your AI server (see [Use your own local AI](#use-your-own-local-ai))

## Configuration
Create a `.env` file in the project root:
```bash
# Local AI server (these are the defaults)
LLM_BASE_URL=http://localhost:11434/v1
LLM_MODEL=llama3.1:8b

# Optional: Hugging Face Token for speaker diarization
HF_TOKEN=your-huggingface-token-here
```

## Use your own local AI
Summaries and action items come from an OpenAI-compatible server that you run. The default is Ollama on the same machine (`http://localhost:11434/v1`, model `llama3.1:8b`), so transcripts are not sent to any cloud service.

```bash
ollama pull llama3.1:8b   # one time
cp .env.example .env      # only needed to change the defaults
```

| Server | `LLM_BASE_URL` | `LLM_MODEL` |
|--------|----------------|-------------|
| Ollama | `http://localhost:11434/v1` | a tag from `ollama list` |
| LM Studio | `http://localhost:1234/v1` | the model identifier it shows |
| vLLM | `http://localhost:8000/v1` | the model name it was started with |

vLLM uses port 8000 by default, which this app also uses. Start one of them on another port.

**AI server on another machine:** set `LLM_BASE_URL=http://<ai-server-ip>:11434/v1`. Ollama only listens to its own machine unless it is started with `OLLAMA_HOST=0.0.0.0`. LM Studio has a matching "Serve on Local Network" switch. These servers have no authentication by default, so expose them on trusted networks only.

The browser never contacts the AI server (the Python server does), so no CORS or `OLLAMA_ORIGINS` setting is needed. `LLM_API_KEY` is only needed if your server asks for a key.

A hosted OpenAI-compatible service is used only if you set it explicitly, for example `LLM_BASE_URL=https://api.x.ai/v1`, `LLM_API_KEY=<your key>` and `LLM_MODEL=grok-3`. That sends your transcripts off your network. `XAI_API_KEY` on its own is no longer read.

The Whisper speech model (and the optional pyannote speaker model) is downloaded once from the internet on first use; transcription then runs on your machine.

## Usage
1. **Start the server**: `python app.py`
2. **Open browser**: Navigate to `http://localhost:8000`
3. **Test microphone**: Click "Test Microphone" to verify audio access
4. **Start recording**: Click "Start Continuous Recording"
5. **Speak naturally**: The system automatically detects speech and processes audio segments
6. **View results**: Transcriptions, summaries, and action items appear in real-time

## VAD Configuration
The Voice Activity Detection can be tuned via constants in `app.py`:
- `VAD_AGGRESSIVENESS`: Sensitivity level (0-3, default: 1)
- `SILENCE_THRESHOLD`: Frames of silence before processing (default: 50 = 1.5s)
- `FRAME_DURATION`: Audio frame size in ms (default: 30ms)

## Recent Updates
- ✅ Implemented advanced Voice Activity Detection (VAD) for continuous recording
- ✅ Added real-time WebSocket communication for live audio processing
- ✅ Enhanced audio processing with proper speech buffer management
- ✅ Improved frontend with Web Audio API integration
- ✅ Added comprehensive debugging and error handling
- ✅ Optimized performance with GPU acceleration support
- ✅ Fixed audio format handling and conversion issues

## API Endpoints
- `GET /`: Main web interface
- `WebSocket /ws`: Real-time audio processing endpoint
- Static files served from `/static/`

## Troubleshooting
- **Microphone Issues**: Ensure browser permissions and check audio devices
- **VAD Problems**: Adjust `VAD_AGGRESSIVENESS` (lower = more sensitive)
- **Transcription Errors**: Check audio quality and Whisper model loading
- **WebSocket Issues**: Verify server is running on correct port (8000)

## Contributing
1. Fork the repository
2. Create a feature branch: `git checkout -b feature/your-feature`
3. Make changes and test thoroughly
4. Submit a pull request with detailed description

## License
MIT License - See LICENSE file for details

## Documentation

For detailed information about the project, see the following documentation files:

- **[Setup Guide](docs/Setup%20Guide%20for%20Real%20Time.md)**: Complete installation and setup instructions
- **[Architecture](docs/architecture.md)**: System architecture and technical details
- **[API Documentation](docs/api.md)**: WebSocket API reference and message formats
- **[Configuration Guide](CONFIG.md)**: All configurable parameters and settings
- **[Changelog](CHANGELOG.md)**: Version history and feature updates
- **[Troubleshooting](TROUBLESHOOTING.md)**: Common issues and solutions

## Quick Configuration

Create a `.env` file in the project root:
```bash
# Local AI server (these are the defaults)
LLM_BASE_URL=http://localhost:11434/v1
LLM_MODEL=llama3.1:8b

# Optional: Hugging Face Token for speaker diarization
HF_TOKEN=your-huggingface-token-here
```

## Future Enhancements
- Multi-speaker support with improved diarization
- Meeting recording with timestamp indexing
- Integration with calendar applications
- Mobile app companion
- Advanced noise reduction and echo cancellation
Key Features

Live Audio Transcription: Captures and transcribes 5-second audio clips from your microphone using the Whisper model, optimized for GPU acceleration on compatible hardware.
Intelligent Summarization: Uses a local AI model to distill meeting discussions into concise summaries, enhancing comprehension and retention.
Action Item Extraction: Automatically identifies and organizes tasks, assignees, and due dates, presented in an interactive table for easy tracking.
Text-to-Speech Feedback: Provides audible summaries via pyttsx3, ensuring accessibility and hands-free operation.
User-Friendly Interface: Built with FastAPI and WebSockets, offering a responsive web-based UI accessible at http://localhost:8000.

Technical Highlights
Developed on Ubuntu 24.04.3 LTS, the application harnesses a robust tech stack including the browser for audio capture, pandas for data management, and torch for GPU support. It’s designed to run efficiently on high-performance systems like the Lenovo ThinkPad P16 Gen 2, utilizing its NVIDIA RTX 5000 for accelerated processing. The code is modular, with cached resources to optimize performance, and includes comprehensive error handling for a reliable user experience.
Getting Started
Clone the repository, set up your environment with the provided requirements.txt, and start a local AI server such as Ollama to begin. The app is ready for local deployment, with detailed setup instructions in docs/Setup Guide for Real Time.md. Whether for personal use or team collaboration, this assistant adapts to your meeting needs, making it a versatile tool for the modern workplace.
Future Potential
Planned enhancements include live audio streaming for continuous transcription, multi-user support, and advanced features like improved speaker identification. Contributions are welcome to expand its capabilities and reach.

## Features
- Records 5-second audio clips from your microphone via web interface.
- Transcribes audio using the Whisper model.
- Performs speaker diarization to distinguish between speakers (requires Hugging Face token).
- Queries your local AI server for summaries and action items.
- Provides text-to-speech feedback.
- Real-time communication via WebSockets.

## Installation
1. Clone the repository: `git clone https://github.com/yourusername/realtime-ai-assistant.git`
2. Navigate: `cd realtime-ai-assistant`
3. Create venv: `python3 -m venv venv`
4. Activate: `source venv/bin/activate`
5. Install: `pip install -r requirements.txt`
6. Optionally create `.env` from `.env.example` (AI server, and `HF_TOKEN` for speaker diarization).

## Usage
- Run: `python app.py` or `uvicorn app:app --reload`
- Open browser to http://localhost:8000
- Click "Record & Analyze" to record and see results.

## Recent Updates
- Converted from Streamlit to FastAPI with WebSocket support.
- Added web-based UI with real-time audio recording.
- Enhanced real-time communication.

## Contributing
- Fork and create a feature branch.
- Commit and open a pull request.

## License
[MIT] - Consult legal.

## Additional Setup
See [docs/setup.md](docs/setup.md).

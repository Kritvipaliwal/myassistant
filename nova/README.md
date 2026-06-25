# NOVA AI - Personal AI Companion & Assistant

NOVA AI is a complete personal AI companion and Siri-like desktop assistant built using Python 3.12+ and CustomTkinter. NOVA AI is designed to assist you with studies, coding, everyday productivity, desktop automation, and companion conversation using a modular AI brain layer and long-term SQLite-backed memory.

---

## Features

1. **Voice Interaction:** Speech-to-text input, natural voice responses via Text-to-Speech (TTS), continuous conversation mode, and background wake word detection ("Hey Nova").
2. **Long-Term Memory:** Remembers important facts about you (interests, studies, names, preferences) and uses them to personalize LLM prompts. Supports "Remember that..." and "Forget..." commands.
3. **Modular AI Brain:** Swappable LLM providers with a shared memory layer, including Ollama for local offline use, OpenAI, Google Gemini, Anthropic Claude, and DeepSeek.
4. **Coding Helper:** Generates, explains, optimizes, and debugs code. Directly saves generated scripts to files and opens directories or files inside VS Code.
5. **Desktop Automation:** Launches standard applications (VS Code, Chrome, Calculator, Terminal, Explorer) and opens specific paths, files, or websites.
6. **Security & Confirmation:** Prompts modal window confirmations for sensitive desktop actions (e.g., writing files outside the workspace).
7. **Productivity Suite:** Built-in Notes Manager, Todo Task List, Alarms/Reminders scheduler with background desktop notifications, Study Planner, and Project Status Tracker.

---

## Directory Structure

```
nova/
├── main.py                # Entry point
├── requirements.txt       # Python packages list
├── README.md              # Documentation
├── .env.example           # Environment template
├── config/
│   └── settings.py        # Settings loader & .env updates
├── database/
│   └── connection.py      # SQLite schema creation & connections
├── memory/
│   └── manager.py         # Long term memory insert & lookup
├── ai/
│   ├── coordinator.py     # Prompt compiler & structured action parser
│   └── providers/         # Modular provider connectors
│       ├── base.py
│       ├── openai_provider.py
│       ├── gemini_provider.py
│       ├── claude_provider.py
│       └── deepseek_provider.py
├── voice/
│   ├── listener.py        # STT recording and wake-word thread
│   └── speaker.py         # Dedicated background TTS thread
├── actions/
│   ├── registry.py        # Execution router for LLM actions
│   ├── desktop.py         # Launch apps, files, paths
│   └── coding.py          # Save files safely
├── notes/
│   └── manager.py         # Notes, Tasks, Projects DB CRUD
├── reminders/
│   └── manager.py         # Reminders scheduler thread
├── gui/                   # CustomTkinter components
│   ├── app.py             # Main GUI orchestrator
│   ├── chat_frame.py      # Chat screen, mic toggles, and status orb
│   ├── memory_frame.py    # Fact list manager
│   ├── productivity_frame.py # Tabbed notes/tasks/planner view
│   └── settings_frame.py  # Model dropdowns and API key entries
├── utils/
│   └── logger.py          # Log configuration
└── tests/
    └── test_memory.py     # Core unit tests
```

---

## Installation Guide (Windows)

### 1. Prerequisites
- **Python 3.12+** must be installed. Make sure to check "Add Python to PATH" during installation.
- **Ollama** is recommended for local AI inference. If you want offline, local chat without paid API keys, Ollama should be installed and running.
- An internet connection is required only for Speech-to-Text translation and cloud provider APIs.

### 2. Install Audio Driver Dependencies
NOVA AI uses `PyAudio` to access your system microphone for wake words and speech recognition. On Windows, pip will download and compile PyAudio automatically if compatible wheels are present.
Run:
```bash
pip install pyaudio
```
> [!NOTE]
> If you experience compilation errors due to Microsoft C++ Build Tools, you can download a precompiled wheel corresponding to your Python version from official pip resources, or run NOVA AI in text-only mode (the mic button will fall back gracefully).

### 3. Install Package Requirements
Navigate to the project root and run:
```bash
pip install -r requirements.txt
```

### 4. Install Ollama (Recommended for Local Use)
NOVA AI defaults to using Ollama locally when available.
1. Download and install Ollama for Windows from `https://ollama.com`.
2. Once installed, open a terminal and verify the CLI is working:
```bash
ollama version
```
3. Pull a supported model, for example:
```bash
ollama pull qwen2.5:1.5b
```
4. Launch the Ollama server if necessary:
```bash
ollama serve
```

> If you want a local model without paying for cloud APIs, use Ollama as the default provider.

---

## Configuration

1. In the `nova/` folder, copy `.env.example` to a new file named `.env`:
   ```bash
   copy .env.example .env
   ```
2. Open `.env` and fill in your API key for your chosen default model (e.g. `OPENAI_API_KEY`, `GEMINI_API_KEY`).
   - If you are using Ollama locally, `OPENAI_API_KEY` is not required.
   - Set `DEFAULT_PROVIDER=ollama` and `DEFAULT_MODEL=qwen2.5:1.5b` for local use.
3. You can also configure all keys, select your model, adjust voice volumes, and toggle wake-word listening directly inside NOVA AI's GUI on the **Configurations** page.

---

## Running NOVA AI

Launch the desktop client using the main entry point:
```bash
python main.py
```

### Continuous Conversation & Voice Output
- **Continuous Conversation:** Check this box in the Chat Room to have NOVA AI listen for your response automatically after she finishes speaking, allowing for hands-free conversations.
- **Voice Output:** Toggle this checkbox if you want to read NOVA AI's answers in silent text-only mode rather than having them read aloud.

### Running a Local Ollama Model
If you are using Ollama locally, you can start a model like this:
```bash
ollama run qwen2.5:1.5b
```
If the model name is different, replace `qwen2.5:1.5b` with your downloaded model name.

---

## Verification & Testing

To run the automated test suite verifying SQLite databases, notes, tasks, and memory logic:
```bash
python -m unittest tests/test_memory.py
```

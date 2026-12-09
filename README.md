# AI Desktop Pet

An interactive desktop AI pet built with Python and PySide6, designed to sit directly on your desktop as a compact, cute companion with smooth transparency, animations, persistent memory, extensible tools, and local AI capabilities powered by Ollama.

---

## Quick Start — Standalone Windows App

Launch the application directly as a normal Windows desktop app without opening a terminal or IDE:

1. **Desktop Shortcut**: Double-click the **AI Desktop Pet** shortcut on your Windows Desktop.
2. **Project Launcher**: Double-click `Launch_AI_Pet.bat` or `Launch AI Desktop Pet.lnk` in the project root.
3. **Executable Directly**: Double-click `dist\AIPet\AIPet.exe`.

The application runs windowed without any console window popping up.

---

## Features & UI Redesign

- **Compact Desktop Companion**: Sits directly on your desktop at a cute, compact scale (~120×118 px by default) with full alpha transparency.
- **Effortless Interaction**: Built with a 12px forgiving transparent click and drag buffer around the pet, allowing immediate response without needing pixel-precise targeting on the sprite body.
- **Floating Futuristic Chat**: Compact 330×440 px dark card (`#101017`) with 18px rounded corners, anchored adjacent to the pet with automatic screen-edge clamping.
- **Subtle Close Controls**: No ugly permanent close button. The chat can be dismissed by pressing `Esc`, clicking the subtle corner `✕`, or clicking the pet again.
- **Rich Markdown Formatting**: AI responses format headings (`#`, `##`, `###`), bold and italic text, inline code chips, bullet lists, numbered lists, and comfortable paragraph line heights.
- **Interactive Code Blocks**: Code snippets are presented in sleek dark containers with an uppercase language badge (e.g., `PYTHON`, `JSON`) and a one-click "Copy" button that displays "✓ Copied!".
- **Smooth Streaming & Auto-Scroll**: Non-blocking token streaming with automatic viewport tracking.
- **Pulsating Thinking Indicator**: Smooth cyan pulsating dot wave animation when the AI is processing requests.
- **Clean Composer Input**: Multiline input supporting **Enter** to send and **Shift + Enter** for line breaks.
- **Original Animated Sprite Sheet**: 4×4 grid of 16 frames cleanly sliced at runtime.
- **Formal State Machine**: Managed transitions across `IDLE`, `GREETING`, `LISTENING`, `THINKING`, `TALKING`, `HAPPY`, `CONFUSED`, `ERROR`, and `SLEEPING` (with inactivity timeouts).
- **Local AI Brain (Ollama)**: Non-blocking background worker (`QThread`) with live token-by-token streaming, automatic model resolution, and error handling.
- **Persistent Conversation Memory**: SQLite database (`ai_pet.db`) storing sessions and message histories across restarts.
- **Settings Window**: Customize Ollama host URL, installed model (with a one-click "Refresh" model detector), temperature, streaming toggle, pet scale slider (20% to 100%), animation speed, and history limits.
- **Safe Agent & Tool System**: Built-in safe tools:
  - **Calculator**: AST-based mathematical evaluation (no `eval()`).
  - **File Search & Preview**: Safe, read-only inspection restricted to the project workspace.
  - **System Info & Time**: Real-time OS, Python, CPU, and local time reports.
  - **Confirmation Safeguards**: Sensitive actions require explicit confirmation.
- **Voice System**: Text-to-speech support using native Windows speech synthesis.

---

## Requirements

- **Operating System**: Windows 10/11.
- **Ollama**: Local instance running (default `http://localhost:11434`).
- **Python**: 3.11+ (Only required if running from source or rebuilding).

---

## Controls & Usage

### Pet Interaction
- **Left-Click**: Wakes the pet up, plays a greeting, and toggles the floating chat window open or closed.
- **Left-Click & Drag**: Moves the pet anywhere across your monitors. The chat window smoothly follows.
- **Right-Click Context Menu**:
  - **Open Chat**: Opens or focuses the floating chat panel.
  - **Settings...**: Opens the settings customization dialog.
  - **Always on Top**: Toggles whether the pet floats above all windows.
  - **Size**: Change pet display size:
    - **Mini (28%)**
    - **Small (38%)** *(Default)*
    - **Normal (50%)**
    - **Large (65%)**
  - **Reset Position**: Relocates the pet to the bottom-right corner of your primary screen.
  - **Exit**: Cleanly exits the application.

### Chat Interface
- Type a message and press **Enter** to send.
- Press **Shift + Enter** to insert a new line.
- Press **Esc** to dismiss the chat.
- Click **Copy** in any code block or message bubble to copy to clipboard.
- Click **Clear** in the header to reset the conversation and database session.
- Click **⚙** in the header to open the Settings window.
- Drag the header bar to move the chat window independently.

---

## Testing

Run all 11 unit and integration test suites:

```bash
python tests/test_config.py
python tests/test_sprite_manager.py
python tests/test_pet_window.py
python tests/test_idle_animation.py
python tests/test_chat_ui.py
python tests/test_ollama_client.py
python tests/test_state_manager.py
python tests/test_memory.py
python tests/test_settings_window.py
python tests/test_tools.py
python tests/test_voice.py
```

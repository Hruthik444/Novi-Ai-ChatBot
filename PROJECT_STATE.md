# AI Desktop Pet — Project State

## Current Phase
Streaming Isolation Fix & Chat UI Refresh Complete

## Overall Progress
10 / 10 phases completed + Complete UI/UX Modernization, Markdown Rendering & Packaging

## Last Updated
2026-11-11 03:05

## Current Status
The AI Desktop Pet UI has a refreshed, larger 450×590 px dark companion chat window with friendly Segoe UI Variable typography, improved spacing, wider readable bubbles, and a larger composer action. Streaming responses now have isolated per-request UI state: a completed or cancelled response cannot be reused by the next response. Markdown, code blocks, persistence, tools, voice, pet animation, and existing interaction behavior are preserved.

## Latest Fix — Response Combination Bug

### Cause
`ChatWindow` kept `_current_stream_bubble` after a stream completed because `finish_assistant_stream()` was missing. In addition, callbacks queued from a cancelled `OllamaWorkerThread` had no request identity check. Under quick sequential sends, stale callbacks could therefore interact with current chat UI state.

### Fix
- Added `ChatWindow.finish_assistant_stream()` to remove the thinking indicator and clear the temporary stream-bubble reference.
- `start_assistant_stream()` now explicitly drops any stale stream reference before creating a new bubble.
- Each send in `main.py` receives a monotonically increasing request generation. Token, completion, and error callbacks ignore signals that do not belong to the current generation.
- The previous stream reference is released before a new request begins, covering cancellation and no-token completion paths.

## Latest Fix — User Message Visibility

`ChatWindow._on_send_clicked()` was clearing the composer and emitting `message_sent` without calling the existing `add_user_message()` method. It now inserts that user bubble before emitting the signal, so every sent message is immediately visible on the right and scrolls into view before Novi begins responding. Added UI coverage for consecutive sends, right alignment, and long-message wrapping.

## Latest Feature — Local Microphone Dictation

Added a compact microphone button beside Send. It starts/stops a non-blocking `RecognitionWorker` that uses Windows' local `System.Speech.Recognition` dictation engine—no cloud API or key. Recognized text is placed in the composer for review and is never sent automatically. The button changes to a listening state while active. TTS remains unchanged. Verified worker start/stop lifecycle, chat UI mic state, voice/chat tests, and compilation; spoken-text recognition must be confirmed with a physical microphone and a configured Windows speech-recognition language.

## Latest Fix — Default Microphone Input

The local SAPI worker now calls `SetInputToDefaultAudioDevice()` before loading grammar or calling `Recognize()`. Recognition failures stop immediately and emit one concise error, without retrying. The recognition completion signal was also renamed to avoid colliding with Qt's built-in thread completion signal, preventing duplicate finished-state handling.

## Completed
- [x] **Larger Friendly Chat UI**: 450×590 px compact dark card with rounded corners, Segoe UI Variable typography, wider 360 px bubbles, improved margins, and a larger composer send button.
- [x] **Independent Streaming Responses**: Each request gets a fresh assistant bubble; stream state is cleared on completion/cancellation and stale worker callbacks are ignored.
- [x] **Local Microphone Dictation**: Compact start/stop mic control beside Send, with a clear listening state and local Windows speech-to-text inserted into the editable composer.
- [x] **Rich Markdown Formatting**: Added `ui/markdown_renderer.py` supporting headers (`#`, `##`, `###`), bold (`**`), italics (`*`), inline code (`` `code` ``), bullet lists (`•`, `-`), numbered lists (`1.`), and styled paragraphs.
- [x] **Interactive Code Blocks (`CodeBlockWidget`)**: Dark syntax containers with a header bar showing the detected language and an interactive "Copy" button that updates to "✓ Copied!" on click.
- [x] **Distinct User & AI Bubbles**: User bubbles in deep indigo/navy (`#1d2438`) right-aligned; AI bubbles in modern dark slate (`#171720`) left-aligned with structured segments.
- [x] **Pulsating Loading Indicator**: Replaced static dots with an animated pulsating dot wave (`● · ·` -> `· ● ·` -> `· · ●`) in bright cyan (`#38bdf8`).
- [x] **Smooth Streaming & Auto-scroll**: Fluid token streaming with `append_assistant_stream` and auto-scrolling to the latest chunk.
- [x] **Subtle Close & Esc Shortcut**: Minimal 18×18 px header close button with soft hover transition, plus `Esc` key closing without exiting the application.
- [x] **Compact Companion Scale**: Small pet default scale `0.38` (~120×118 px) with 12px forgiving click/drag padding.
- [x] **Preserved Core Backend**: Ollama client, SQLite memory, state machine, safety tools, and animation sequences remain 100% functional.
- [x] **Automated Test Suite**: All 11 test suites updated and passing with exit code 0.

## Known Problems & Bug History
- **Resolved**: Settings window closure previously triggered app quit; fixed with `app.setQuitOnLastWindowClosed(False)`.
- **Resolved**: PyInstaller path resolution for `assets/` and `config.json` made frozen-aware across `animation/sprite_manager.py`, `app/config.py`, `memory/database.py`, and `tools/file_search.py`.
- **Resolved**: Pet sizing and click precision polished to compact companion scale with forgiving hit margins.
- **Resolved**: AI responses previously displayed plain raw markdown without syntax blocks or copy buttons; resolved with `ui/markdown_renderer.py` and `CodeBlockWidget`.
- **Resolved**: Removed unused mic button reference in `main.py` and updated `tests/test_chat_ui.py`.

## Decisions Already Made
- Default pet scale: `0.38` (~120×118 px) with 12px hit padding (144×142 px window).
- Chat window dimensions: `450` × `590` px with 18px rounded corners.
- Close shortcuts: `Esc` key, subtle header control, or clicking the pet.
- Chat input: Enter sends message, Shift+Enter inserts newline.
- Code blocks: Dark `#0b0b12` container with uppercase language badge and copy-to-clipboard button.
- Python 3.14.2 + PySide6 6.12.0 + PyInstaller 6.22.3 standalone windowed executable.

## Files Created/Modified
- `ui/markdown_renderer.py`: Parses markdown headings, bold, italics, bullets, numbered lists, inline code, and extracts code blocks with language tags.
- `ui/chat_bubble.py`: Added `CodeBlockWidget` with copy button, updated `ChatBubble` to render markdown and code segments, upgraded `LoadingBubble` animation, removed `ListeningIndicator`.
- `ui/chat_window.py`: Added stream finalization and fresh-stream isolation; increased window size and modernized consistent UI typography/spacing.
- `ui/chat_bubble.py`: Applied friendly chat typography, larger readable content, wider bubbles, and synchronized the loading label.
- `ai/voice_manager.py`: Added non-blocking Windows `System.Speech.Recognition` dictation worker and start/stop recognition lifecycle.
- `ui/chat_window.py`: Added the compact microphone control and listening-state presentation.
- `main.py`: Wires recognized speech into the input composer without auto-sending.
- `tests/test_voice.py`, `tests/test_chat_ui.py`: Added STT-availability and mic-control coverage.
- `main.py`: Added request-generation guards around Ollama callbacks and clears the previous stream before each request.
- `tests/test_chat_ui.py`: Added sequential streaming-isolation and target window-size assertions.
- `ai_pet.spec`: Added `ui.markdown_renderer` to PyInstaller hidden imports.
- `PROJECT_STATE.md`: Updated with markdown rendering and UI polish milestones.
- `README.md`: Updated UI description and shortcuts.

## Tests Performed
- `python tests/test_config.py` — PASS
- `python tests/test_sprite_manager.py` — PASS
- `python tests/test_pet_window.py` — PASS
- `python tests/test_idle_animation.py` — PASS
- `python tests/test_chat_ui.py` — PASS (Markdown rendering, code block copy, streaming, Esc key)
- `python tests/test_ollama_client.py` — PASS
- `python tests/test_state_manager.py` — PASS
- `python tests/test_memory.py` — PASS
- `python tests/test_settings_window.py` — PASS
- `python tests/test_tools.py` — PASS
- `python tests/test_voice.py` — PASS
- `python main.py --test --timeout 3` — PASS (Exit code: 0)

### Latest Verification (2026-11-11)
- All 11 `tests/test_*.py` suites — PASS (workspace-local temporary directory used because the sandbox denies writes to its default temp location).
- `python main.py --test --timeout 3` — PASS; app initialized and closed cleanly.
- Offscreen visual captures — PASS: rounded 450×590 chat layout retained scrolling messages and a bottom-anchored input area.
- Sequential stream test — PASS: second bubble contained only its own chunks after the first stream was finalized.
- Live Ollama prompt verification could not run in this sandbox because connections to `localhost:11434` are blocked (`WinError 10013`); no application traceback occurred.

## Last Successful Run
Command: `python main.py --test --timeout 3`
Result: App initialized with compact pet, new markdown chat window, and verified all components cleanly.

"""Main application entry point for Novi desktop pet."""

import argparse
import sys
from pathlib import Path
from typing import Dict, List, Optional
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QMessageBox

from ai.agent import AgentCoordinator
from ai.ollama_client import OllamaClient, OllamaWorkerThread
from ai.prompt_manager import PromptManager
from ai.tool_registry import ToolRegistry
from ai.voice_manager import VoiceManager
from animation.sprite_manager import SpriteManager
from app.config import AppConfig
from app.state_manager import PetState, PetStateManager
from memory.conversation_manager import ConversationManager
from memory.database import Database
from ui.chat_window import ChatWindow
from ui.notification_bubble import NotificationBubble
from ui.pet_window import PetWindow
from ui.settings_window import SettingsWindow


def main() -> int:
    parser = argparse.ArgumentParser(description="Novi Desktop Pet")
    parser.add_argument("--test", action="store_true", help="Run automated test mode and exit cleanly")
    parser.add_argument("--timeout", type=int, default=0, help="Auto-close after N seconds")
    args = parser.parse_args()

    app = QApplication(sys.argv)
    app.setApplicationName("AIDesktopPet")
    app.setOrganizationName("AIDesktopPet")
    # Prevent closing secondary windows (like Settings or Chat) from quitting the pet
    app.setQuitOnLastWindowClosed(False)

    # 1. Configuration (Phase 1)
    config = AppConfig()

    # 2. Sprite Manager & Animation Engine (Phase 2 & 3)
    try:
        sprite_manager = SpriteManager()
        print(f"[Main] Sprite sheet loaded: {len(sprite_manager.frames)} frames.")
    except Exception as e:
        print(f"[Main] Error initializing SpriteManager: {e}")
        return 1

    # 3. Formal State Machine (Phase 6)
    # Starts in GREETING, then transitions to IDLE
    state_manager = PetStateManager(initial_state=PetState.GREETING, sleep_inactivity_sec=300)

    # 4. Desktop Pet Window (Phase 2)
    pet = PetWindow(sprite_manager=sprite_manager, config=config)
    state_manager.state_changed.connect(lambda new_s, _: pet.set_state(new_s))
    pet.show()
    print("[Main] Pet window displayed.")

    # 5. SQLite Persistent Memory (Phase 7)
    db = Database()
    conversation_manager = ConversationManager(db)

    # 6. Safe Tool Registry & Agent Coordinator (Phase 9)
    tool_registry = ToolRegistry()
    agent_coordinator = AgentCoordinator(tool_registry)

    # 7. Voice Manager (Phase 10)
    voice_manager = VoiceManager(enabled=bool(config.get("voice_enabled", False)))

    # 8. Floating Chat UI (Phase 4)
    chat = ChatWindow()
    chat.set_pet_scale(config.pet_scale)
    ready_notice = NotificationBubble()

    # Load existing recent conversation into chat UI
    recent_history = conversation_manager.get_recent_messages(limit=int(config.get("history_limit", 20)))
    for msg in recent_history:
        if msg["role"] == "user":
            chat.add_user_message(msg["content"])
        elif msg["role"] == "assistant":
            chat.add_assistant_message(msg["content"])

    # 9. Settings Window (Phase 8)
    settings_win = SettingsWindow(config)

    def open_settings() -> None:
        settings_win.position = pet.pos()
        settings_win.show()
        settings_win.raise_()
        settings_win.activateWindow()

    pet.settings_requested.connect(open_settings)
    chat.settings_clicked.connect(open_settings)

    # Apply settings changes dynamically
    def on_settings_saved(new_cfg: dict) -> None:
        print("[Main] Applying updated settings...")
        pet.set_scale(config.pet_scale)
        pet.set_always_on_top(config.always_on_top)
        ollama_client.base_url = config.ollama_url
        ollama_client.model = config.ollama_model
        ollama_client.temperature = float(config.get("temperature", 0.7))
        voice_manager.enabled = bool(config.get("voice_enabled", False))

    settings_win.settings_saved.connect(on_settings_saved)

    # Chat toggle & positioning
    def show_chat() -> None:
        ready_notice.hide()
        state_manager.wake_up()
        chat.position_near_pet(pet.geometry())
        chat.show()
        chat.raise_()
        chat.activateWindow()

    def toggle_chat() -> None:
        if chat.isVisible():
            chat.hide()
        else:
            show_chat()

    def on_pet_moved(geom) -> None:
        if chat.isVisible():
            chat.position_near_pet(geom)
        if ready_notice.isVisible():
            ready_notice.position_near_pet(geom)

    ready_notice.clicked.connect(show_chat)
    pet.pet_clicked.connect(toggle_chat)
    pet.pet_moved.connect(on_pet_moved)

    def sync_chat_scale(pet_geometry, pet_scale: float) -> None:
        chat.set_pet_scale(pet_scale)
        if chat.isVisible():
            chat.position_near_pet(pet_geometry)
        if ready_notice.isVisible():
            ready_notice.position_near_pet(pet_geometry)

    pet.pet_resized.connect(sync_chat_scale)

    # Input activity wakes pet and sets LISTENING state
    chat.input_edit.textChanged.connect(
        lambda: state_manager.transition_to(PetState.LISTENING) if state_manager.current_state == PetState.IDLE else None
    )

    def toggle_microphone() -> None:
        if voice_manager.is_listening():
            voice_manager.stop_listening()
            chat.set_microphone_listening(False)
            return
        if voice_manager.start_listening():
            chat.set_microphone_listening(True)

    def on_speech_recognized(text: str) -> None:
        chat.set_microphone_listening(False)
        chat.input_edit.setPlainText(text)
        chat.input_edit.setFocus()

    def on_listening_finished() -> None:
        chat.set_microphone_listening(False)

    def on_voice_error(message: str) -> None:
        chat.set_microphone_listening(False)
        print(f"[Voice] {message}")

    chat.mic_clicked.connect(toggle_microphone)
    voice_manager.speech_recognized.connect(on_speech_recognized)
    voice_manager.listening_finished.connect(on_listening_finished)
    voice_manager.voice_error.connect(on_voice_error)

    # Clear button resets UI and SQLite session
    def on_clear_conversation() -> None:
        ready_notice.hide()
        conversation_manager.clear_session()
        print("[Main] Conversation session cleared.")

    chat.clear_btn.clicked.connect(on_clear_conversation)

    # 10. AI & Ollama Integration (Phase 5 & 9)
    prompt_manager = PromptManager()
    ollama_client = OllamaClient(
        base_url=config.ollama_url,
        model=config.ollama_model,
        temperature=float(config.get("temperature", 0.7)),
    )

    active_worker: Optional[OllamaWorkerThread] = None
    request_generation = 0

    def on_message_sent(user_text: str) -> None:
        nonlocal active_worker, request_generation
        ready_notice.hide()
        print(f"[Chat] User message: {user_text}")

        # Each send owns a unique UI response.  Queued signals from a cancelled
        # worker are ignored rather than being appended to the next response.
        request_generation += 1
        this_request = request_generation

        # Store in SQLite
        conversation_manager.add_message("user", user_text)

        # Cancel any previous in-flight request
        if active_worker and active_worker.isRunning():
            active_worker.cancel()
            active_worker.wait(500)

        # Release any bubble owned by a previous request before this request can
        # receive a token (including the rare no-token response path).
        chat.finish_assistant_stream()

        # Transition to THINKING
        state_manager.transition_to(PetState.THINKING)
        chat.set_loading(True)

        # Retrieve recent history for context
        history = conversation_manager.get_recent_messages(limit=int(config.get("history_limit", 20)))

        # Append tool instructions to system prompt
        tool_instructions = tool_registry.generate_tool_prompt_instructions()
        combined_system = f"{prompt_manager.system_prompt}\n\n{tool_instructions}"
        custom_pm = PromptManager(system_prompt=combined_system)

        messages = custom_pm.build_chat_messages(
            user_message=user_text,
            conversation_history=history[:-1],  # Exclude the message just added
        )

        worker = OllamaWorkerThread(
            client=ollama_client,
            messages=messages,
            model=config.ollama_model,
        )
        active_worker = worker

        streaming_started = False

        def handle_token(token: str) -> None:
            nonlocal streaming_started
            if this_request != request_generation:
                return
            if not streaming_started:
                streaming_started = True
                chat.start_assistant_stream()
                state_manager.transition_to(PetState.TALKING)
            chat.append_assistant_stream(token)

        def handle_finished(full_response: str) -> None:
            nonlocal streaming_started
            if this_request != request_generation:
                return
            if not streaming_started:
                chat.add_assistant_message(full_response)
            else:
                chat.finish_assistant_stream()

            # Check for tool call
            tool_call = agent_coordinator.check_for_tool_call(full_response)
            if tool_call:
                t_name, t_args = tool_call
                print(f"[Main] Model requested tool: {t_name} with args {t_args}")
                tool_result = agent_coordinator.execute_call(t_name, t_args)
                chat.add_assistant_message(f"🔧 Tool Output ({t_name}):\n{tool_result}")

            # Persist assistant response in SQLite
            conversation_manager.add_message("assistant", full_response)

            # Optional voice synthesis
            voice_manager.speak(full_response)

            # Transition to HAPPY briefly, then IDLE
            state_manager.transition_to(PetState.HAPPY)

            # Intimate user if chat window was hidden before the reply finished
            if not chat.isVisible():
                ready_notice.show_near_pet(pet.geometry(), "Your message is ready!")

        def handle_error(error_msg: str) -> None:
            if this_request != request_generation:
                return
            chat.set_loading(False)
            chat.finish_assistant_stream()
            chat.add_assistant_message(f"Ollama Error: {error_msg}", is_error=True)
            state_manager.transition_to(PetState.ERROR, auto_revert_ms=3000)
            if not chat.isVisible():
                ready_notice.show_near_pet(pet.geometry(), "Reply error — click to view")

        worker.token_received.connect(handle_token)
        worker.finished.connect(handle_finished)
        worker.error.connect(handle_error)

        worker.start()

    chat.message_sent.connect(on_message_sent)

    # Initial connection diagnostic
    is_connected, status_msg, models = ollama_client.check_connection()
    if is_connected:
        resolved = ollama_client.resolve_model(config.ollama_model)
        print(f"[Main] Ollama ready at {config.ollama_url} (model: {resolved})")
    else:
        print(f"[Main] Notice: {status_msg}")

    # Automated test mode
    if args.test or args.timeout > 0:
        duration_ms = (args.timeout if args.timeout > 0 else 2) * 1000
        print(f"[Main] Test mode: auto-closing in {duration_ms} ms...")
        QTimer.singleShot(300, toggle_chat)
        QTimer.singleShot(duration_ms, app.quit)

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())

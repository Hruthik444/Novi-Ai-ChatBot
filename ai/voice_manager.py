"""Voice system manager for text-to-speech and speech interaction."""

import os
import platform
import subprocess
import threading
from typing import Optional
from PySide6.QtCore import QObject, QThread, Signal


class SpeechWorker(QThread):
    """Background thread to perform speech synthesis without blocking GUI."""

    started = Signal()
    finished = Signal()
    error = Signal(str)

    def __init__(self, text: str, parent: Optional[QObject] = None) -> None:
        super().__init__(parent)
        self.text = text
        self._is_cancelled = False

    def cancel(self) -> None:
        self._is_cancelled = True

    def run(self) -> None:
        if not self.text.strip() or self._is_cancelled:
            return

        self.started.emit()
        try:
            if platform.system() == "Windows":
                # Escape text for PowerShell System.Speech
                safe_text = self.text.replace("'", "''").replace('"', '""').replace("`", "``")
                ps_script = (
                    f"Add-Type -AssemblyName System.Speech; "
                    f"$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
                    f"$s.Rate = 1; "
                    f"$s.Speak('{safe_text}');"
                )
                proc = subprocess.run(
                    ["powershell", "-NoProfile", "-NonInteractive", "-Command", ps_script],
                    capture_output=True,
                    text=True,
                    timeout=20,
                )
                if proc.returncode != 0 and proc.stderr:
                    self.error.emit(proc.stderr.strip())
            else:
                # Fallback for other platforms
                self.finished.emit()
                return

        except Exception as e:
            self.error.emit(str(e))
        finally:
            self.finished.emit()


class RecognitionWorker(QThread):
    """Capture one dictated phrase with Windows Speech Recognition off the UI thread."""

    listening_started = Signal()
    recognized = Signal(str)
    recognition_finished = Signal()
    error = Signal(str)

    def __init__(self, parent: Optional[QObject] = None) -> None:
        super().__init__(parent)
        self._is_cancelled = False
        self._process: Optional[subprocess.Popen] = None
        self._process_lock = threading.Lock()

    def cancel(self) -> None:
        """Stop the active local recognition process, if one is listening."""
        self._is_cancelled = True
        with self._process_lock:
            if self._process and self._process.poll() is None:
                self._process.terminate()

    def run(self) -> None:
        if platform.system() != "Windows" or self._is_cancelled:
            return

        script = (
            "$ErrorActionPreference = 'Stop'; "
            "Add-Type -AssemblyName System.Speech; "
            "$recognizer = New-Object System.Speech.Recognition.SpeechRecognitionEngine; "
            "$recognizer.SetInputToDefaultAudioDevice(); "
            "$recognizer.LoadGrammar((New-Object System.Speech.Recognition.DictationGrammar)); "
            "$result = $recognizer.Recognize(); "
            "if ($null -ne $result) { [Console]::Out.Write($result.Text) }"
        )
        try:
            self.listening_started.emit()
            process = subprocess.Popen(
                ["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
            with self._process_lock:
                self._process = process
                if self._is_cancelled and process.poll() is None:
                    process.terminate()

            stdout, stderr = process.communicate()
            if self._is_cancelled:
                return
            if process.returncode != 0:
                if "No recognizer is installed" in stderr:
                    message = "Windows speech recognition is not installed or configured."
                elif "No audio input is supplied" in stderr:
                    message = "No default microphone is available for Windows speech recognition."
                else:
                    message = "Windows speech recognition could not start."
                self.error.emit(message)
            elif stdout.strip():
                self.recognized.emit(stdout.strip())
        except Exception as e:
            if not self._is_cancelled:
                self.error.emit(str(e))
        finally:
            with self._process_lock:
                self._process = None
            self.recognition_finished.emit()


class VoiceManager(QObject):
    """Coordinates text-to-speech output and voice controls."""

    speech_started = Signal()
    speech_finished = Signal()
    listening_started = Signal()
    listening_finished = Signal()
    speech_recognized = Signal(str)
    voice_error = Signal(str)

    def __init__(self, enabled: bool = False, parent: Optional[QObject] = None) -> None:
        super().__init__(parent)
        self.enabled = enabled
        self._active_worker: Optional[SpeechWorker] = None
        self._recognition_worker: Optional[RecognitionWorker] = None

    def is_available(self) -> bool:
        """Check if speech synthesis is supported on current OS."""
        return platform.system() == "Windows"

    def speak(self, text: str) -> None:
        """Asynchronously speak text if voice is enabled."""
        if not self.enabled or not self.is_available():
            return

        # Stop existing speech
        self.stop()

        worker = SpeechWorker(text=text)
        self._active_worker = worker

        worker.started.connect(self.speech_started.emit)
        worker.finished.connect(self.speech_finished.emit)
        worker.error.connect(self.voice_error.emit)

        worker.start()

    def is_speech_recognition_available(self) -> bool:
        """Windows supplies the local recognition engine used for dictation."""
        return platform.system() == "Windows"

    def is_listening(self) -> bool:
        return bool(self._recognition_worker and self._recognition_worker.isRunning())

    def start_listening(self) -> bool:
        """Begin one local dictation request without blocking the chat UI."""
        if not self.is_speech_recognition_available():
            self.voice_error.emit("Speech recognition is only available on Windows.")
            return False
        if self.is_listening():
            return True

        worker = RecognitionWorker()
        self._recognition_worker = worker
        worker.listening_started.connect(self.listening_started.emit)
        worker.recognized.connect(self.speech_recognized.emit)
        worker.recognition_finished.connect(self.listening_finished.emit)
        worker.error.connect(self.voice_error.emit)

        def clear_finished_worker() -> None:
            if self._recognition_worker is worker:
                self._recognition_worker = None

        worker.recognition_finished.connect(clear_finished_worker)
        worker.start()
        return True

    def stop_listening(self) -> None:
        """Cancel the current local dictation request."""
        if self._recognition_worker and self._recognition_worker.isRunning():
            self._recognition_worker.cancel()

    def stop(self) -> None:
        """Stop current speech output."""
        if self._active_worker and self._active_worker.isRunning():
            self._active_worker.cancel()
            self._active_worker.terminate()
            self._active_worker = None

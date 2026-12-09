"""Unit tests for Phase 10 VoiceManager."""

import platform
import sys
import inspect
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PySide6.QtCore import QCoreApplication
from ai.voice_manager import RecognitionWorker, VoiceManager


def test_voice_manager():
    app = QCoreApplication.instance() or QCoreApplication(sys.argv)
    vm = VoiceManager(enabled=False)

    if platform.system() == "Windows":
        assert vm.is_available() is True
        assert vm.is_speech_recognition_available() is True
    else:
        assert vm.is_available() is False
        assert vm.is_speech_recognition_available() is False

    # Disabled speak should not start workers
    vm.speak("Test speech")
    assert vm._active_worker is None

    # Enable and test object lifecycle
    vm.enabled = True
    assert vm.enabled is True
    assert vm.is_listening() is False
    vm.stop_listening()
    vm.stop()


def test_recognition_uses_default_microphone():
    """Windows recognition must select its input before calling Recognize()."""
    source = inspect.getsource(RecognitionWorker.run)
    assert "SetInputToDefaultAudioDevice" in source
    assert source.index("SetInputToDefaultAudioDevice") < source.index("Recognize()")


if __name__ == "__main__":
    test_voice_manager()
    test_recognition_uses_default_microphone()
    print("test_voice: ALL PASSED")

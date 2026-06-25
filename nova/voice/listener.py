import speech_recognition as sr
import threading
import time
from typing import Optional, Callable
from utils.logger import logger
from config.settings import settings

class VoiceListener:
    _cached_mics = None
    _pyaudio_lock = threading.Lock()

    def __init__(self):
        self.recognizer = sr.Recognizer()
        # Adjust recognizer settings for ambient noise responsiveness
        self.recognizer.dynamic_energy_threshold = True
        self.recognizer.pause_threshold = 0.8

    def get_available_microphones(self, force_refresh: bool = False) -> list[dict]:
        """Returns a list of dicts containing valid input device names and their indices."""
        with self._pyaudio_lock:
            if VoiceListener._cached_mics is not None and not force_refresh:
                return VoiceListener._cached_mics
                
            devices = []
            try:
                import pyaudio
                p = pyaudio.PyAudio()
                for index in range(p.get_device_count()):
                    info = p.get_device_info_by_index(index)
                    if int(info.get("maxInputChannels", 0)) > 0:
                        devices.append({"name": info.get("name", "Unknown"), "index": index})
                p.terminate()
                VoiceListener._cached_mics = devices
            except Exception as e:
                logger.warning(f"Failed to enumerate microphones: {e}")
            return devices

    def get_active_microphone_index(self) -> Optional[int]:
        """Determines the best microphone index based on settings or automatic fallback."""
        mics = self.get_available_microphones()
        if not mics:
            return None

        pref = settings.default_microphone
        
        # If user explicitly selected a mic, try to find it
        if pref and pref != "auto":
            for mic in mics:
                if pref == mic["name"]:
                    return mic["index"]
                    
        # Fallback: Find the first device with 'mic' in the name
        for mic in mics:
            if "mic" in mic["name"].lower():
                return mic["index"]
                
        # Last resort: just pick the first available input device
        return mics[0]["index"]

    def is_mic_available(self) -> bool:
        """Helper to check if microphone drivers (PyAudio) are loaded and an input exists."""
        return self.get_active_microphone_index() is not None

    def listen(self, timeout: float = 5.0, phrase_time_limit: float = 10.0) -> Optional[str]:
        """Listens once from the microphone and returns the transcribed text."""
        mic_idx = self.get_active_microphone_index()
        if mic_idx is None:
            logger.error("No valid microphone input devices found.")
            return None

        try:
            with sr.Microphone(device_index=mic_idx) as source:
                logger.info("Microphone active. Listening...")
                self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
                audio = self.recognizer.listen(source, timeout=timeout, phrase_time_limit=phrase_time_limit)
                
            logger.info("Processing speech input...")
            text = self.recognizer.recognize_google(audio)
            logger.info(f"Speech recognized: '{text}'")
            return text
            
        except sr.WaitTimeoutError:
            logger.debug("Listening timed out waiting for speech.")
            return None
        except sr.UnknownValueError:
            logger.debug("Speech recognition could not understand audio.")
            return None
        except sr.RequestError as e:
            logger.error(f"Speech recognition service request error: {e}")
            return None
        except Exception as e:
            logger.error(f"Failed to capture speech: {e}")
            return None

class WakeWordListener(threading.Thread):
    """
    Background worker that listens continuously for the configured wake word.
    Triggers callback when the wake word is spoken.
    """
    def __init__(self, callback: Callable[[], None], check_interval_sec: float = 1.0):
        super().__init__()
        self.callback = callback
        self.check_interval = check_interval_sec
        self.listener = VoiceListener()
        self.running = False
        self.daemon = True

    def start_listening(self):
        if not self.listener.is_mic_available():
            logger.warning("Wake word listener cannot start: microphone not ready.")
            return
        self.running = True
        self.start()
        logger.info("Wake word listener thread started.")

    def stop_listening(self):
        self.running = False
        logger.info("Wake word listener thread stopped.")

    def run(self):
        wake_word = settings.wake_word
        
        while self.running:
            # Wake word recognition uses shorter timeouts to stay responsive
            try:
                text = self.listener.listen(timeout=3.0, phrase_time_limit=4.0)
                if text and wake_word in text.lower():
                    logger.info(f"Wake word '{wake_word}' detected!")
                    self.callback()
                    # Sleep slightly to let callback execute and prevent double triggering
                    time.sleep(2)
            except Exception as e:
                logger.error(f"Error in wake word listener loop: {e}")
                
            time.sleep(self.check_interval)

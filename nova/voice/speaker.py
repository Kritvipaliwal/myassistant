import pyttsx3
import threading
import queue
from typing import Optional
from utils.logger import logger
from config.settings import settings

class Speaker(threading.Thread):
    """
    Thread-safe Speaker engine using pyttsx3.
    Processes speech requests sequentially using an internal queue to avoid COM threading lockups.
    """
    def __init__(self):
        super().__init__()
        self.queue = queue.Queue()
        self.daemon = True
        self.running = False
        self.engine = None
        self._is_speaking = False

    def start_speaker(self):
        if not self.running:
            self.running = True
            self.start()
            logger.info("Speaker thread started.")

    def stop_speaker(self):
        self.running = False
        self.queue.put(None)
        logger.info("Speaker thread stopped.")

    def speak(self, text: str):
        """Queues a text block to be spoken aloud."""
        if not text.strip():
            return
        self.queue.put(text)

    def is_speaking(self) -> bool:
        return self._is_speaking

    def run(self):
        # Pyttsx3 / COM initialization must happen within the execution thread
        try:
            self.engine = pyttsx3.init()
            self._configure_engine()
        except Exception as e:
            logger.error(f"Failed to initialize pyttsx3 TTS engine: {e}")
            self.running = False
            return

        while self.running:
            try:
                # Wait for text to say (timeout to check self.running flag)
                text = self.queue.get(timeout=1.0)
                if text is None:
                    break
                
                self._is_speaking = True
                logger.debug(f"Speaking aloud: {text}")
                
                # Speak text synchronously inside the worker thread
                self.engine.say(text)
                self.engine.runAndWait()
                
                self._is_speaking = False
                self.queue.task_done()
                
            except queue.Empty:
                continue
            except Exception as e:
                logger.error(f"TTS Thread Exception: {e}")
                self._is_speaking = False

    def _configure_engine(self):
        if not self.engine:
            return
        
        # Load user configurations
        self.engine.setProperty("rate", settings.tts_rate)
        self.engine.setProperty("volume", settings.tts_volume)
        
        voices = self.engine.getProperty("voices")
        gender = settings.tts_voice_gender
        
        selected_voice = None
        if gender == "female":
            for v in voices:
                if "zira" in v.name.lower() or "female" in v.name.lower() or "hazel" in v.name.lower():
                    selected_voice = v.id
                    break
        elif gender == "male":
            for v in voices:
                if "david" in v.name.lower() or "male" in v.name.lower() or "hazel" not in v.name.lower():
                    selected_voice = v.id
                    break
                    
        # Fallback to default first voice
        if not selected_voice and voices:
            selected_voice = voices[0].id
            
        if selected_voice:
            try:
                self.engine.setProperty("voice", selected_voice)
                logger.debug(f"TTS voice set to: {selected_voice}")
            except Exception as e:
                logger.error(f"Failed to set TTS voice property: {e}")

# Global speaker engine instance
speaker_engine = Speaker()

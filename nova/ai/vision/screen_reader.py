import os
import base64
from io import BytesIO
from pathlib import Path
from PIL import ImageGrab, Image
import pytesseract
from utils.logger import logger
from config.settings import settings
import requests

class ScreenReader:
    def __init__(self):
        self.screenshot_dir = settings.db_path.parent / "screenshots"
        self.screenshot_dir.mkdir(parents=True, exist_ok=True)

    def capture_screen(self) -> Path:
        """Captures the primary monitor and saves it to a temp file."""
        try:
            screenshot = ImageGrab.grab()
            save_path = self.screenshot_dir / "latest_capture.png"
            screenshot.save(save_path)
            logger.info(f"Screen captured and saved to {save_path}")
            return save_path
        except Exception as e:
            logger.error(f"Failed to capture screen: {e}")
            return None

    def extract_text(self, image_path: Path) -> str:
        """Runs basic OCR on the image to extract visible text."""
        try:
            # Assuming pytesseract is installed and in PATH
            # On Windows, user might need to set pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
            # We'll just try the default PATH execution first.
            text = pytesseract.image_to_string(Image.open(image_path))
            return text.strip()
        except Exception as e:
            logger.warning(f"OCR failed (Tesseract might not be installed): {e}")
            return ""

    def encode_image(self, image_path: Path) -> str:
        """Encodes image to base64 for LLM Vision processing."""
        try:
            with open(image_path, "rb") as image_file:
                return base64.b64encode(image_file.read()).decode('utf-8')
        except Exception as e:
            logger.error(f"Failed to encode image: {e}")
            return ""

    def analyze_screen(self, query: str = "Describe what is on the screen.") -> str:
        """
        Captures the screen, runs OCR, and optionally sends it to an Ollama Vision model.
        Returns a summary string.
        """
        img_path = self.capture_screen()
        if not img_path:
            return "Failed to capture the screen."

        ocr_text = self.extract_text(img_path)
        
        # Check if Ollama has a vision model like llava
        vision_model = "llava" # We can default to llava for vision tasks
        try:
            # First see if llava is installed
            resp = requests.get(f"{settings.ollama_base}/api/tags")
            models = [m['name'] for m in resp.json().get('models', [])]
            
            vision_available = any(vision_model in m for m in models)
            
            if vision_available:
                # Use LLaVA vision
                b64_img = self.encode_image(img_path)
                payload = {
                    "model": vision_model,
                    "prompt": query + f"\n\nAdditionally, here is some text extracted via OCR:\n{ocr_text}",
                    "images": [b64_img],
                    "stream": False
                }
                res = requests.post(f"{settings.ollama_base}/api/generate", json=payload)
                if res.status_code == 200:
                    return res.json().get("response", "")
                
        except Exception as e:
            logger.error(f"Failed vision API check: {e}")
            
        # Fallback: Just return OCR text to the main coordinator
        return f"I see the following text on your screen: \n{ocr_text}"

screen_reader = ScreenReader()

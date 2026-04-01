"""
VLM Engine - Uses Ollama with a vision model for hazard/activity detection.
"""
import io
import cv2
import time
import json
import base64
import logging
import requests
import numpy as np

logger = logging.getLogger(__name__)


class VLMEngine:
    """Vision Language Model engine for scene analysis and hazard detection."""

    def __init__(self, ollama_url="http://localhost:11434", model="moondream", prompt=""):
        self.ollama_url = ollama_url.rstrip("/")
        self.model = model
        self.prompt = prompt
        self._available = False

    def initialize(self):
        """Check if Ollama is running and the model is available."""
        try:
            # Check Ollama is running
            resp = requests.get(f"{self.ollama_url}/api/tags", timeout=5)
            if resp.status_code != 200:
                logger.warning("Ollama is not responding")
                return False

            # Check if our model is available
            models = resp.json().get("models", [])
            model_names = [m.get("name", "").split(":")[0] for m in models]
            
            if self.model not in model_names:
                logger.info(f"Model '{self.model}' not found. Available: {model_names}")
                logger.info(f"Pulling model '{self.model}'... This may take a few minutes.")
                
                # Pull the model
                pull_resp = requests.post(
                    f"{self.ollama_url}/api/pull",
                    json={"name": self.model},
                    timeout=600,
                    stream=True
                )
                
                for line in pull_resp.iter_lines():
                    if line:
                        try:
                            data = json.loads(line)
                            status = data.get("status", "")
                            if "pulling" in status or "downloading" in status:
                                logger.info(f"  {status}")
                        except:
                            pass
                
                logger.info(f"Model '{self.model}' pulled successfully")

            self._available = True
            logger.info(f"VLM Engine initialized with model: {self.model}")
            return True

        except requests.exceptions.ConnectionError:
            logger.warning("Cannot connect to Ollama. VLM analysis will be disabled.")
            logger.warning("Start Ollama with: 'ollama serve' and pull the model with: 'ollama pull moondream'")
            return False
        except Exception as e:
            logger.error(f"VLM initialization error: {e}")
            return False

    def analyze_frame(self, frame):
        """
        Analyze a frame using the VLM for hazard detection.
        
        Returns dict:
        {"alert": bool, "type": str, "confidence": float, "description": str}
        """
        if not self._available:
            return {"alert": False, "type": "NONE", "confidence": 0.0,
                    "description": "VLM not available"}

        try:
            # Encode frame to base64
            # Resize for faster inference
            small_frame = cv2.resize(frame, (640, 480))
            _, buffer = cv2.imencode('.jpg', small_frame, [cv2.IMWRITE_JPEG_QUALITY, 70])
            img_base64 = base64.b64encode(buffer).decode('utf-8')

            # Call Ollama API
            response = requests.post(
                f"{self.ollama_url}/api/generate",
                json={
                    "model": self.model,
                    "prompt": self.prompt,
                    "images": [img_base64],
                    "stream": False,
                    "options": {
                        "temperature": 0.1,
                        "num_predict": 200,
                    }
                },
                timeout=30
            )

            if response.status_code != 200:
                logger.error(f"Ollama API error: {response.status_code}")
                return {"alert": False, "type": "NONE", "confidence": 0.0,
                        "description": "API error"}

            result_text = response.json().get("response", "").strip()
            logger.debug(f"VLM raw response: {result_text}")

            # Parse JSON response
            return self._parse_response(result_text)

        except requests.exceptions.Timeout:
            logger.warning("VLM analysis timed out")
            return {"alert": False, "type": "NONE", "confidence": 0.0,
                    "description": "Analysis timed out"}
        except Exception as e:
            logger.error(f"VLM analysis error: {e}")
            return {"alert": False, "type": "NONE", "confidence": 0.0,
                    "description": f"Error: {str(e)}"}

    def _parse_response(self, text):
        """Parse VLM response, handling various formats."""
        default = {"alert": False, "type": "NONE", "confidence": 0.0,
                   "description": "Could not parse response"}
        
        try:
            # Try direct JSON parse first
            # Find JSON in the response
            start_idx = text.find('{')
            end_idx = text.rfind('}')
            
            if start_idx != -1 and end_idx != -1:
                json_str = text[start_idx:end_idx + 1]
                result = json.loads(json_str)
                
                return {
                    "alert": bool(result.get("alert", False)),
                    "type": str(result.get("type", "NONE")).upper(),
                    "confidence": float(result.get("confidence", 0.0)),
                    "description": str(result.get("description", ""))
                }
        except (json.JSONDecodeError, ValueError):
            pass

        # Fallback: keyword-based detection from free text
        text_lower = text.lower()
        alert_keywords = {
            "FIRE": ["fire", "flame", "burning", "blaze"],
            "SMOKE": ["smoke", "smoking", "haze"],
            "INTRUSION": ["break", "intrude", "trespass", "climb", "force entry"],
            "VIOLENCE": ["fight", "attack", "assault", "violence", "punch", "hit"],
            "WEAPON": ["weapon", "gun", "knife", "armed"],
            "FALLEN_PERSON": ["fallen", "collapse", "lying on ground", "unconscious"],
            "SUSPICIOUS": ["suspicious", "unusual", "abnormal", "strange"],
        }

        for alert_type, keywords in alert_keywords.items():
            for kw in keywords:
                if kw in text_lower:
                    return {
                        "alert": True,
                        "type": alert_type,
                        "confidence": 0.6,
                        "description": text[:200]
                    }

        return {
            "alert": False,
            "type": "NONE",
            "confidence": 0.0,
            "description": text[:200] if text else "Normal scene"
        }

    def is_available(self):
        """Check if VLM is available."""
        return self._available

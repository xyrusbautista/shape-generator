import json
import random
import urllib.request
import urllib.error

from config import (
    OLLAMA_URL,
    MODEL_NAME,
    REQUEST_TIMEOUT,
    PARAM_BOUNDS
)
class GemmaArchitectService:

    def generate_parameters(self, pattern_type, design_intent, is_variation=False):
        seed = random.randint(100, 999)

        variation = (
            f"Create a noticeably different design. Seed: {seed}."
            if is_variation else ""
        )

        prompt = f"""
        You are an architectural geometry assistant.

        Structural system: {pattern_type}
        Design purpose: {design_intent}

        {variation}

        Return valid JSON containing:
        iterations, angle, size, step, layers, sides,
        architectural_note.

        Use reasonable integer values within the provided limits.
        Keep architectural_note under 14 words.
        """

        payload = {
            "model": MODEL_NAME,
            "prompt": prompt,
            "stream": False,
            "format": "json"
        }

        try:
            request = urllib.request.Request(
                OLLAMA_URL,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"}
            )

            with urllib.request.urlopen(
                request, timeout=REQUEST_TIMEOUT
            ) as response:

                result = json.loads(response.read().decode("utf-8"))
                data = json.loads(result.get("response", "{}"))

                if not isinstance(data, dict):
                    raise ValueError("Invalid AI response.")

                return self._sanitize(
                    data, "Gemma 2B (Local Ollama)"
                )

        except (
            urllib.error.URLError,
            TimeoutError,
            json.JSONDecodeError,
            ValueError,
            OSError
        ):
            return self._fallback_parameters(
                pattern_type, design_intent, is_variation
            )

    def _clamp(self, value, key, default):
        low, high = PARAM_BOUNDS[key]

        try:
            value = int(value)
            return max(low, min(high, value))
        except (ValueError, TypeError, OverflowError):
            return default

    def _sanitize(self, data, source):
        return {
            "iterations": self._clamp(data.get("iterations"), "iterations", 20),
            "angle": self._clamp(data.get("angle"), "angle", 65),
            "size": self._clamp(data.get("size"), "size", 105),
            "step": self._clamp(data.get("step"), "step", 6),
            "layers": self._clamp(data.get("layers"), "layers", 2),
            "sides": self._clamp(data.get("sides"), "sides", 6),
            "architectural_note": str(
                data.get(
                    "architectural_note",
                    "Parametric architectural structure."
                )
            )[:90],
            "source": source
        }

    def _fallback_parameters(self, pattern_type, design_intent, is_variation):
        seed = sum(ord(c) for c in design_intent)

        if is_variation:
            seed += random.randint(1, 999)

        return {
            "iterations": 12 + seed % 32,
            "angle": 30 + (seed * 7) % 105,
            "size": 75 + (seed * 13) % 65,
            "step": 3 + seed % 9,
            "layers": 1 + seed % 3,
            "sides": 3 + seed % 6,
            "architectural_note": (
                f"{pattern_type} configured for {design_intent[:42]}."
            ),
            "source": "Fallback Math Engine"
        }
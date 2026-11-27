"""Client Gemini facultatif. Le fonctionnement principal n'en dépend pas."""
import os, time

class LLMUnavailable(RuntimeError): pass

class GeminiClient:
    def __init__(self, api_key=None, timeout=15, retries=1):
        self.api_key, self.timeout, self.retries = api_key or os.getenv("GEMINI_API_KEY"), timeout, retries
    def complete(self, prompt):
        if not self.api_key:
            raise LLMUnavailable("Mode démonstration : GEMINI_API_KEY n'est pas configurée.")
        try:
            from google import genai
        except ImportError as exc:
            raise LLMUnavailable("Client Gemini indisponible : installez google-genai.") from exc
        last_error = None
        for _ in range(self.retries + 1):
            try:
                client = genai.Client(api_key=self.api_key)
                return client.models.generate_content(model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash"), contents=prompt).text
            except Exception as exc:
                last_error = exc; time.sleep(0.2)
        raise LLMUnavailable("Le fournisseur IA est temporairement indisponible.") from last_error


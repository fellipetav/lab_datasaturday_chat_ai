"""Comunicação com Ollama na rede interna do Docker Compose."""
import json
import os
import requests

def gerar(prompt):
    url = os.getenv("OLLAMA_URL", "http://ollama:11434").rstrip("/")
    model = os.getenv("OLLAMA_MODEL", "qwen2.5:3b")
    try:
        response = requests.post(
            url + "/api/generate",
            json={
                "model": model,
                "prompt": prompt,
                "stream": False,
                "format": "json",
                "options": {"temperature": 0, "num_predict": 350},
            },
            timeout=180,
        )
        response.raise_for_status()
    except requests.RequestException as exc:
        raise ConnectionError(
            f"Nao foi possivel consultar Ollama em {url}. "
            "Confira docker compose ps e docker compose exec ollama ollama list."
        ) from exc
    try:
        return json.loads(response.json()["response"])
    except (KeyError, ValueError, TypeError) as exc:
        raise ValueError("Ollama retornou JSON inesperado") from exc

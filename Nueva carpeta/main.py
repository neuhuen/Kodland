import base64
import io
import json
import random
import re
import unicodedata
import wave
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlparse
from urllib.request import urlopen

import speech_recognition as sr

BASE_DIR = Path(__file__).resolve().parent
WORDS_BY_LEVEL = {
    "facil": ["gato", "perro", "manzana", "leche", "sol"],
    "medio": ["banano", "escuela", "amigo", "ventana", "amarillo"],
    "dificil": ["tecnologia", "universidad", "informacion", "pronunciacion", "imaginacion"],
}


def translate_to_spanish(text):
    params = urlencode({"client": "gtx", "sl": "en", "tl": "es", "dt": "t", "q": text})
    url = f"https://translate.googleapis.com/translate_a/single?{params}"
    with urlopen(url, timeout=15) as response:
        data = json.loads(response.read().decode("utf-8"))
    return "".join(part[0] for part in data[0] if part[0])


def normalize_answer(text):
    normalized = unicodedata.normalize("NFD", text.casefold())
    normalized = "".join(char for char in normalized if unicodedata.category(char) != "Mn")
    normalized = re.sub(r"[^a-z0-9 ]", " ", normalized)
    words = normalized.split()
    while words and words[0] in {"el", "la", "los", "las", "un", "una", "unos", "unas"}:
        words.pop(0)
    return " ".join(words)


class GameHandler(BaseHTTPRequestHandler):
    def send_json(self, status, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        request = urlparse(self.path)
        if request.path == "/api/word":
            level = parse_qs(request.query).get("level", [""])[0]
            if level not in WORDS_BY_LEVEL:
                self.send_json(400, {"error": "Elige uno de los niveles disponibles."})
                return
            self.send_json(200, {"word": random.choice(WORDS_BY_LEVEL[level])})
            return

        files = {
            "/": ("template/index.html", "text/html; charset=utf-8"),
            "/index.html": ("template/index.html", "text/html; charset=utf-8"),
            "/static/css/style.css": ("static/css/style.css", "text/css; charset=utf-8"),
            "/static/js/game.js": ("static/js/game.js", "text/javascript; charset=utf-8"),
        }
        file_info = files.get(request.path)
        if file_info is None:
            self.send_error(404)
            return
        file_path = BASE_DIR / file_info[0]
        content = file_path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", file_info[1])
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def do_POST(self):
        if urlparse(self.path).path != "/api/check":
            self.send_error(404)
            return
        try:
            request = json.loads(self.rfile.read(int(self.headers.get("Content-Length", "0"))))
            level = request.get("level")
            word = request.get("word")
            if level not in WORDS_BY_LEVEL or word not in WORDS_BY_LEVEL[level]:
                self.send_json(400, {"error": "La palabra o el nivel no son válidos."})
                return

            audio_bytes = base64.b64decode(request["audio"], validate=True)
            with wave.open(io.BytesIO(audio_bytes), "rb") as wav_file:
                if wav_file.getnchannels() != 1 or wav_file.getsampwidth() != 2:
                    self.send_json(400, {"error": "No se pudo procesar el formato de audio."})
                    return
                audio = sr.AudioData(wav_file.readframes(wav_file.getnframes()), wav_file.getframerate(), 2)

            spoken_text = sr.Recognizer().recognize_google(audio, language="en-US")
            translated_text = translate_to_spanish(spoken_text)
            is_correct = normalize_answer(translated_text) == normalize_answer(word)
            self.send_json(200, {
                "spoken": spoken_text,
                "translated": translated_text,
                "correct": is_correct,
                "word": word,
            })
        except sr.UnknownValueError:
            self.send_json(422, {"error": "No entendí la palabra. ¡Probemos otra vez!"})
        except sr.RequestError:
            self.send_json(502, {"error": "No pude conectar con el servicio de voz. Revisa internet e inténtalo otra vez."})
        except (KeyError, ValueError, json.JSONDecodeError, wave.Error):
            self.send_json(400, {"error": "No se pudo leer la grabación. Inténtalo de nuevo."})
        except Exception as error:
            self.send_json(502, {"error": f"No se pudo comprobar la respuesta: {error}"})


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", 8000), GameHandler)
    print("Juego listo en http://127.0.0.1:8000")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServidor detenido.")
        server.server_close()
#!/usr/bin/env python3
"""
╔══════════════════════════════════════════════════════════╗
║           USB SYNC AGENT - MEMORIA INTELIGENTE           ║
║         Agente de sincronización automática v1.0         ║
║  Autor: Tu sistema privado                               ║
╚══════════════════════════════════════════════════════════╝

Este programa vive dentro de la USB.
Detecta cambios → cifra → sube a GitHub → notifica al panel.
"""

import os
import sys
import json
import time
import hashlib
import shutil
import logging
import platform
import threading
import subprocess
from pathlib import Path
from datetime import datetime
from typing import Optional

# ── Dependencias externas (instalar con: pip install -r requirements.txt) ──
try:
    from watchdog.observers import Observer
    from watchdog.events import FileSystemEventHandler
    import requests
    from cryptography.fernet import Fernet
    import base64
except ImportError:
    print("❌  Instalando dependencias...")
    subprocess.check_call([sys.executable, "-m", "pip", "install",
                           "watchdog", "requests", "cryptography", "--quiet"])
    from watchdog.observers import Observer
    from watchdog.events import FileSystemEventHandler
    import requests
    from cryptography.fernet import Fernet
    import base64

# ═══════════════════════════════════════════════════════════
#                    CONFIGURACIÓN
# ═══════════════════════════════════════════════════════════

CONFIG_FILE = Path(__file__).parent / "config.json"
LOG_DIR     = Path(__file__).parent.parent / "logs"
DATA_DIR    = Path(__file__).parent.parent / "data"
VAULT_DIR   = Path(__file__).parent.parent / "vault"

def load_config() -> dict:
    """Carga configuración desde config.json"""
    if not CONFIG_FILE.exists():
        print("⚠️  No se encontró config.json. Ejecuta setup.py primero.")
        sys.exit(1)
    with open(CONFIG_FILE, "r") as f:
        return json.load(f)

# ═══════════════════════════════════════════════════════════
#                    LOGGING AVANZADO
# ═══════════════════════════════════════════════════════════

LOG_DIR.mkdir(parents=True, exist_ok=True)

log_file = LOG_DIR / f"sync_{datetime.now().strftime('%Y-%m')}.log"
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(log_file, encoding="utf-8"),
        logging.StreamHandler(sys.stdout)
    ]
)
log = logging.getLogger("USB_AGENT")


# ═══════════════════════════════════════════════════════════
#                    CIFRADO AES (Fernet)
# ═══════════════════════════════════════════════════════════

class Encryptor:
    def __init__(self, key: Optional[str] = None):
        if key:
            self.fernet = Fernet(key.encode())
        else:
            self.fernet = None

    def encrypt_file(self, filepath: Path) -> bytes:
        with open(filepath, "rb") as f:
            data = f.read()
        if self.fernet:
            return self.fernet.encrypt(data)
        return data

    def decrypt_data(self, data: bytes) -> bytes:
        if self.fernet:
            return self.fernet.decrypt(data)
        return data

    @staticmethod
    def generate_key() -> str:
        return Fernet.generate_key().decode()


# ═══════════════════════════════════════════════════════════
#                  SINCRONIZADOR GITHUB
# ═══════════════════════════════════════════════════════════

class GitHubSync:
    def __init__(self, token: str, repo: str, branch: str = "main"):
        self.token  = token
        self.repo   = repo
        self.branch = branch
        self.base   = f"https://api.github.com/repos/{repo}"
        self.headers = {
            "Authorization": f"token {token}",
            "Accept": "application/vnd.github.v3+json",
            "Content-Type": "application/json"
        }

    def _get_file_sha(self, github_path: str) -> Optional[str]:
        """Obtiene SHA del archivo si ya existe en GitHub"""
        url = f"{self.base}/contents/{github_path}"
        r = requests.get(url, headers=self.headers, params={"ref": self.branch})
        if r.status_code == 200:
            return r.json().get("sha")
        return None

    def upload_file(self, local_path: Path, github_path: str,
                    content: bytes, metadata: dict) -> bool:
        """Sube un archivo a GitHub (crea o actualiza)"""
        sha = self._get_file_sha(github_path)
        encoded = base64.b64encode(content).decode()

        payload = {
            "message": f"[USB-SYNC] {local_path.name} — {datetime.now().isoformat()}",
            "content": encoded,
            "branch":  self.branch,
            "committer": {
                "name":  "USB Agent",
                "email": "usb-agent@memoria.local"
            }
        }
        if sha:
            payload["sha"] = sha   # Actualizar archivo existente

        url = f"{self.base}/contents/{github_path}"
        r = requests.put(url, headers=self.headers, json=payload)

        if r.status_code in (200, 201):
            log.info(f"✅ Subido → GitHub: {github_path}")
            self._update_index(metadata)
            return True
        else:
            log.error(f"❌ Error GitHub ({r.status_code}): {r.text[:200]}")
            return False

    def _update_index(self, metadata: dict):
        """Actualiza index.json en GitHub con registro de todos los archivos"""
        index_path = "index.json"
        sha = self._get_file_sha(index_path)

        # Descargar index actual
        current = []
        if sha:
            url = f"{self.base}/contents/{index_path}"
            r = requests.get(url, headers=self.headers)
            if r.status_code == 200:
                raw = base64.b64decode(r.json()["content"]).decode()
                current = json.loads(raw)

        # Actualizar o agregar entrada
        found = False
        for item in current:
            if item.get("path") == metadata.get("path"):
                item.update(metadata)
                found = True
                break
        if not found:
            current.append(metadata)

        new_content = base64.b64encode(
            json.dumps(current, indent=2, ensure_ascii=False).encode()
        ).decode()

        payload = {
            "message": f"[INDEX] Actualizado — {datetime.now().isoformat()}",
            "content": new_content,
            "branch":  self.branch
        }
        if sha:
            payload["sha"] = sha

        requests.put(
            f"{self.base}/contents/{index_path}",
            headers=self.headers,
            json=payload
        )

    def upload_log(self, log_entry: dict):
        """Sube entrada de log a GitHub"""
        log_path = f"logs/{datetime.now().strftime('%Y-%m')}.json"
        sha = self._get_file_sha(log_path)

        entries = []
        if sha:
            url = f"{self.base}/contents/{log_path}"
            r = requests.get(url, headers=self.headers)
            if r.status_code == 200:
                raw = base64.b64decode(r.json()["content"]).decode()
                entries = json.loads(raw)

        entries.append(log_entry)

        new_content = base64.b64encode(
            json.dumps(entries[-500:], indent=2).encode()  # últimas 500 entradas
        ).decode()

        payload = {
            "message": f"[LOG] {log_entry.get('event')} — {log_entry.get('timestamp')}",
            "content": new_content,
            "branch":  self.branch
        }
        if sha:
            payload["sha"] = sha

        requests.put(
            f"{self.base}/contents/{log_path}",
            headers=self.headers,
            json=payload
        )


# ═══════════════════════════════════════════════════════════
#               CLASIFICADOR DE ARCHIVOS
# ═══════════════════════════════════════════════════════════

FILE_CATEGORIES = {
    "documentos": [".pdf", ".doc", ".docx", ".txt", ".odt", ".rtf", ".md", ".csv", ".xlsx"],
    "imagenes":   [".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg", ".bmp", ".tiff"],
    "videos":     [".mp4", ".avi", ".mkv", ".mov", ".wmv", ".flv", ".webm"],
    "audio":      [".mp3", ".wav", ".flac", ".aac", ".ogg", ".m4a"],
    "codigo":     [".py", ".js", ".ts", ".html", ".css", ".json", ".yaml", ".sh"],
    "datos":      [".db", ".sqlite", ".sql", ".json", ".xml"],
    "backups":    [".zip", ".tar", ".gz", ".7z", ".bak"],
    "otros":      []
}

def classify_file(filepath: Path) -> str:
    ext = filepath.suffix.lower()
    for category, extensions in FILE_CATEGORIES.items():
        if ext in extensions:
            return category
    return "otros"

def get_file_hash(filepath: Path) -> str:
    """SHA256 del archivo para detectar duplicados"""
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


# ═══════════════════════════════════════════════════════════
#               MANEJADOR DE EVENTOS (WATCHDOG)
# ═══════════════════════════════════════════════════════════

class USBEventHandler(FileSystemEventHandler):
    def __init__(self, config: dict, syncer: GitHubSync,
                 encryptor: Encryptor, watch_path: Path):
        self.config     = config
        self.syncer     = syncer
        self.encryptor  = encryptor
        self.watch_path = watch_path
        self.queue      = {}          # path → timestamp (debounce)
        self.lock       = threading.Lock()

        # Archivos/carpetas a ignorar
        self.ignore_patterns = {
            ".DS_Store", "Thumbs.db", ".git", "__pycache__",
            "desktop.ini", ".Spotlight-V100", ".fseventsd"
        }

    def _should_ignore(self, path: str) -> bool:
        p = Path(path)
        if p.name.startswith("."):
            return True
        for pattern in self.ignore_patterns:
            if pattern in str(path):
                return True
        return False

    def on_created(self, event):
        if not event.is_directory and not self._should_ignore(event.src_path):
            self._queue_sync(event.src_path, "created")

    def on_modified(self, event):
        if not event.is_directory and not self._should_ignore(event.src_path):
            self._queue_sync(event.src_path, "modified")

    def on_deleted(self, event):
        if not self._should_ignore(event.src_path):
            log.info(f"🗑  Eliminado: {event.src_path}")
            self._log_event("deleted", event.src_path)

    def on_moved(self, event):
        if not self._should_ignore(event.dest_path):
            log.info(f"↔️  Movido: {event.src_path} → {event.dest_path}")
            self._queue_sync(event.dest_path, "moved")

    def _queue_sync(self, path: str, event_type: str):
        """Debounce: espera 2 seg antes de sincronizar (evita subidas parciales)"""
        with self.lock:
            self.queue[path] = (time.time(), event_type)

    def process_queue(self):
        """Procesa la cola de archivos pendientes"""
        while True:
            now = time.time()
            to_process = []

            with self.lock:
                for path, (ts, ev) in list(self.queue.items()):
                    if now - ts > 2.0:  # 2 segundos de debounce
                        to_process.append((path, ev))
                        del self.queue[path]

            for path, event_type in to_process:
                self._sync_file(Path(path), event_type)

            time.sleep(0.5)

    def _sync_file(self, filepath: Path, event_type: str):
        """Proceso completo: hash → cifrar → subir → registrar"""
        if not filepath.exists():
            return

        log.info(f"🔄 Procesando [{event_type}]: {filepath.name}")

        try:
            # 1. Calcular hash
            file_hash = get_file_hash(filepath)

            # 2. Clasificar
            category = classify_file(filepath)

            # 3. Ruta relativa desde la raíz de la USB
            try:
                rel_path = filepath.relative_to(self.watch_path.parent)
            except ValueError:
                rel_path = filepath.name

            # 4. Ruta en GitHub
            github_path = f"files/{category}/{filepath.name}"

            # 5. Cifrar si está configurado
            content = self.encryptor.encrypt_file(filepath)

            # 6. Metadata
            stat = filepath.stat()
            metadata = {
                "name":       filepath.name,
                "path":       github_path,
                "category":   category,
                "size":       stat.st_size,
                "hash":       file_hash,
                "encrypted":  self.config.get("encrypt", False),
                "event":      event_type,
                "timestamp":  datetime.now().isoformat(),
                "extension":  filepath.suffix.lower(),
                "local_path": str(rel_path)
            }

            # 7. Subir a GitHub
            success = self.syncer.upload_file(filepath, github_path, content, metadata)

            # 8. Registrar log
            log_entry = {
                **metadata,
                "status": "ok" if success else "error",
                "device": platform.node()
            }
            self.syncer.upload_log(log_entry)
            self._log_event(event_type, str(filepath), success)

            if success:
                log.info(f"✅ [{category}] {filepath.name} sincronizado")
            else:
                log.error(f"❌ Falló sincronización: {filepath.name}")

        except Exception as e:
            log.error(f"💥 Error procesando {filepath.name}: {e}")
            self._log_event("error", str(filepath), False, str(e))

    def _log_event(self, event: str, path: str,
                   success: bool = True, error: str = ""):
        """Guarda log local en la USB"""
        entry = {
            "timestamp": datetime.now().isoformat(),
            "event":     event,
            "path":      path,
            "success":   success,
            "error":     error,
            "device":    platform.node()
        }
        local_log = LOG_DIR / f"activity_{datetime.now().strftime('%Y-%m-%d')}.json"
        entries = []
        if local_log.exists():
            with open(local_log, "r") as f:
                try:
                    entries = json.load(f)
                except Exception:
                    pass
        entries.append(entry)
        with open(local_log, "w") as f:
            json.dump(entries, f, indent=2)


# ═══════════════════════════════════════════════════════════
#                    AGENTE PRINCIPAL
# ═══════════════════════════════════════════════════════════

class USBAgent:
    def __init__(self):
        self.config    = load_config()
        self.watch_dir = Path(__file__).parent.parent / "files"
        self.watch_dir.mkdir(parents=True, exist_ok=True)

        # GitHub
        self.syncer = GitHubSync(
            token  = self.config["github_token"],
            repo   = self.config["github_repo"],
            branch = self.config.get("branch", "main")
        )

        # Cifrado
        self.encryptor = Encryptor(
            self.config.get("encryption_key") if self.config.get("encrypt") else None
        )

        # Watchdog
        self.handler  = USBEventHandler(
            self.config, self.syncer, self.encryptor, self.watch_dir
        )
        self.observer = Observer()

    def banner(self):
        print("""
╔══════════════════════════════════════════════════════════╗
║  🔌  USB SYNC AGENT — MEMORIA INTELIGENTE  v1.0         ║
╠══════════════════════════════════════════════════════════╣
║  Repositorio: {:<40} ║
║  Carpeta:     {:<40} ║
║  Cifrado:     {:<40} ║
╚══════════════════════════════════════════════════════════╝
        """.format(
            self.config.get("github_repo", "—"),
            str(self.watch_dir)[:40],
            "✅ Activado" if self.config.get("encrypt") else "⬜ Desactivado"
        ))

    def run(self):
        self.banner()
        log.info("🚀 Agente iniciado. Vigilando: " + str(self.watch_dir))

        # Hilo de procesamiento de cola
        queue_thread = threading.Thread(
            target=self.handler.process_queue, daemon=True
        )
        queue_thread.start()

        # Watchdog observer
        self.observer.schedule(self.handler, str(self.watch_dir), recursive=True)
        self.observer.start()

        log.info("👁  Esperando cambios... (Ctrl+C para detener)")
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            log.info("⏹  Deteniendo agente...")
            self.observer.stop()
        self.observer.join()
        log.info("👋  Agente detenido.")


# ═══════════════════════════════════════════════════════════
#                       ENTRY POINT
# ═══════════════════════════════════════════════════════════

if __name__ == "__main__":
    agent = USBAgent()
    agent.run()

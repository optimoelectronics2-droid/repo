#!/usr/bin/env python3
"""
╔══════════════════════════════════════════════════════════╗
║           SETUP — USB SYNC AGENT                        ║
║  Configura el agente por primera vez                    ║
╚══════════════════════════════════════════════════════════╝
"""

import json
import sys
import os
from pathlib import Path
from cryptography.fernet import Fernet

CONFIG_FILE = Path(__file__).parent / "config.json"
USB_ROOT    = Path(__file__).parent.parent

def create_structure():
    """Crea la estructura de carpetas de la USB"""
    folders = [
        "files/documentos",
        "files/imagenes",
        "files/videos",
        "files/audio",
        "files/codigo",
        "files/datos",
        "files/backups",
        "files/otros",
        "vault",
        "logs",
        "core/sync",
        "data",
    ]
    for folder in folders:
        (USB_ROOT / folder).mkdir(parents=True, exist_ok=True)
        print(f"  ✅ Creada: {folder}")

def setup():
    print("""
╔══════════════════════════════════════════════════════════╗
║  🔧  CONFIGURACIÓN INICIAL — MEMORIA INTELIGENTE        ║
╚══════════════════════════════════════════════════════════╝
""")
    print("Necesitas un GitHub Personal Access Token con permisos: repo\n")
    print("Crea uno en: https://github.com/settings/tokens\n")

    github_token = input("🔑 GitHub Token (ghp_...): ").strip()
    github_repo  = input("📦 Repositorio (usuario/repo): ").strip()
    branch       = input("🌿 Rama [main]: ").strip() or "main"

    encrypt_q = input("🔐 ¿Cifrar archivos? (s/n) [s]: ").strip().lower()
    encrypt = encrypt_q != "n"

    encryption_key = None
    if encrypt:
        key = Fernet.generate_key().decode()
        encryption_key = key
        key_file = Path(__file__).parent / "encryption.key"
        with open(key_file, "w") as f:
            f.write(key)
        print(f"\n⚠️  IMPORTANTE: Guarda esta clave en un lugar seguro:")
        print(f"   {key}")
        print(f"   (También guardada en: {key_file})")

    config = {
        "github_token":    github_token,
        "github_repo":     github_repo,
        "branch":          branch,
        "encrypt":         encrypt,
        "encryption_key":  encryption_key,
        "version":         "1.0.0",
        "created_at":      __import__("datetime").datetime.now().isoformat()
    }

    with open(CONFIG_FILE, "w") as f:
        json.dump(config, f, indent=2)

    print("\n📁 Creando estructura de carpetas...")
    create_structure()

    print("""
╔══════════════════════════════════════════════════════════╗
║  ✅  Configuración completa                             ║
╠══════════════════════════════════════════════════════════╣
║  Para iniciar el agente:                                ║
║    python sync_agent.py                                 ║
║                                                         ║
║  Para que inicie automáticamente al conectar la USB,    ║
║  consulta: AUTOSTART.md                                 ║
╚══════════════════════════════════════════════════════════╝
""")

if __name__ == "__main__":
    setup()

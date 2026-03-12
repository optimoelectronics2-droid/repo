# AUTOSTART — Inicio automático al conectar la USB

## Windows (Autorun + Task Scheduler)

### Opción 1: autorun.inf (Windows XP/7, limitado en Win10+)
Crea `autorun.inf` en la raíz de la USB:
```ini
[autorun]
open=USB_AGENT\start.bat
label=Memoria Inteligente
icon=USB_AGENT\icon.ico
```

### Opción 2: Task Scheduler (recomendado en Windows 10/11)
1. Abre el Programador de tareas
2. Acción → Crear tarea básica
3. Disparador: "Al conectar un dispositivo"
4. Acción: Iniciar programa → `pythonw.exe`
5. Argumentos: `"X:\USB_AGENT\sync_agent.py"` (X = letra de tu USB)

### start.bat (para ejecutar sin ventana visible)
```batch
@echo off
start /min pythonw.exe "%~dp0sync_agent.py"
```

---

## macOS (launchd o automator)

### Opción 1: Automator → Carpeta de acciones
1. Abre Automator
2. Tipo: Acción de carpeta
3. Carpeta: tu USB
4. Acción: Ejecutar AppleScript
```applescript
do shell script "python3 /Volumes/USB/USB_AGENT/sync_agent.py &"
```

### Opción 2: Script de shell al montar
Agrega a `~/.bashrc` o `~/.zshrc`:
```bash
# Detecta USB y lanza agente
function check_usb() {
    if [ -f "/Volumes/USB/USB_AGENT/sync_agent.py" ]; then
        python3 /Volumes/USB/USB_AGENT/sync_agent.py &
    fi
}
```

---

## Linux (udev rules)

Crea `/etc/udev/rules.d/99-usb-agent.rules`:
```
ACTION=="add", SUBSYSTEM=="block", KERNEL=="sd[b-z][0-9]", \
  RUN+="/usr/bin/su tuusuario -c '/path/USB_AGENT/sync_agent.py &'"
```

Recarga udev:
```bash
sudo udevadm control --reload-rules
```

---

## Modo silencioso (sin ventana)

En cualquier sistema, puedes ejecutar:
```bash
nohup python3 sync_agent.py > /dev/null 2>&1 &
```

O en Windows con pythonw (no abre consola):
```
pythonw.exe sync_agent.py
```

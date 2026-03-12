# 🔌 MEMORIA INTELIGENTE — Sistema de USB Privada

Sistema completo de sincronización USB → GitHub → Panel administrador.

```
USB (repositorio único)
        │
        │ detección automática (watchdog)
        ▼
sync_agent.py  ←  vive dentro de la USB
        │
        │ GitHub API (token privado)
        ▼
Repositorio GitHub (privado)
        │
        │ GitHub API (panel web)
        ▼
index.html  ←  panel administrador privado
```

---

## 📁 Estructura completa de la USB

```
USB_MEMORIA/
├── USB_AGENT/
│   ├── sync_agent.py     ← programa principal
│   ├── setup.py          ← configuración inicial
│   ├── requirements.txt  ← dependencias Python
│   ├── config.json       ← creado por setup.py (NO subir a git)
│   ├── encryption.key    ← clave de cifrado (NO subir a git)
│   └── AUTOSTART.md      ← cómo auto-iniciar
│
├── files/
│   ├── documentos/
│   ├── imagenes/
│   ├── videos/
│   ├── audio/
│   ├── codigo/
│   ├── datos/
│   ├── backups/
│   └── otros/
│
├── vault/                 ← archivos extra privados
├── logs/                  ← actividad local
├── data/
└── admin_panel/
    └── index.html         ← panel web (abrir en navegador)
```

---

## ⚙️ Instalación

### 1. Requisitos
- Python 3.8+
- Cuenta GitHub con repositorio **privado** creado

### 2. Crear repositorio GitHub
1. Ve a https://github.com/new
2. Nombre: `mi-memoria` (o el que prefieras)
3. Tipo: **Privado** ✅
4. Sin README (vacío)

### 3. Crear token de acceso
1. https://github.com/settings/tokens/new
2. Nombre: `USB-Agent`
3. Permisos: `repo` (completo)
4. Copia el token (ghp_...)

### 4. Configurar el agente
```bash
cd USB_AGENT
pip install -r requirements.txt
python setup.py
```

El setup te pedirá:
- Token de GitHub
- Nombre del repositorio (`usuario/mi-memoria`)
- Si quieres cifrado (recomendado ✅)

### 5. Iniciar el agente
```bash
python sync_agent.py
```

Desde ahora, cualquier archivo que pongas en la carpeta `files/` se sincroniza automáticamente.

---

## 🌐 Panel administrador

Simplemente abre `admin_panel/index.html` en tu navegador.

Al entrar, introduce:
- **Contraseña del panel**: la que quieras (solo local, no se guarda)
- **GitHub Token**: el mismo del agente
- **Repositorio**: `usuario/mi-memoria`

### ¿Puede ser una web pública?
Sí. Puedes publicar `index.html` en GitHub Pages, Netlify, etc. Solo tú podrás acceder porque necesita el token.

---

## 🔐 Seguridad

| Aspecto | Estado |
|---------|--------|
| Repositorio GitHub privado | ✅ obligatorio |
| Cifrado de archivos (AES Fernet) | ✅ opcional pero recomendado |
| Token en config.json local (USB) | ✅ nunca sale de la USB |
| Panel sin servidor backend | ✅ solo lee con token |
| Historial completo en logs/ | ✅ automático |

> ⚠️ **IMPORTANTE**: Nunca subas `config.json` ni `encryption.key` a ningún repositorio público.

---

## 🔄 Flujo completo

```
1. Copias archivo a USB/files/documentos/informe.pdf

2. sync_agent.py detecta el cambio (en ~2 segundos)
      ↓
3. Calcula hash SHA256 (detecta duplicados)
      ↓
4. Cifra el archivo (si está activado)
      ↓
5. Sube a GitHub: files/documentos/informe.pdf
      ↓
6. Actualiza index.json en GitHub
      ↓
7. Actualiza logs/2026-03.json en GitHub
      ↓
8. El panel web lee index.json y muestra el archivo
```

---

## 📱 Sincronización inversa (teléfono → USB)

Desde el panel web, ve a **"Subir archivo"** y arrastra cualquier archivo.
Se sube directamente a GitHub. La próxima vez que conectes la USB y ejecutes:

```bash
python sync_agent.py --pull
```

Descargará los archivos nuevos de GitHub a la USB.

*(Función `--pull` próximamente)*

---

## 🛠 Comandos útiles

```bash
# Iniciar en modo silencioso (sin consola)
pythonw sync_agent.py          # Windows
nohup python sync_agent.py &   # Linux/Mac

# Ver logs
tail -f USB_MEMORIA/logs/sync_$(date +%Y-%m).log

# Generar nueva clave de cifrado
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

---

## 📊 Lo que terminas teniendo

✅ Nube privada en tu USB  
✅ Sincronización automática con GitHub  
✅ Panel web con búsqueda y filtros por categoría  
✅ Cifrado de archivos opcional  
✅ Historial completo de actividad  
✅ Subida desde el panel (teléfono, tablet, cualquier PC)  
✅ Repositorio único → nunca pierdes nada

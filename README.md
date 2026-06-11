# OSCAR MCP Server 🩺💨

Servidor MCP que conecta **Claude Desktop** con tus datos de CPAP almacenados en **OSCAR** (Open Source CPAP Analysis Reporter).

Diseñado para Matías Becker — paciente con BMC G2S C20 en macOS.

---

## ¿Qué hace esto?

Le da a Claude **7 herramientas** para consultar tu terapia CPAP:

| Herramienta | Qué hace |
|---|---|
| `get_oscar_status` | Verifica que OSCAR esté instalado y encuentra tu perfil |
| `list_imported_machines` | Lista los equipos importados (debería aparecer tu BMC) |
| `list_available_dates` | Te muestra qué noches tenés con datos |
| `get_daily_summary` | Resumen de una noche específica |
| `get_oscar_csv_data` | Lee datos de un CSV exportado desde OSCAR |
| `analyze_therapy_trend` | Calcula promedios de AHI, horas, fuga, presión |
| `get_bmc_g2s_config_reference` | Tu configuración óptima como referencia rápida |

---

## Instalación paso a paso

### Paso 1: Verificar que Python esté instalado

Abrí la **Terminal** en macOS y escribí:

```bash
python3 --version
```

Si te muestra algo como `Python 3.11.x` o superior, ✅ listo.
Si no, instalá desde https://www.python.org/downloads/ o con `brew install python`.

### Paso 2: Crear un entorno virtual

Es como una "caja aislada" para no romper otros programas en tu Mac:

```bash
cd ~/Documents
mkdir oscar_mcp
cd oscar_mcp
python3 -m venv venv
source venv/bin/activate
```

Vas a ver que aparece `(venv)` al inicio de tu terminal — eso significa que está activo.

### Paso 3: Instalar las dependencias

```bash
pip install mcp
```

### Paso 4: Guardar el código del servidor

Copiá el archivo `server.py` a `~/Documents/oscar_mcp/server.py`.

### Paso 5: Probar que arranca

```bash
python3 server.py
```

Si no da error y se queda esperando, ✅ está funcionando. Apretá `Ctrl+C` para detenerlo.

### Paso 6: Conectar con Claude Desktop

Abrí el archivo de configuración de Claude Desktop:

```bash
open ~/Library/Application\ Support/Claude/claude_desktop_config.json
```

Si el archivo no existe, creálo. Pegá esto (ajustá la ruta a tu usuario real):

```json
{
  "mcpServers": {
    "oscar-cpap": {
      "command": "/Users/TU_USUARIO/Documents/oscar_mcp/venv/bin/python",
      "args": [
        "/Users/TU_USUARIO/Documents/oscar_mcp/server.py"
      ]
    }
  }
}
```

⚠️ **Importante**: Reemplazá `TU_USUARIO` por tu nombre de usuario real. Para saberlo, en la terminal escribí `whoami`.

### Paso 7: Reiniciar Claude Desktop

Cerrá completamente Claude (Cmd+Q) y volvé a abrirlo. Si todo está bien, vas a ver un ícono de herramientas (🔧) en la parte inferior del chat.

---

## Cómo usarlo

Ahora podés preguntarle a Claude cosas como:

- *"¿OSCAR está conectado?"* → llama `get_oscar_status`
- *"Mostrame las noches con datos del último mes"*
- *"Analizá mi tendencia de los últimos 7 días"*
- *"¿Cuál es mi configuración óptima del BMC?"*

### Para análisis profundo

OSCAR guarda los datos en un formato binario propio. Para análisis detallado, exportá desde OSCAR:

1. Abrí OSCAR
2. Menú: **File → Export → Daily Details (CSV)**
3. Guardalo, por ejemplo, en `~/Downloads/oscar_export.csv`
4. Decile a Claude: *"Analizá el CSV en ~/Downloads/oscar_export.csv"*

---

## Solución de problemas

**No aparece el ícono de herramientas en Claude:**
- Verificá que la ruta en `claude_desktop_config.json` sea correcta
- Mirá los logs en `~/Library/Logs/Claude/`

**Error "No encontré OSCAR":**
- Abrí OSCAR al menos una vez para que cree la carpeta
- Verificá que esté en `~/Library/Application Support/OSCAR/`

**Error de Python al iniciar:**
- Asegurate de tener activado el venv (`source venv/bin/activate`)
- Reinstalá: `pip install --upgrade mcp`

---

## Licencia

GPLv3 — compatible con OSCAR.

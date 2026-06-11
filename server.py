"""
Servidor MCP para OSCAR 20 (Open Source CPAP Analysis Reporter)
================================================================
Lee datos de CPAP desde la base de datos SQLite de OSCAR 20.
DB: ~/Documents/OSCAR20_Data/oscar.db

Autor: Dr. Joe (con Matías) - 2026
Licencia: GPLv3 (compatible con OSCAR)
"""

from pathlib import Path
from datetime import datetime
from typing import Optional
import json
import sqlite3
from mcp.server.fastmcp import FastMCP

# ============================================================
# CONFIGURACIÓN
# ============================================================

OSCAR_DB_PATH = Path.home() / "Documents" / "OSCAR20_Data" / "oscar.db"

mcp = FastMCP("oscar-cpap")


# ============================================================
# HELPERS
# ============================================================

def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(OSCAR_DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def get_profile_id(conn: sqlite3.Connection) -> Optional[int]:
    row = conn.execute(
        "SELECT id FROM profiles WHERE status = 'active' LIMIT 1"
    ).fetchone()
    if row:
        return row["id"]
    row = conn.execute("SELECT id FROM profiles LIMIT 1").fetchone()
    return row["id"] if row else None



def round_or_none(val, ndigits=2):
    return round(val, ndigits) if val is not None else None


# ============================================================
# HERRAMIENTAS
# ============================================================

@mcp.tool()
def get_oscar_status() -> str:
    """Verifica que OSCAR 20 esté instalado y muestra perfil, máquina y resumen de datos."""
    if not OSCAR_DB_PATH.exists():
        return json.dumps({
            "ok": False,
            "error": f"No encontré la base de datos de OSCAR 20 en {OSCAR_DB_PATH}.",
            "sugerencia": "Abrí OSCAR 20 al menos una vez para que cree la base de datos."
        }, indent=2, ensure_ascii=False)

    try:
        with get_db() as conn:
            profile = conn.execute("SELECT id, username FROM profiles LIMIT 1").fetchone()
            if not profile:
                return json.dumps({
                    "ok": False,
                    "error": "Base de datos encontrada pero sin perfiles.",
                    "sugerencia": "Importá los datos de tu SD al menos una vez en OSCAR."
                }, indent=2, ensure_ascii=False)

            machines = conn.execute(
                """SELECT brand, model, serial_number, last_imported
                   FROM machines WHERE profile_id = ? AND loader_name != 'Journal'""",
                (profile["id"],)
            ).fetchall()

            count = conn.execute(
                "SELECT COUNT(*) as n, MIN(date) as desde, MAX(date) as hasta FROM daily_summaries WHERE profile_id = ?",
                (profile["id"],)
            ).fetchone()

        return json.dumps({
            "ok": True,
            "db_path": str(OSCAR_DB_PATH),
            "perfil": profile["username"],
            "maquinas": [
                {
                    "marca": m["brand"],
                    "modelo": m["model"],
                    "serie": m["serial_number"],
                    "ultima_importacion": m["last_imported"],
                }
                for m in machines
            ],
            "noches_importadas": count["n"],
            "rango_datos": f"{count['desde']} → {count['hasta']}" if count["n"] else "sin datos",
        }, indent=2, ensure_ascii=False)

    except sqlite3.Error as e:
        return json.dumps({"ok": False, "error": f"Error de base de datos: {e}"}, indent=2)


@mcp.tool()
def list_imported_machines() -> str:
    """Lista los equipos CPAP importados en OSCAR 20."""
    if not OSCAR_DB_PATH.exists():
        return json.dumps({"error": "Base de datos de OSCAR 20 no encontrada."})

    with get_db() as conn:
        rows = conn.execute(
            """SELECT m.brand, m.model, m.series, m.serial_number, m.model_number,
                      m.last_imported, p.name as perfil
               FROM machines m
               JOIN profiles p ON p.id = m.profile_id
               WHERE m.loader_name != 'Journal'"""
        ).fetchall()

    return json.dumps({
        "equipos": [dict(r) for r in rows]
    }, indent=2, ensure_ascii=False)


@mcp.tool()
def list_available_dates(limit: int = 30) -> str:
    """Lista las fechas con datos CPAP importados, de más reciente a más antigua.

    Args:
        limit: Cuántas fechas mostrar (default 30, máximo 365).
    """
    limit = min(limit, 365)
    if not OSCAR_DB_PATH.exists():
        return json.dumps({"error": "Base de datos de OSCAR 20 no encontrada."})

    with get_db() as conn:
        pid = get_profile_id(conn)
        rows = conn.execute(
            """SELECT date,
                      round(mask_on_hours, 2) as horas,
                      round(ahi, 2) as ahi,
                      is_compliant
               FROM daily_summaries
               WHERE profile_id = ?
               ORDER BY date DESC
               LIMIT ?""",
            (pid, limit)
        ).fetchall()

        total = conn.execute(
            "SELECT COUNT(*) as n FROM daily_summaries WHERE profile_id = ?", (pid,)
        ).fetchone()["n"]

    return json.dumps({
        "total_noches_importadas": total,
        "mostrando": len(rows),
        "fechas": [dict(r) for r in rows],
    }, indent=2, ensure_ascii=False)


@mcp.tool()
def get_daily_summary(date: str) -> str:
    """Resumen completo de una noche de CPAP.

    Args:
        date: Fecha en formato YYYY-MM-DD (ej: '2023-08-31')
    """
    if not OSCAR_DB_PATH.exists():
        return json.dumps({"error": "Base de datos de OSCAR 20 no encontrada."})

    try:
        datetime.strptime(date, "%Y-%m-%d")
    except ValueError:
        return json.dumps({"error": f"Formato inválido: '{date}'. Usá YYYY-MM-DD."})

    with get_db() as conn:
        pid = get_profile_id(conn)
        row = conn.execute(
            "SELECT * FROM daily_summaries WHERE profile_id = ? AND date = ?",
            (pid, date)
        ).fetchone()

    if not row:
        return json.dumps({
            "fecha": date,
            "datos_encontrados": False,
            "mensaje": "No hay datos para esa fecha. Verificá que importaste la SD."
        }, indent=2, ensure_ascii=False)

    d = dict(row)
    return json.dumps({
        "fecha": date,
        "datos_encontrados": True,
        "uso": {
            "horas_con_mascara": round_or_none(d["mask_on_hours"]),
            "horas_totales": round_or_none(d["total_hours"]),
            "cumple_4h": bool(d["is_compliant"]),
        },
        "eventos_respiratorios": {
            "ahi": round_or_none(d["ahi"]),
            "rdi": round_or_none(d["rdi"]),
            "obstructivos": d["obstructive_count"],
            "hipopneas": d["hypopnea_count"],
            "apneas_centrales": d["clear_airway_count"],
            "no_clasificados": d["unclassified_count"],
            "rera": d["rera_count"],
        },
        "presion_cmH2O": {
            "promedio": round_or_none(d["pressure_avg"]),
            "minima": round_or_none(d["pressure_min"]),
            "maxima": round_or_none(d["pressure_max"]),
            "percentil_95": round_or_none(d["pressure_95th"]),
        },
        "fuga_L_min": {
            "promedio": round_or_none(d["leak_total_avg"]),
            "percentil_95": round_or_none(d["leak_total_95th"]),
            "maxima": round_or_none(d["leak_total_max"]),
            "no_intencional_promedio": round_or_none(d["leak_unintentional_avg"]),
        },
        "oximetria": {
            "disponible": bool(d["has_oximetry"]),
            "spo2_promedio": round_or_none(d["spo2_avg"]),
            "spo2_minimo": round_or_none(d["spo2_min"]),
            "pulso_promedio": round_or_none(d["pulse_avg"]),
        } if d["has_oximetry"] else {"disponible": False},
        "sesiones": d["enabled_session_count"],
    }, indent=2, ensure_ascii=False)


@mcp.tool()
def analyze_therapy_trend(days: int = 7, end_date: Optional[str] = None) -> str:
    """Analiza la tendencia de terapia CPAP en los últimos N días.

    Calcula promedios de AHI, horas de uso, fuga y presión directamente
    desde la base de datos de OSCAR 20. Incluye detalle noche por noche.
    Útil para el seguimiento con la Dra. Chicharro.

    Args:
        days: Cuántos días analizar hacia atrás (default 7, máximo 365).
        end_date: Fecha final en YYYY-MM-DD (default: último registro disponible).
    """
    days = min(days, 365)
    if not OSCAR_DB_PATH.exists():
        return json.dumps({"error": "Base de datos de OSCAR 20 no encontrada."})

    with get_db() as conn:
        pid = get_profile_id(conn)

        if end_date:
            try:
                datetime.strptime(end_date, "%Y-%m-%d")
            except ValueError:
                return json.dumps({"error": f"Formato inválido: '{end_date}'. Usá YYYY-MM-DD."})
        else:
            row = conn.execute(
                "SELECT MAX(date) as last FROM daily_summaries WHERE profile_id = ?", (pid,)
            ).fetchone()
            end_date = row["last"] if row["last"] else None

        if not end_date:
            return json.dumps({"error": "No hay datos en la base de datos."})

        rows = conn.execute(
            """SELECT date, mask_on_hours, ahi, rdi,
                      pressure_avg, pressure_95th,
                      leak_total_avg, leak_total_95th,
                      is_compliant,
                      obstructive_count, hypopnea_count, clear_airway_count
               FROM daily_summaries
               WHERE profile_id = ? AND date <= ?
               ORDER BY date DESC
               LIMIT ?""",
            (pid, end_date, days)
        ).fetchall()

    if not rows:
        return json.dumps({"error": "Sin datos en el período seleccionado."})

    data = [dict(r) for r in rows]

    def avg(key):
        vals = [r[key] for r in data if r[key] is not None]
        return round(sum(vals) / len(vals), 2) if vals else None

    def median(key):
        vals = sorted(r[key] for r in data if r[key] is not None)
        if not vals:
            return None
        mid = len(vals) // 2
        return round(vals[mid] if len(vals) % 2 else (vals[mid - 1] + vals[mid]) / 2, 2)

    def max_val(key):
        vals = [r[key] for r in data if r[key] is not None]
        return round(max(vals), 2) if vals else None

    def min_val(key):
        vals = [r[key] for r in data if r[key] is not None]
        return round(min(vals), 2) if vals else None

    compliant = sum(1 for r in data if r["is_compliant"])
    ahi_avg = avg("ahi")
    horas_avg = avg("mask_on_hours")

    interpretacion = []
    if ahi_avg is not None:
        if ahi_avg < 5:
            interpretacion.append(f"AHI residual {ahi_avg} excelente (objetivo <5).")
        elif ahi_avg < 10:
            interpretacion.append(f"AHI residual {ahi_avg} aceptable pero mejorable.")
        else:
            interpretacion.append(f"AHI residual {ahi_avg} elevado - revisar con Dra. Chicharro.")

    if horas_avg is not None:
        if horas_avg >= 4:
            interpretacion.append(f"Uso promedio {horas_avg}h cumple criterio (>4h).")
        else:
            interpretacion.append(f"Uso promedio {horas_avg}h por debajo de la meta mínima de 4h.")

    return json.dumps({
        "periodo": {
            "desde": data[-1]["date"],
            "hasta": data[0]["date"],
            "noches_analizadas": len(data),
            "noches_compliant": compliant,
            "porcentaje_compliance": round(compliant / len(data) * 100, 1),
        },
        "ahi_residual": {
            "promedio": ahi_avg,
            "mediana": median("ahi"),
            "minimo": min_val("ahi"),
            "maximo": max_val("ahi"),
        },
        "horas_uso": {
            "promedio": horas_avg,
            "mediana": median("mask_on_hours"),
            "minimo": min_val("mask_on_hours"),
            "maximo": max_val("mask_on_hours"),
        },
        "presion_cmH2O": {
            "promedio_avg": avg("pressure_avg"),
            "p95_avg": avg("pressure_95th"),
        },
        "fuga_L_min": {
            "promedio": avg("leak_total_avg"),
            "p95_avg": avg("leak_total_95th"),
        },
        "interpretacion": " ".join(interpretacion),
        "detalle_por_noche": [
            {
                "fecha": r["date"],
                "horas": round_or_none(r["mask_on_hours"]),
                "ahi": round_or_none(r["ahi"]),
                "presion_95": round_or_none(r["pressure_95th"]),
                "fuga_avg": round_or_none(r["leak_total_avg"]),
                "cumple_4h": bool(r["is_compliant"]),
            }
            for r in data
        ],
    }, indent=2, ensure_ascii=False)


@mcp.tool()
def get_bmc_g2s_config_reference() -> str:
    """Referencia rápida de la configuración óptima del BMC G2S C20."""
    return json.dumps({
        "equipo": "BMC G2S C20",
        "modo": "CPAP (presión fija)",
        "presion_cmH2O": 6.5,
        "RESlex": "Nivel 3 (máximo)",
        "ramp_minutos": 40,
        "ramp_presion_inicial_cmH2O": 4.0,
        "humidificador_nivel": 4,
        "tubo": "22mm",
        "mascara_tipo_configurado": "Oronasal/full face",
        "auto_off": "Activado",
        "delay": "Activado (protege humidificador)",
        "manual_P": "0.0 - dejar deshabilitado",
        "notas_clinicas": [
            "Presión basada en titulación 2023 (mediana 5-6, P95 6.5)",
            "RESlex en máximo resuelve sensación de sofocación previa",
            "Tipo máscara correcto en device settings es crítico para leak compensation"
        ]
    }, indent=2, ensure_ascii=False)


# ============================================================
# ARRANQUE
# ============================================================

if __name__ == "__main__":
    mcp.run()

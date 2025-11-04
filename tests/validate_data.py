#!/usr/bin/env python3
# ================================================================
# 🩺 validate_data.py - Interoperabilidad en Salud FHIR
# ================================================================

import psycopg2
import pandas as pd
import matplotlib.pyplot as plt
import os
from datetime import datetime

# 📁 Crear carpeta reports si no existe
os.makedirs("reports", exist_ok=True)

# 📅 Timestamp para el nombre del reporte
timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M")
report_path = f"reports/ge_report_{timestamp}.html"

# 🐘 Conexión a PostgreSQL
conn = psycopg2.connect(
    host="postgres",   # Cambia a "localhost" si lo ejecutas fuera del contenedor
    port="5432",
    dbname="interop_db",
    user="postgres",
    password="postgres",
    options="-c search_path=hcd,public"
)

# ✨ Función auxiliar para ejecutar queries y devolver DataFrame
def query_df(sql):
    return pd.read_sql_query(sql, conn)

# 📊 Diccionario de validaciones
validations = {
    "usuario": {
        "sql": "SELECT * FROM usuario;",
        "tests": [
            ("documento_id uniqueness", "SELECT documento_id, COUNT(*) FROM usuario GROUP BY documento_id HAVING COUNT(*) > 1;"),
            ("sexo domain", "SELECT DISTINCT sexo FROM usuario WHERE sexo NOT IN ('M','F','Intersexual');"),
            # Nueva regla 1: fecha_nacimiento no puede ser futura
            ("edad coherente", "SELECT documento_id, fecha_nacimiento FROM usuario WHERE fecha_nacimiento > CURRENT_DATE;")
        ]
    },
    "atencion": {
        "sql": "SELECT * FROM atencion;",
        "tests": [
            ("FK usuario", "SELECT a.documento_id FROM atencion a LEFT JOIN usuario u ON a.documento_id=u.documento_id WHERE u.documento_id IS NULL;"),
            # Nueva regla 2: fecha_triage >= fecha_ingreso
            ("fecha_triage válida", "SELECT atencion_id, fecha_ingreso, fecha_triage FROM atencion WHERE fecha_triage IS NOT NULL AND fecha_triage < fecha_ingreso;")
        ]
    },
    "diagnostico": {
        "sql": "SELECT * FROM diagnostico;",
        "tests": [
            ("FK atencion", "SELECT d.atencion_id FROM diagnostico d LEFT JOIN atencion a ON d.atencion_id=a.atencion_id WHERE a.atencion_id IS NULL;")
        ]
    },
    "tecnologia_salud": {
        "sql": "SELECT * FROM tecnologia_salud;",
        "tests": [
            ("FK atencion", "SELECT t.atencion_id FROM tecnologia_salud t LEFT JOIN atencion a ON t.atencion_id=a.atencion_id WHERE a.atencion_id IS NULL;"),
            # Nueva regla 3: si hay medicamento, debe haber dosis
            ("dosis presente con medicamento", "SELECT tecnologia_id, descripcion_medicamento FROM tecnologia_salud WHERE descripcion_medicamento IS NOT NULL AND (dosis IS NULL OR dosis='');")
        ]
    },
    "egreso": {
        "sql": "SELECT * FROM egreso;",
        "tests": [
            ("FK atencion", "SELECT e.atencion_id FROM egreso e LEFT JOIN atencion a ON e.atencion_id=a.atencion_id WHERE a.atencion_id IS NULL;")
        ]
    }
}

# 📈 Reporte HTML
html = f"""
<html>
<head>
<title>Data Quality Report - {timestamp}</title>
<style>
body {{ font-family: Arial, sans-serif; margin: 20px; }}
h1 {{ color: #2F4F4F; }}
table {{ border-collapse: collapse; width: 100%; margin-bottom: 20px; }}
th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
th {{ background-color: #2F4F4F; color: white; }}
.warning {{ color: red; font-weight: bold; }}
</style>
</head>
<body>
<h1>📊 Data Quality Report</h1>
<p><b>Generated:</b> {timestamp}</p>
"""

print("🔎 Ejecutando validaciones de datos...\n")

# 🧪 Validaciones por tabla
for table, info in validations.items():
    df = query_df(info["sql"])
    html += f"<h2>📁 Tabla: {table}</h2>"
    html += f"<p>Total registros: <b>{len(df)}</b></p>"

    html += df.describe(include='all').to_html(classes="table table-striped")

    for name, test_sql in info["tests"]:
        result = query_df(test_sql)
        if not result.empty:
            print(f"⚠️ Advertencia: {name} - {len(result)} filas problemáticas en {table}")
            html += f"<p class='warning'>⚠️ {name}: {len(result)} filas problemáticas.</p>"
            html += result.to_html()
        else:
            print(f"✅ OK: {name}")
            html += f"<p>✅ {name}: sin problemas detectados.</p>"

    non_null_counts = df.count()
    plt.figure(figsize=(8, 4))
    non_null_counts.plot(kind='bar', title=f"Non-null counts - {table}")
    plt.tight_layout()
    img_path = f"reports/{table}_non_null_{timestamp}.png"
    plt.savefig(img_path)
    plt.close()
    html += f'<img src="{img_path}" alt="Non-null counts - {table}" style="width:100%"><br>'

html += "</body></html>"

with open(report_path, "w", encoding="utf-8") as f:
    f.write(html)

conn.close()

print("\n✅ Validación completada.")
print(f"📁 Reporte generado en: {report_path}")

from pathlib import Path
import textwrap

import duckdb
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
from matplotlib.patches import Rectangle


ROOT_DIR = Path(__file__).resolve().parents[1]
SCRIPT_DIR = Path(__file__).resolve().parent
DW_DIR = ROOT_DIR / "data_lake" / "003gold" / "dw_exports"
OUTPUT_DIR = SCRIPT_DIR

FACT = DW_DIR / "fact_aduana_item.parquet"
DIM_FECHA = DW_DIR / "dim_fecha.parquet"
DIM_PAIS = DW_DIR / "dim_pais.parquet"
DIM_PRODUCTO = DW_DIR / "dim_producto.parquet"
DIM_ADUANA = DW_DIR / "dim_aduana.parquet"
DIM_OPERACION = DW_DIR / "dim_operacion.parquet"

BLUE = "#1688f7"
TEXT = "#262626"
MUTED = "#666666"
GRID = "#d9d9d9"
BORDER = "#eeeeee"

MONTHS = [
    "ENERO", "FEBRERO", "MARZO", "ABRIL",
    "MAYO", "JUNIO", "JULIO", "AGOSTO",
    "SEPTIEMBRE", "OCTUBRE", "NOVIEMBRE", "DICIEMBRE",
]


def read_sql(con, query):
    return con.execute(query).fetchdf()


def format_powerbi_number(value):
    value = float(value or 0)
    if abs(value) >= 1_000_000_000:
        text = f"{value / 1_000_000_000:,.2f} mil M"
    elif abs(value) >= 1_000_000:
        text = f"{value / 1_000_000:,.0f} mill."
    elif abs(value) >= 1_000:
        text = f"{value / 1_000:,.0f} mil"
    else:
        text = f"{value:,.2f}"
    return text.replace(",", "X").replace(".", ",").replace("X", ".")


def format_money(value):
    return "$" + format_powerbi_number(value)


def shorten(text, max_len=26):
    text = str(text)
    if len(text) <= max_len:
        return text
    return text[: max_len - 3] + "..."


def style_axis(ax):
    ax.set_facecolor("white")
    ax.grid(axis="x", color=GRID, linewidth=0.8, linestyle=":")
    ax.set_axisbelow(True)
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.tick_params(colors=MUTED, labelsize=8)
    ax.xaxis.label.set_color(TEXT)
    ax.yaxis.label.set_color(TEXT)


def powerbi_axis_formatter(value, _position):
    return format_powerbi_number(value)


def add_card(fig, x, y, w, h, value, label):
    ax = fig.add_axes([x, y, w, h])
    ax.axis("off")
    ax.add_patch(Rectangle((0, 0), 1, 1, facecolor="white", edgecolor=BORDER, linewidth=1))
    ax.text(0.06, 0.62, value, fontsize=18, fontweight="bold", color=TEXT, va="center")
    ax.text(0.06, 0.38, label, fontsize=9, color=MUTED, va="center")
    return ax


def add_month_filter(fig, x, y, w, h, columns=3):
    ax = fig.add_axes([x, y, w, h])
    ax.axis("off")
    ax.text(0, 1.05, "Filtro Mensual", fontsize=8, color=TEXT, va="bottom")
    rows = 4 if columns == 3 else 6
    cell_w = 1 / columns
    cell_h = 1 / rows
    for i, month in enumerate(MONTHS):
        row = i % rows
        col = i // rows
        left = col * cell_w + 0.01
        bottom = 1 - (row + 1) * cell_h + 0.01
        ax.add_patch(
            Rectangle(
                (left, bottom),
                cell_w - 0.02,
                cell_h - 0.02,
                facecolor="#eeeeee",
                edgecolor="#999999",
                linewidth=0.8,
            )
        )
        ax.text(left + (cell_w - 0.02) / 2, bottom + (cell_h - 0.02) / 2, month, ha="center", va="center", fontsize=7, color=MUTED)
    return ax


def add_barh(ax, df, category_col, value_col, title, xlabel, ylabel):
    data = df.copy()
    data[category_col] = data[category_col].map(shorten)
    data = data.sort_values(value_col, ascending=True)
    ax.barh(data[category_col], data[value_col], color=BLUE)
    ax.set_title(title, loc="left", fontsize=10, color=TEXT, pad=8)
    ax.set_xlabel(xlabel, fontsize=8)
    ax.set_ylabel(ylabel, fontsize=8)
    style_axis(ax)
    ax.xaxis.set_major_formatter(FuncFormatter(powerbi_axis_formatter))


def add_line(ax, df, value_col, title, ylabel):
    ax.plot(df["anio_mes"], df[value_col], color=BLUE, linewidth=2)
    ax.set_title(title, loc="left", fontsize=10, color=TEXT, pad=8)
    ax.set_xlabel("anio_mes", fontsize=8)
    ax.set_ylabel(ylabel, fontsize=8)
    ax.tick_params(axis="x", rotation=35)
    style_axis(ax)
    ax.yaxis.set_major_formatter(FuncFormatter(powerbi_axis_formatter))


def create_base_views(con):
    con.execute(f"CREATE OR REPLACE VIEW fact AS SELECT * FROM read_parquet('{FACT.as_posix()}')")
    con.execute(f"CREATE OR REPLACE VIEW dim_fecha AS SELECT * FROM read_parquet('{DIM_FECHA.as_posix()}')")
    con.execute(f"CREATE OR REPLACE VIEW dim_pais AS SELECT * FROM read_parquet('{DIM_PAIS.as_posix()}')")
    con.execute(f"CREATE OR REPLACE VIEW dim_producto AS SELECT * FROM read_parquet('{DIM_PRODUCTO.as_posix()}')")
    con.execute(f"CREATE OR REPLACE VIEW dim_aduana AS SELECT * FROM read_parquet('{DIM_ADUANA.as_posix()}')")
    con.execute(f"CREATE OR REPLACE VIEW dim_operacion AS SELECT * FROM read_parquet('{DIM_OPERACION.as_posix()}')")


def load_data():
    con = duckdb.connect(":memory:")
    create_base_views(con)

    kpis = read_sql(
        con,
        """
        SELECT
            SUM(fob_usd) AS total_fob_usd,
            SUM(kilo_bruto) AS total_kilo_bruto,
            SUM(kilo_neto) AS total_kilo_neto,
            COUNT(DISTINCT despacho_cifrado) AS total_despachos,
            COUNT(*) AS total_items,
            SUM(fob_usd) / NULLIF(SUM(cantidad_estadistica), 0) AS precio_unitario_promedio
        FROM fact
        """,
    ).iloc[0]

    mensual = read_sql(
        con,
        """
        SELECT
            CAST(f.anio_archivo AS VARCHAR) || '-' || LPAD(CAST(f.mes_numero_archivo AS VARCHAR), 2, '0') AS anio_mes,
            f.mes_numero_archivo AS mes_numero,
            SUM(f.fob_usd) AS total_fob_usd,
            SUM(f.kilo_neto) AS total_kilo_neto,
            COUNT(DISTINCT f.despacho_cifrado) AS total_despachos
        FROM fact f
        WHERE f.anio_archivo = 2025
        GROUP BY 1, 2
        ORDER BY 2
        """,
    )

    pais_fob = read_sql(
        con,
        """
        SELECT p.descripcion_pais, SUM(f.fob_usd) AS total_fob_usd
        FROM fact f
        JOIN dim_pais p ON f.id_pais_origen = p.id_pais
        GROUP BY p.descripcion_pais
        ORDER BY total_fob_usd DESC
        LIMIT 10
        """,
    )

    pais_kilo = read_sql(
        con,
        """
        SELECT p.descripcion_pais, SUM(f.kilo_neto) AS total_kilo_neto
        FROM fact f
        JOIN dim_pais p ON f.id_pais_origen = p.id_pais
        GROUP BY p.descripcion_pais
        ORDER BY total_kilo_neto DESC
        LIMIT 10
        """,
    )

    producto_fob = read_sql(
        con,
        """
        SELECT p.mercaderia_referencial, SUM(f.fob_usd) AS total_fob_usd
        FROM fact f
        JOIN dim_producto p ON f.id_producto = p.id_producto
        GROUP BY p.mercaderia_referencial
        ORDER BY total_fob_usd DESC
        LIMIT 10
        """,
    )

    producto_kilo = read_sql(
        con,
        """
        SELECT p.mercaderia_referencial, SUM(f.kilo_neto) AS total_kilo_neto
        FROM fact f
        JOIN dim_producto p ON f.id_producto = p.id_producto
        GROUP BY p.mercaderia_referencial
        ORDER BY total_kilo_neto DESC
        LIMIT 10
        """,
    )

    aduana_fob = read_sql(
        con,
        """
        SELECT a.aduana, SUM(f.fob_usd) AS total_fob_usd
        FROM fact f
        JOIN dim_aduana a ON f.id_aduana = a.id_aduana
        GROUP BY a.aduana
        ORDER BY total_fob_usd DESC
        LIMIT 10
        """,
    )

    aduana_kilo = read_sql(
        con,
        """
        SELECT a.aduana, SUM(f.kilo_neto) AS total_kilo_neto
        FROM fact f
        JOIN dim_aduana a ON f.id_aduana = a.id_aduana
        GROUP BY a.aduana
        ORDER BY total_kilo_neto DESC
        LIMIT 10
        """,
    )

    con.close()
    return {
        "kpis": kpis,
        "mensual": mensual,
        "pais_fob": pais_fob,
        "pais_kilo": pais_kilo,
        "producto_fob": producto_fob,
        "producto_kilo": producto_kilo,
        "aduana_fob": aduana_fob,
        "aduana_kilo": aduana_kilo,
    }


def add_common_kpis(fig, kpis, include_kilo_bruto=True):
    cards = [
        (format_powerbi_number(kpis["total_fob_usd"]), "Total FOB USD"),
        (format_powerbi_number(kpis["total_kilo_neto"]), "Total Kilo Neto"),
        (format_powerbi_number(kpis["total_despachos"]), "Total Despachos"),
        (format_powerbi_number(kpis["total_items"]), "Total Items"),
    ]
    if include_kilo_bruto:
        cards.insert(1, (format_powerbi_number(kpis["total_kilo_bruto"]), "Total Kilo Bruto"))
    start_x = 0.02
    width = 0.16 if include_kilo_bruto else 0.18
    gap = 0.015
    for i, (value, label) in enumerate(cards):
        add_card(fig, start_x + i * (width + gap), 0.72, width, 0.22, value, label)


def save_dashboard(fig, filename):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUTPUT_DIR / filename
    fig.savefig(path, dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"[OK] {path}")


def dashboard_resumen(data):
    fig = plt.figure(figsize=(14, 8), facecolor="white")
    add_common_kpis(fig, data["kpis"], include_kilo_bruto=True)
    ax_line = fig.add_axes([0.07, 0.12, 0.53, 0.42])
    add_line(ax_line, data["mensual"], "total_fob_usd", "Evolucion mensual FOB USD", "Total FOB USD")
    add_month_filter(fig, 0.70, 0.17, 0.25, 0.36, columns=2)
    save_dashboard(fig, "01_resumen_ejecutivo.png")


def dashboard_evolucion(data):
    fig = plt.figure(figsize=(14, 8), facecolor="white")
    add_common_kpis(fig, data["kpis"], include_kilo_bruto=False)
    ax1 = fig.add_axes([0.06, 0.43, 0.88, 0.22])
    add_line(ax1, data["mensual"], "total_fob_usd", "Evolucion mensual FOB USD", "Total FOB USD")
    ax2 = fig.add_axes([0.06, 0.12, 0.42, 0.22])
    add_line(ax2, data["mensual"], "total_kilo_neto", "Evolucion mensual kilo neto", "Total Kilo Neto")
    ax3 = fig.add_axes([0.56, 0.12, 0.38, 0.22])
    add_line(ax3, data["mensual"], "total_despachos", "Evolucion mensual de despachos", "Total Despachos")
    save_dashboard(fig, "02_evolucion_temporal.png")


def dashboard_pais(data):
    fig = plt.figure(figsize=(14, 8), facecolor="white")
    add_common_kpis(fig, data["kpis"], include_kilo_bruto=False)
    add_month_filter(fig, 0.72, 0.75, 0.24, 0.18, columns=3)
    ax1 = fig.add_axes([0.08, 0.10, 0.42, 0.48])
    add_barh(ax1, data["pais_fob"], "descripcion_pais", "total_fob_usd", "Top 10 paises por FOB USD", "Total FOB USD", "descripcion_pais")
    ax2 = fig.add_axes([0.58, 0.10, 0.36, 0.48])
    add_barh(ax2, data["pais_kilo"], "descripcion_pais", "total_kilo_neto", "Top 10 paises por kilo neto", "Total Kilo Neto", "descripcion_pais")
    save_dashboard(fig, "03_analisis_pais.png")


def dashboard_producto(data):
    fig = plt.figure(figsize=(14, 8), facecolor="white")
    kpis = data["kpis"]
    add_card(fig, 0.03, 0.76, 0.18, 0.17, format_powerbi_number(kpis["total_fob_usd"]), "Total FOB USD")
    add_card(fig, 0.28, 0.76, 0.18, 0.17, format_powerbi_number(kpis["total_despachos"]), "Total Despachos")
    add_card(fig, 0.50, 0.76, 0.13, 0.17, format_powerbi_number(kpis["total_items"]), "Total Items")
    add_card(fig, 0.03, 0.58, 0.18, 0.17, format_powerbi_number(kpis["total_kilo_neto"]), "Total Kilo Neto")
    add_card(fig, 0.28, 0.58, 0.18, 0.17, format_money(kpis["precio_unitario_promedio"]), "Precio Unitario Promedio")
    add_month_filter(fig, 0.70, 0.64, 0.24, 0.25, columns=3)
    ax1 = fig.add_axes([0.08, 0.10, 0.38, 0.34])
    add_barh(ax1, data["producto_fob"], "mercaderia_referencial", "total_fob_usd", "Top 10 productos por FOB USD", "Total FOB USD", "mercaderia_referencial")
    ax2 = fig.add_axes([0.56, 0.10, 0.38, 0.34])
    add_barh(ax2, data["producto_kilo"], "mercaderia_referencial", "total_kilo_neto", "Top 10 productos por kilo neto", "Total Kilo Neto", "mercaderia_referencial")
    save_dashboard(fig, "04_analisis_producto.png")


def dashboard_aduana(data):
    fig = plt.figure(figsize=(14, 8), facecolor="white")
    kpis = data["kpis"]
    add_card(fig, 0.03, 0.76, 0.20, 0.17, format_powerbi_number(kpis["total_fob_usd"]), "Total FOB USD")
    add_card(fig, 0.30, 0.76, 0.18, 0.17, format_powerbi_number(kpis["total_despachos"]), "Total Despachos")
    add_card(fig, 0.51, 0.76, 0.18, 0.17, format_money(kpis["precio_unitario_promedio"]), "Precio Unitario Promedio")
    add_card(fig, 0.03, 0.58, 0.20, 0.17, format_powerbi_number(kpis["total_kilo_neto"]), "Total Kilo Neto")
    add_card(fig, 0.30, 0.58, 0.14, 0.17, format_powerbi_number(kpis["total_items"]), "Total Items")
    add_month_filter(fig, 0.72, 0.66, 0.23, 0.24, columns=3)
    ax1 = fig.add_axes([0.08, 0.10, 0.39, 0.36])
    add_barh(ax1, data["aduana_fob"], "aduana", "total_fob_usd", "Total FOB USD por aduana", "Total FOB USD", "aduana")
    ax2 = fig.add_axes([0.57, 0.10, 0.37, 0.36])
    add_barh(ax2, data["aduana_kilo"], "aduana", "total_kilo_neto", "Total Kilo Neto por aduana", "Total Kilo Neto", "aduana")
    save_dashboard(fig, "05_analisis_aduana.png")


def main():
    print("=" * 80)
    print("GENERACION DE DASHBOARDS ESTATICOS - ADUANA BI")
    print("=" * 80)
    missing = [p for p in [FACT, DIM_FECHA, DIM_PAIS, DIM_PRODUCTO, DIM_ADUANA, DIM_OPERACION] if not p.exists()]
    if missing:
        names = "\n".join(str(p) for p in missing)
        raise FileNotFoundError(f"Faltan archivos parquet:\n{names}")

    data = load_data()
    dashboard_resumen(data)
    dashboard_evolucion(data)
    dashboard_pais(data)
    dashboard_producto(data)
    dashboard_aduana(data)
    print("=" * 80)
    print(f"Imagenes generadas en: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()

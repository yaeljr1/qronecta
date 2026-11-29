"""
Página web del proyecto "Sistema de análisis de movilidad y transporte público en Querétaro".
Autor: Javier Yael Narváez Olguín

Para abrirla en tu computadora, desde la carpeta del proyecto:
    streamlit run app/app.py
"""
import base64
import json
import math
from pathlib import Path

import branca.colormap as bcm
import folium
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

DATOS = Path(__file__).parent / "datos"

# colores de la página (fondo negro, estilo minimalista)
NEGRO = "#000000"
BLANCO = "#f5f5f5"
GRIS_TEXTO = "#a3a3a3"
GRIS_UI = "#2c2c2c"
AZUL = "#2f80ed"          # color principal para los datos
AZUL_CLARO = "#9cc7ff"
ROJO = "#ff5a5f"
FUENTE = "Inter, 'Helvetica Neue', Arial, sans-serif"

VERSION_MAPAS = 7            # si cambio el diseño de los mapas, subo este número para que se vuelvan a generar
COBERTURA_BAJA = 25          # % de área a 500 m de una parada
PASADAS_FRECUENTE = 60       # camiones al día (más o menos uno cada 15 minutos)
POB_MIN_MAPA = 500           # en el mapa solo marco en rojo zonas con al menos esta población

# datos del autor (llena los links si quieres que aparezcan en la sección "Sobre mí")
AUTOR = "Javier Yael Narváez Olguín"
CARRERA = "TSU en Datos e Inteligencia Artificial"
UNIVERSIDAD = "Universidad Politécnica de Querétaro"
GITHUB = ""        # por ejemplo: "https://github.com/tu-usuario"
LINKEDIN = ""      # por ejemplo: "https://www.linkedin.com/in/tu-usuario"
CORREO = ""        # por ejemplo: "tu-correo@ejemplo.com"

# mapas de fondo
MAPA_OSCURO = "https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{z}/{y}/{x}"
NOMBRES_OSCURO = ("https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Reference/"
                  "MapServer/tile/{z}/{y}/{x}")
ATRIBUCION_ESRI = "Esri, HERE, Garmin, © OpenStreetMap"

st.set_page_config(
    page_title="Qronecta | Rutas que conectan, zonas que esperan",
    page_icon="🚌",
    layout="wide",
)

# ------------------------------------------------------------------ estilos
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@200;300;400;500;600&family=Playfair+Display:wght@400;500&display=swap');

    .stApp {background: #000000;}
    [data-testid="stHeader"] {background: rgba(0,0,0,0);}
    .block-container {padding-top: 1rem; padding-bottom: 3rem; max-width: 1400px;}
    .stApp p, .stApp li, .stApp label, .stMarkdown, .stApp td, .stApp th {font-family: Inter, sans-serif;}
    .stApp p, .stApp li {color: #d4d4d4; font-weight: 300; line-height: 1.65;}
    .stApp strong, .stApp b {font-weight: 600; color: #ffffff;}
    h1, h2, h3, h4 {font-family: 'Playfair Display', Georgia, serif !important; font-weight: 400 !important;
                    color: #ffffff !important; letter-spacing: 0.01em;}

    /* portada */
    .hero {position: relative; min-height: 560px; border-radius: 4px; overflow: hidden; padding: 70px 64px;
           display: flex; flex-direction: column; justify-content: flex-end; background-color: #000;
           background-size: cover; background-position: center; margin-bottom: 8px;}
    .kicker {font-family: Inter, sans-serif; font-size: 0.75rem; letter-spacing: 0.32em; text-transform: uppercase;
             color: #a3a3a3; margin-bottom: 18px;}
    .hero h1 {font-size: 3.9rem !important; line-height: 1.05; margin: 0 0 22px 0; padding: 0; max-width: 760px;}
    .hero p {font-size: 1.15rem; color: #cfcfcf; max-width: 560px; margin: 0 0 40px 0;}
    .hero-datos {display: flex; gap: 56px; flex-wrap: wrap; border-top: 1px solid rgba(255,255,255,0.18);
                 padding-top: 24px; max-width: 760px;}
    .hero-datos .valor {font-family: Inter, sans-serif; font-size: 2.2rem; font-weight: 200; color: #fff; line-height: 1;}
    .hero-datos .etiqueta {font-family: Inter, sans-serif; font-size: 0.7rem; letter-spacing: 0.22em;
                           text-transform: uppercase; color: #a3a3a3; margin-top: 8px;}

    /* títulos de sección */
    .seccion {margin: 56px 0 22px 0;}
    .seccion .kicker {margin-bottom: 10px;}
    .seccion h2 {font-size: 2.3rem !important; margin: 0 !important; padding: 0 !important;}
    .seccion p {color: #a3a3a3; max-width: 760px; margin-top: 10px;}

    /* tarjetas de números */
    .tarjeta {border-top: 1px solid #3a3a3a; padding: 22px 4px 18px 0; min-height: 150px; margin-bottom: 10px;}
    .tarjeta .numero {font-family: Inter, sans-serif; font-size: 2.7rem; font-weight: 200; color: #ffffff; line-height: 1.05;}
    .tarjeta .numero.chico {font-size: clamp(1.3rem, 2.1vw, 1.85rem); padding-top: 10px; white-space: nowrap;}
    .tarjeta.alerta .numero {color: #ff5a5f;}
    .tarjeta .texto {font-family: Inter, sans-serif; font-size: 0.72rem; letter-spacing: 0.16em; text-transform: uppercase;
                     color: #a3a3a3; margin-top: 12px; line-height: 1.6;}

    /* hallazgos */
    .hallazgo {display: flex; gap: 28px; align-items: flex-start; padding: 26px 0; border-top: 1px solid #262626;}
    .hallazgo .num {font-family: Inter, sans-serif; font-size: 2rem; font-weight: 200; color: #2f80ed; min-width: 56px;
                    line-height: 1;}
    .hallazgo.alerta .num {color: #ff5a5f;}
    .hallazgo .texto {font-family: Inter, sans-serif; color: #d4d4d4; font-size: 1.05rem; font-weight: 300; line-height: 1.7;}
    .hallazgo .texto b {color: #ffffff; font-weight: 600;}

    /* personitas */
    .personas {display: flex; gap: 8px; flex-wrap: wrap; margin: 10px 0 12px 0;}
    .leyenda-personas {font-family: Inter, sans-serif; font-size: 0.8rem; letter-spacing: 0.08em; color: #a3a3a3;}
    .punto {display: inline-block; width: 9px; height: 9px; border-radius: 50%; margin: 0 6px 0 16px;}

    /* barras finas */
    .barra-titulo {display: flex; justify-content: space-between; font-family: Inter, sans-serif; font-size: 0.78rem;
                   letter-spacing: 0.12em; text-transform: uppercase; color: #a3a3a3; margin-bottom: 8px;}
    .barra-titulo .pct {color: #ffffff; font-size: 1.1rem; letter-spacing: 0; font-weight: 300;}
    .barra-fondo {background: #262626; height: 4px; width: 100%; margin-bottom: 26px;}
    .barra-relleno {height: 4px;}

    /* leyenda del mapa */
    .chips {display: flex; flex-wrap: wrap; gap: 22px; margin: 4px 0 16px 0; font-family: Inter, sans-serif;
            font-size: 0.78rem; letter-spacing: 0.06em; color: #bdbdbd;}
    .chip {display: flex; align-items: center; gap: 8px;}
    .muestra {display: inline-block; width: 14px; height: 14px; border-radius: 2px;}

    iframe {border-radius: 4px;}

    /* etiqueta de ruta */
    .pastilla {display: inline-block; padding: 6px 18px; border-radius: 2px; font-family: Inter, sans-serif;
               font-weight: 600; font-size: 1.2rem; color: #111; margin-right: 14px; letter-spacing: 0.04em;}
    .nombre-ruta {font-family: 'Playfair Display', serif; font-size: 1.6rem; color: #fff;}

    /* pasos del proyecto */
    .paso {border-top: 1px solid #3a3a3a; padding: 20px 6px 10px 0; min-height: 190px;}
    .paso .numero-paso {font-family: Inter, sans-serif; font-size: 2.2rem; font-weight: 200; color: #2f80ed; line-height: 1;}
    .paso .titulo {font-family: Inter, sans-serif; font-size: 0.78rem; letter-spacing: 0.2em; text-transform: uppercase;
                   color: #ffffff; margin: 14px 0 10px 0;}
    .paso .texto {font-family: Inter, sans-serif; font-size: 0.92rem; font-weight: 300; color: #a3a3a3; line-height: 1.6;}

    .pie {font-family: Inter, sans-serif; color: #6b6b6b; font-size: 0.72rem; letter-spacing: 0.2em;
          text-transform: uppercase; text-align: center; margin-top: 80px; padding-top: 26px; border-top: 1px solid #262626;}

    /* menú de secciones (radio con estilo de pestañas) */
    div[role="radiogroup"] {gap: 34px; border-bottom: 1px solid #262626; padding: 6px 0 0 0; margin-bottom: 8px;}
    div[role="radiogroup"] [data-baseweb="radio"] > div:first-child {display: none;}
    div[role="radiogroup"] [data-baseweb="radio"] {padding-bottom: 12px; margin: 0; cursor: pointer;
                                                   border-bottom: 1px solid transparent;}
    div[role="radiogroup"] [data-baseweb="radio"] p {font-family: Inter, sans-serif; font-size: 0.8rem !important;
                                                     letter-spacing: 0.2em; text-transform: uppercase; color: #a3a3a3;}
    div[role="radiogroup"] [data-baseweb="radio"]:has(input:checked) {border-bottom: 1px solid #ffffff;}
    div[role="radiogroup"] [data-baseweb="radio"]:has(input:checked) p {color: #ffffff;}
    div[role="radiogroup"] [data-baseweb="radio"]:hover p {color: #ffffff;}

    /* pestañas */
    [data-baseweb="tab-list"] {gap: 28px; border-bottom: 1px solid #262626;}
    button[data-baseweb="tab"] p {font-family: Inter, sans-serif; font-size: 0.8rem !important; letter-spacing: 0.2em;
                                  text-transform: uppercase; font-weight: 400; color: #a3a3a3;}
    button[data-baseweb="tab"][aria-selected="true"] p {color: #ffffff;}
    [data-baseweb="tab-highlight"] {background-color: #ffffff !important; height: 1px !important;}

    /* expanders y tablas más discretos */
    [data-testid="stExpander"] details {border: none; border-top: 1px solid #262626; border-radius: 0;}
    </style>
    """,
    unsafe_allow_html=True,
)


# ------------------------------------------------------------------ datos
@st.cache_data
def cargar_datos():
    paradas = pd.read_csv(DATOS / "paradas.csv", dtype={"stop_id": str, "cvegeo_ageb": str, "cve_mun": str})
    rutas = pd.read_csv(DATOS / "rutas.csv", dtype={"route_id": str, "clave": str})
    recorridos = pd.read_csv(DATOS / "recorridos.csv", dtype={"route_id": str})
    municipios = pd.read_csv(DATOS / "municipios.csv")
    ageb_geo = json.loads((DATOS / "ageb.geojson").read_text(encoding="utf-8"))
    mun_geo = json.loads((DATOS / "municipios.geojson").read_text(encoding="utf-8"))
    ageb = pd.DataFrame([f["properties"] for f in ageb_geo["features"]])
    ageb["localidad"] = ageb["localidad"].fillna("")
    paradas["localidad"] = paradas["localidad"].fillna("")
    return paradas, rutas, recorridos, municipios, ageb, ageb_geo, mun_geo


paradas, rutas, recorridos, municipios, ageb, ageb_geo, mun_geo = cargar_datos()

# números principales
pob_total = ageb["poblacion"].sum()
pob_cubierta = ageb["pob_cubierta"].sum()
pct_cubierta = pob_cubierta / pob_total * 100
pct_frecuente = (ageb["poblacion"] * ageb["cobertura_frec_pct"] / 100).sum() / pob_total * 100
deficit = ageb[(ageb["cobertura_pct"] < COBERTURA_BAJA) & (ageb["poblacion"] > 0)].sort_values(
    "poblacion", ascending=False)
municipios["sin_cobertura"] = municipios["poblacion_urbana"] - municipios["pob_cubierta"]


@st.cache_data
def parada_mas_cercana():
    """Para cada zona (AGEB) busca la parada con servicio más cercana a su centro, para usarla de referencia."""
    import numpy as np
    filas = []
    for f in ageb_geo["features"]:
        g = f["geometry"]
        if g is None or g["type"] not in ("Polygon", "MultiPolygon"):
            continue
        anillo = g["coordinates"][0] if g["type"] == "Polygon" else max(
            (p[0] for p in g["coordinates"]), key=len)
        lon_c = sum(x for x, _ in anillo) / len(anillo)
        lat_c = sum(y for _, y in anillo) / len(anillo)
        filas.append((f["properties"]["CVEGEO"], lat_c, lon_c))
    zonas = pd.DataFrame(filas, columns=["CVEGEO", "lat", "lon"])
    la1, lo1 = np.radians(zonas["lat"].to_numpy())[:, None], np.radians(zonas["lon"].to_numpy())[:, None]
    la2, lo2 = np.radians(paradas["lat"].to_numpy())[None, :], np.radians(paradas["lon"].to_numpy())[None, :]
    a = np.sin((la2 - la1) / 2) ** 2 + np.cos(la1) * np.cos(la2) * np.sin((lo2 - lo1) / 2) ** 2
    distancia = 6371 * 2 * np.arcsin(np.sqrt(a))          # kilómetros
    cercana = distancia.argmin(axis=1)
    zonas["cerca_de"] = paradas["nombre"].to_numpy()[cercana]
    zonas["distancia_km"] = distancia[np.arange(len(zonas)), cercana].round(1)
    return zonas[["CVEGEO", "cerca_de", "distancia_km"]]


ageb = ageb.merge(parada_mas_cercana(), on="CVEGEO", how="left")
deficit = ageb[(ageb["cobertura_pct"] < COBERTURA_BAJA) & (ageb["poblacion"] > 0)].sort_values(
    "poblacion", ascending=False)


# ------------------------------------------------------------------ ayudas
def formato(n, decimales=0):
    return f"{n:,.{decimales}f}"


def unir_nombres(nombres):
    nombres = list(nombres)
    return nombres[0] if len(nombres) == 1 else ", ".join(nombres[:-1]) + " y " + nombres[-1]


def seccion(kicker, titulo, texto=None):
    extra = f"<p>{texto}</p>" if texto else ""
    st.markdown(f'<div class="seccion"><div class="kicker">{kicker}</div><h2>{titulo}</h2>{extra}</div>',
                unsafe_allow_html=True)


def tarjeta(numero, texto, alerta=False):
    clase = "tarjeta alerta" if alerta else "tarjeta"
    clase_num = "numero chico" if len(str(numero)) > 7 else "numero"
    return f'<div class="{clase}"><div class="{clase_num}">{numero}</div><div class="texto">{texto}</div></div>'


def fila_tarjetas(datos):
    for col, args in zip(st.columns(len(datos), gap="large"), datos):
        col.markdown(tarjeta(*args), unsafe_allow_html=True)


def hallazgo(numero, texto, alerta=False):
    clase = "hallazgo alerta" if alerta else "hallazgo"
    st.markdown(f'<div class="{clase}"><div class="num">{numero:02d}</div><div class="texto">{texto}</div></div>',
                unsafe_allow_html=True)


def personita(color):
    return (f'<svg width="30" height="54" viewBox="0 0 24 44"><circle cx="12" cy="6" r="5.5" fill="{color}"/>'
            f'<path d="M5 14h14a3 3 0 0 1 3 3v11h-4v14H6V28H2V17a3 3 0 0 1 3-3z" fill="{color}"/></svg>')


def barra(titulo, pct, color=AZUL):
    return (f'<div class="barra-titulo"><span>{titulo}</span><span class="pct">{pct:.0f}%</span></div>'
            f'<div class="barra-fondo"><div class="barra-relleno" style="width:{min(pct, 100):.1f}%; '
            f'background:{color};"></div></div>')


def calificar(pct):
    if pct >= 85:
        return "muy buena"
    if pct >= 60:
        return "buena"
    if pct >= 40:
        return "regular"
    return "baja"


def limites(features):
    """Regresa [[lat_min, lon_min], [lat_max, lon_max]] de un grupo de polígonos."""
    xs, ys = [], []
    for f in features:
        g = f["geometry"]
        if g is None:
            continue
        if g["type"] == "Polygon":
            anillos = [g["coordinates"][0]]
        elif g["type"] == "MultiPolygon":
            anillos = [p[0] for p in g["coordinates"]]
        else:
            continue
        for anillo in anillos:
            for x, y in anillo:
                xs.append(x)
                ys.append(y)
    return [[min(ys), min(xs)], [max(ys), max(xs)]]


def vista(lat_min, lon_min, lat_max, lon_max, ancho=950, alto=480):
    """Centro y nivel de zoom para que quepa un área en el mapa."""
    d_lon = max(lon_max - lon_min, 0.005)
    d_lat = max(lat_max - lat_min, 0.005)
    factor_lat = 360 * math.cos(math.radians((lat_min + lat_max) / 2))   # proyección de Mercator
    zoom = min(math.log2(ancho * 360 / (256 * d_lon)), math.log2(alto * factor_lat / (256 * d_lat)))
    zoom = int(max(9, min(15, math.floor(zoom + 0.15))))
    return [(lat_min + lat_max) / 2, (lon_min + lon_max) / 2], zoom


def fijar_vista(mapa, centro, zoom):
    """Streamlit carga todas las pestañas al mismo tiempo. Si un mapa se crea en una pestaña oculta,
    Leaflet no sabe su tamaño y se queda mostrando el mundo entero. Este código revisa cada cuarto de
    segundo y, en cuanto el mapa se ve en pantalla, recalcula su tamaño y lo centra donde debe."""
    nombre = mapa.get_name()
    js = f"""
    (function() {{
      var t = setInterval(function() {{
        if (typeof {nombre} === 'undefined') return;
        var m = {nombre};
        if (m.getContainer().clientWidth > 0 && m.getContainer().clientHeight > 0) {{
          m.invalidateSize();
          m.setView([{centro[0]:.6f}, {centro[1]:.6f}], {int(zoom)});
          clearInterval(t);
        }}
      }}, 250);
    }})();
    """
    mapa.get_root().script.add_child(folium.Element(js))


def mapa_base(centro, zoom):
    """Mapa con fondo oscuro. También deja elegir el mapa de calles normal en el control de capas."""
    mapa = folium.Map(location=centro, zoom_start=zoom, tiles=None, control_scale=True)
    folium.TileLayer(MAPA_OSCURO, attr=ATRIBUCION_ESRI, name="Mapa oscuro", max_native_zoom=16,
                     max_zoom=19).add_to(mapa)
    folium.TileLayer("OpenStreetMap", name="Mapa de calles", max_zoom=19, show=False).add_to(mapa)
    folium.TileLayer(NOMBRES_OSCURO, attr=ATRIBUCION_ESRI, name="Nombres de lugares", overlay=True,
                     max_native_zoom=16, max_zoom=19).add_to(mapa)
    return mapa


def mostrar_mapa(html, alto):
    components.html(html, height=alto)


def estilo_grafica(fig, alto, arriba=10):
    fig.update_layout(height=alto, margin=dict(l=10, r=70, t=arriba, b=10), plot_bgcolor="rgba(0,0,0,0)",
                      paper_bgcolor="rgba(0,0,0,0)", font=dict(family=FUENTE, size=14, color="#d4d4d4"),
                      hoverlabel=dict(bgcolor="#1a1a1a", font_size=13, font_color="white", bordercolor="#3a3a3a"))
    fig.update_yaxes(automargin=True, showgrid=False)
    fig.update_xaxes(showgrid=False, zeroline=False)
    return fig


CONFIG_GRAFICA = {"displayModeBar": False}
escala_cobertura = bcm.LinearColormap(["#1b2230", "#1f4f8a", AZUL, AZUL_CLARO], vmin=0, vmax=100)


# ------------------------------------------------------------------ fondo de la portada
@st.cache_data
def fondo_portada():
    """Dibuja todas las rutas de Qrobús como líneas finas para usarlas de fondo en la portada."""
    rec = recorridos[recorridos["direction_id"] == 0]
    lat_min, lat_max = rec["lat"].quantile([0.03, 0.97])
    lon_min, lon_max = rec["lon"].quantile([0.03, 0.97])
    k = math.cos(math.radians((lat_min + lat_max) / 2))
    ancho = 1400
    escala = ancho / ((lon_max - lon_min) * k)
    alto = (lat_max - lat_min) * escala
    tipo = rutas.set_index("route_id")["tipo_ruta"].to_dict()

    lineas = []
    for route_id, tramo in rec.groupby("route_id"):
        xs = (tramo["lon"] - lon_min) * k * escala
        ys = (lat_max - tramo["lat"]) * escala
        puntos = " ".join(f"{x:.1f},{y:.1f}" for x, y in zip(xs, ys))
        if tipo.get(route_id) == "Troncal":
            estilo = 'stroke="#4f9cf9" stroke-opacity="1" stroke-width="3"'
        else:
            estilo = 'stroke="#ffffff" stroke-opacity="0.38" stroke-width="1.3"'
        lineas.append(f'<polyline points="{puntos}" fill="none" {estilo} stroke-linejoin="round"/>')
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {ancho} {alto:.0f}" '
           f'preserveAspectRatio="xMidYMid meet">{"".join(lineas)}</svg>')
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()


# ------------------------------------------------------------------ mapas
@st.cache_data(show_spinner="Cargando el mapa…")
def html_mapa(municipio=None, version=VERSION_MAPAS):
    feats = ageb_geo["features"]
    if municipio:
        feats = [f for f in feats if f["properties"]["municipio"] == municipio]

    pts_mun = paradas[paradas["municipio"] == municipio] if municipio else paradas.iloc[0:0]
    if municipio and len(pts_mun):
        centro, zoom = vista(pts_mun["lat"].min(), pts_mun["lon"].min(), pts_mun["lat"].max(),
                             pts_mun["lon"].max(), alto=520)
    elif municipio and feats:
        (la1, lo1), (la2, lo2) = limites(feats)
        centro, zoom = vista(la1, lo1, la2, lo2, alto=520)
    else:
        centro, zoom = [20.6, -100.4], 11
    mapa = mapa_base(centro, zoom)

    folium.GeoJson(
        mun_geo, name="Límites de municipios",
        style_function=lambda f: ({"fillOpacity": 0, "color": "#ffffff", "weight": 2.5}
                                  if f["properties"]["NOMGEO"] == municipio
                                  else {"fillOpacity": 0, "color": "#8a8a8a", "weight": 1.2, "dashArray": "4,6"}),
        tooltip=folium.GeoJsonTooltip(fields=["NOMGEO"], aliases=["Municipio"]),
    ).add_to(mapa)

    folium.GeoJson(
        {"type": "FeatureCollection", "features": feats},
        name="Cobertura por zona",
        style_function=lambda f: {"fillColor": escala_cobertura(f["properties"]["cobertura_pct"] or 0),
                                  "color": "#000000", "weight": 0.3, "fillOpacity": 0.6},
        highlight_function=lambda f: {"weight": 2, "color": "#ffffff", "fillOpacity": 0.8},
        tooltip=folium.GeoJsonTooltip(
            fields=["localidad", "municipio", "poblacion", "cobertura_pct", "paradas", "pasadas_lv"],
            aliases=["Localidad", "Municipio", "Habitantes", "% a menos de 500 m de una parada",
                     "Paradas", "Camiones al día en sus paradas"]),
    ).add_to(mapa)

    criticos = [f for f in feats if f["properties"]["cobertura_pct"] < COBERTURA_BAJA
                and f["properties"]["poblacion"] >= POB_MIN_MAPA]
    folium.GeoJson(
        {"type": "FeatureCollection", "features": criticos},
        name="Zonas con poca cobertura",
        style_function=lambda f: {"fillColor": ROJO, "fillOpacity": 0.22, "color": ROJO, "weight": 2},
        tooltip=folium.GeoJsonTooltip(fields=["localidad", "municipio", "poblacion", "cobertura_pct"],
                                      aliases=["Zona con poca cobertura", "Municipio", "Habitantes",
                                               "% a menos de 500 m de una parada"]),
    ).add_to(mapa)

    pts = paradas if not municipio else pts_mun
    capa = folium.FeatureGroup(name="Paradas")
    for _, p in pts.iterrows():
        folium.CircleMarker(
            location=[p["lat"], p["lon"]], radius=2 + (p["pasadas_lv"] ** 0.5) / 10,
            color="#0b1a33", weight=0.8, fill=True, fill_color="#ffffff", fill_opacity=0.9,
            tooltip=f"<b>{p['nombre']}</b><br>{p['n_rutas']} rutas<br>{p['pasadas_lv']:,} camiones al día",
        ).add_to(capa)
    capa.add_to(mapa)

    # las rutas van al final para que queden encima de las zonas y de las paradas
    troncales = rutas[rutas["tipo_ruta"] == "Troncal"]
    tramos = recorridos[(recorridos["direction_id"] == 0) & recorridos["route_id"].isin(troncales["route_id"])]
    capa = folium.FeatureGroup(name="Rutas troncales")
    for route_id, tramo in tramos.groupby("route_id"):
        r = troncales[troncales["route_id"] == route_id].iloc[0]
        folium.PolyLine(tramo[["lat", "lon"]].values.tolist(), color=r["color"], weight=4, opacity=1,
                        tooltip=f"Ruta {r['clave']}: {r['nombre']}").add_to(capa)
    capa.add_to(mapa)

    folium.LayerControl(collapsed=True).add_to(mapa)
    fijar_vista(mapa, centro, zoom)
    return mapa.get_root().render()


@st.cache_data(show_spinner=False)
def html_mapa_ruta(route_id, color, version=VERSION_MAPAS):
    recorrido = recorridos[recorridos["route_id"] == route_id]
    centro, zoom = vista(recorrido["lat"].min(), recorrido["lon"].min(), recorrido["lat"].max(),
                         recorrido["lon"].max(), alto=440)
    mapa = mapa_base(centro, zoom)
    sentidos = sorted(recorrido["direction_id"].unique())
    principal = sentidos[0]                      # el primer sentido se dibuja con el color de la ruta
    for sentido in sorted(sentidos, reverse=True):   # el regreso primero, para que la ida quede encima
        tramo = recorrido[recorrido["direction_id"] == sentido]
        puntos = tramo.sort_values("orden")[["lat", "lon"]].values.tolist()
        es_ida = sentido == principal
        nombre = "Recorrido" if len(sentidos) == 1 else ("Ida" if es_ida else "Regreso")
        folium.PolyLine(puntos, color=color if es_ida else "#9a9a9a", weight=5 if es_ida else 3,
                        opacity=0.95, tooltip=nombre).add_to(mapa)
        for lat, lon in puntos:
            folium.CircleMarker([lat, lon], radius=3, color="#000000", weight=1, fill=True,
                                fill_color="#ffffff", fill_opacity=1).add_to(mapa)
    fijar_vista(mapa, centro, zoom)
    return mapa.get_root().render()


LEYENDA_MAPA = (
    '<div class="chips">'
    f'<span class="chip"><span class="muestra" style="background:{AZUL_CLARO}"></span>Mayor cobertura</span>'
    '<span class="chip"><span class="muestra" style="background:#1f4f8a"></span>Menor cobertura</span>'
    f'<span class="chip"><span class="muestra" style="background:{ROJO}"></span>Poca cobertura '
    f'({POB_MIN_MAPA}+ habitantes)</span>'
    '<span class="chip"><span class="muestra" style="background:#e8f1ff; border-radius:50%"></span>Paradas</span>'
    '<span class="chip"><span class="muestra" style="background:#e97936; height:3px"></span>Rutas troncales</span>'
    '</div>')


# ------------------------------------------------------------------ gráficas
def grafica_cobertura(df):
    datos = df[df["poblacion_urbana"] > 0].sort_values("cobertura_pct")
    fig = go.Figure()
    fig.add_trace(go.Bar(x=datos["cobertura_frec_pct"].tolist(), y=datos["municipio"].tolist(), orientation="h",
                         name="Y con salidas cada 15 min o menos", marker_color=AZUL_CLARO,
                         text=[f"{v:.0f}%" for v in datos["cobertura_frec_pct"]], textposition="outside",
                         cliponaxis=False, hovertemplate="%{y}: %{x:.1f}%<extra></extra>"))
    fig.add_trace(go.Bar(x=datos["cobertura_pct"].tolist(), y=datos["municipio"].tolist(), orientation="h",
                         name="Vive a menos de 500 m de una parada", marker_color=AZUL,
                         text=[f"{v:.0f}%" for v in datos["cobertura_pct"]], textposition="outside",
                         cliponaxis=False, hovertemplate="%{y}: %{x:.1f}%<extra></extra>"))
    estilo_grafica(fig, 140 + 75 * len(datos), arriba=60)
    fig.update_layout(barmode="group", xaxis=dict(visible=False, range=[0, 112]), bargap=0.3, bargroupgap=0.08,
                      legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, traceorder="reversed",
                                  font=dict(size=13)))
    return fig


def grafica_comparar(df, elegido):
    datos = df[df["poblacion_urbana"] > 0].sort_values("cobertura_pct")
    colores = [AZUL if m == elegido else GRIS_UI for m in datos["municipio"]]
    fig = go.Figure(go.Bar(x=datos["cobertura_pct"].tolist(), y=datos["municipio"].tolist(), orientation="h",
                           marker_color=colores, text=[f"{v:.0f}%" for v in datos["cobertura_pct"]],
                           textposition="outside", cliponaxis=False,
                           hovertemplate="%{y}: %{x:.1f}%<extra></extra>"))
    estilo_grafica(fig, 60 + 45 * len(datos))
    fig.update_layout(xaxis=dict(visible=False, range=[0, 112]), bargap=0.4)
    return fig


def grafica_barras(valores, etiquetas, colores, hover, alto):
    fig = go.Figure(go.Bar(x=list(valores), y=list(etiquetas), orientation="h", marker_color=colores,
                           text=[formato(v) for v in valores], textposition="outside", cliponaxis=False,
                           customdata=hover, hovertemplate="<b>%{y}</b><br>%{customdata}<extra></extra>"))
    estilo_grafica(fig, alto)
    fig.update_layout(xaxis=dict(visible=False, range=[0, max(valores) * 1.18]), bargap=0.35)
    return fig


def grafica(fig):
    st.plotly_chart(fig, width="stretch", config=CONFIG_GRAFICA, theme=None)


@st.cache_data
def cargar_por_hora():
    archivo = DATOS / "camiones_por_hora.csv"
    return pd.read_csv(archivo) if archivo.exists() else None


def grafica_por_hora(por_hora):
    colores = {"Lunes a viernes": AZUL, "Sábado": AZUL_CLARO, "Domingo": "#8a8a8a"}
    fig = go.Figure()
    for tipo in ["Lunes a viernes", "Sábado", "Domingo"]:
        datos = por_hora[por_hora["tipo_dia"] == tipo].sort_values("hora")
        if datos.empty:
            continue
        fig.add_trace(go.Scatter(
            x=datos["hora"].tolist(), y=datos["camiones"].tolist(), name=tipo, mode="lines",
            line=dict(color=colores[tipo], width=3 if tipo == "Lunes a viernes" else 2, shape="spline"),
            fill="tozeroy" if tipo == "Lunes a viernes" else None,
            fillcolor="rgba(47,128,237,0.12)",
            hovertemplate=f"{tipo}: %{{y:,}} viajes en servicio<extra></extra>"))
    estilo_grafica(fig, 420, arriba=60)
    fig.update_layout(hovermode="x unified", legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
                      xaxis=dict(tickvals=list(range(0, 24, 2)), ticktext=[f"{h}:00" for h in range(0, 24, 2)],
                                 range=[3.5, 23.5], showline=True, linecolor="#3a3a3a"),
                      yaxis=dict(showgrid=True, gridcolor="#1f1f1f", tickformat=","))
    return fig


def zip_de_datos():
    """Arma un archivo ZIP con las tablas principales para descargar."""
    import io
    import zipfile
    tablas = {
        "paradas.csv": paradas,
        "rutas.csv": rutas.drop(columns=["opcion"], errors="ignore"),
        "municipios.csv": municipios,
        "zonas_ageb.csv": ageb,
    }
    por_hora = cargar_por_hora()
    if por_hora is not None:
        tablas["camiones_por_hora.csv"] = por_hora
    memoria = io.BytesIO()
    with zipfile.ZipFile(memoria, "w", zipfile.ZIP_DEFLATED) as z:
        for nombre, df in tablas.items():
            z.writestr(nombre, df.to_csv(index=False).encode("utf-8-sig"))
        z.writestr("LEEME.txt", (
            "Datos del proyecto: Sistema de análisis de movilidad y transporte público en Querétaro\n"
            f"Autor: {AUTOR}\n\n"
            "Fuentes: GTFS de Qrobús (Agencia de Movilidad del Estado de Querétaro) y Censo de Población "
            "y Vivienda 2020 / Marco Geoestadístico 2020 (INEGI).\n").encode("utf-8"))
    return memoria.getvalue()


# ------------------------------------------------------------------ portada
HTML_PORTADA = """
<!doctype html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@200;300;400&family=Playfair+Display:wght@400&display=swap" rel="stylesheet">
<style>
  html, body {margin: 0; background: #000; height: 100%;}
  .hero {box-sizing: border-box; height: 100%; padding: 64px 60px 44px 60px; display: flex; flex-direction: column;
         justify-content: flex-end; color: white; border-radius: 4px; overflow: hidden;
         background-image: linear-gradient(90deg, #000 0%, rgba(0,0,0,0.9) 30%, rgba(0,0,0,0.15) 62%, rgba(0,0,0,0) 100%),
                           linear-gradient(0deg, #000 0%, rgba(0,0,0,0) 30%), url('__FONDO__');
         background-size: 100% 100%, 100% 100%, auto 108%; background-position: 0 0, 0 0, 92% 45%;
         background-repeat: no-repeat; animation: aparecer 1.2s ease-out;}
  @keyframes aparecer {from {opacity: 0;} to {opacity: 1;}}
  .marca {display: flex; align-items: center; gap: 12px; font-family: Inter, sans-serif; font-size: 26px;
           font-weight: 300; letter-spacing: 0.04em; color: #ffffff; margin-bottom: 26px;}
  .marca b {font-weight: 600; color: #4f9cf9;}
  .kicker {font-family: Inter, sans-serif; font-size: 12px; letter-spacing: 0.32em; text-transform: uppercase;
           color: #a3a3a3; margin-bottom: 18px;}
  h1 {font-family: 'Playfair Display', Georgia, serif; font-weight: 400; font-size: 60px; line-height: 1.05;
      margin: 0 0 22px 0; max-width: 760px; animation: subir 1s ease-out;}
  @keyframes subir {from {opacity: 0; transform: translateY(18px);} to {opacity: 1; transform: none;}}
  p {font-family: Inter, sans-serif; font-weight: 300; font-size: 18px; line-height: 1.6; color: #cfcfcf;
     max-width: 560px; margin: 0 0 36px 0;}
  .datos {display: flex; gap: 56px; flex-wrap: wrap; border-top: 1px solid rgba(255,255,255,0.18);
          padding-top: 24px; max-width: 760px;}
  .valor {font-family: Inter, sans-serif; font-size: 36px; font-weight: 200; line-height: 1;}
  .etiqueta {font-family: Inter, sans-serif; font-size: 11px; letter-spacing: 0.22em; text-transform: uppercase;
             color: #a3a3a3; margin-top: 8px;}
  @media (max-width: 700px) {
    .hero {padding: 36px 24px 28px 24px; background-position: 0 0, 0 0, 50% 20%;}
    h1 {font-size: 38px;} p {font-size: 15px;} .datos {gap: 28px;} .valor {font-size: 28px;}
  }
</style></head><body>
<div class="hero">
  <div class="marca">
    <svg width="34" height="20" viewBox="0 0 34 20"><path d="M4 16 L15 4 L30 12" fill="none" stroke="#4f9cf9"
      stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/><circle cx="4" cy="16" r="3.2" fill="#fff"/>
      <circle cx="15" cy="4" r="3.2" fill="#fff"/><circle cx="30" cy="12" r="3.2" fill="#fff"/></svg>
    <span><b>Qro</b>necta</span>
  </div>
  <div class="kicker">Proyecto de estadía &nbsp;/&nbsp; Transporte público en Querétaro</div>
  <h1>Rutas que conectan,<br>zonas que esperan</h1>
  <p>Así se reparte el transporte público en Querétaro: dónde hay más servicio, dónde falta y qué se
  podría mejorar.</p>
  <div class="datos">
    <div><div class="valor contar" data-fin="__PARADAS__">0</div><div class="etiqueta">Paradas</div></div>
    <div><div class="valor contar" data-fin="__RUTAS__">0</div><div class="etiqueta">Rutas</div></div>
    <div><div class="valor contar" data-fin="__PCT__" data-suf="%">0</div><div class="etiqueta">Con cobertura</div></div>
    <div><div class="valor contar" data-fin="__VIAJES__">0</div><div class="etiqueta">Viajes al día</div></div>
  </div>
</div>
<script>
  // los números cuentan desde 0 hasta su valor al abrir la página
  document.querySelectorAll('.contar').forEach(function (el) {
    var fin = parseFloat(el.dataset.fin), suf = el.dataset.suf || '', inicio = performance.now(), dur = 1800;
    function paso(t) {
      var p = Math.min((t - inicio) / dur, 1), e = 1 - Math.pow(1 - p, 3);
      el.textContent = Math.round(fin * e).toLocaleString('en-US') + suf;
      if (p < 1) requestAnimationFrame(paso);
    }
    requestAnimationFrame(paso);
  });
</script>
</body></html>
"""
components.html(
    HTML_PORTADA.replace("__FONDO__", fondo_portada()).replace("__PARADAS__", str(len(paradas)))
    .replace("__RUTAS__", str(len(rutas))).replace("__PCT__", f"{pct_cubierta:.0f}")
    .replace("__VIAJES__", str(int(rutas["viajes_lv"].sum()))),
    height=620,
)

# menú de secciones: se recuerda la sección elegida aunque cambies un filtro
pestana = st.radio("Sección", ["Inicio", "Mapa", "Explora tu zona", "Rutas", "Metodología"], horizontal=True,
                   label_visibility="collapsed", key="pestana")

# ------------------------------------------------------------------ inicio
if pestana == "Inicio":
    seccion("Resumen", "Lo más importante en cuatro números")
    fila_tarjetas([
        (formato(len(paradas)), "Paradas de Qrobús con servicio"),
        (formato(len(rutas)), "Rutas de camión funcionando"),
        (f"{pct_cubierta:.0f}%", "De la gente vive a menos de 500 m de una parada"),
        (formato(deficit["poblacion"].sum()), "Personas en zonas con poca o nula cobertura", True),
    ])

    izq, der = st.columns([1.1, 1], gap="large")
    with izq:
        seccion("Cobertura", "De cada 10 personas…")
        con_parada = round(pct_cubierta / 10)
        figuras = "".join(personita("#ffffff" if i < con_parada else GRIS_UI) for i in range(10))
        st.markdown(f'<div class="personas">{figuras}</div>', unsafe_allow_html=True)
        st.markdown(
            f'<div class="leyenda-personas"><span class="punto" style="background:#ffffff; margin-left:0"></span>'
            f'{con_parada} viven a menos de 500 m de una parada (unos 6 minutos caminando)'
            f'<span class="punto" style="background:{GRIS_UI}"></span>{10 - con_parada} viven más lejos</div>',
            unsafe_allow_html=True)
    with der:
        seccion("Frecuencia", "¿Qué tan frecuente es el servicio?")
        st.markdown("La distancia no lo es todo: también importa el tiempo de espera. Si solo se toman en cuenta "
                    "las paradas con salidas cada 15 minutos o menos, el porcentaje baja un poco.")
        st.markdown(barra("Viven a menos de 500 m de una parada", pct_cubierta, AZUL), unsafe_allow_html=True)
        st.markdown(barra("Y con salidas cada 15 min o menos", pct_frecuente, AZUL_CLARO),
                    unsafe_allow_html=True)

    seccion("Hallazgos", "¿Qué descubrimos?")
    top = municipios.sort_values("pasadas_lv", ascending=False).iloc[0]
    share = top["pasadas_lv"] / municipios["pasadas_lv"].sum() * 100
    peor = municipios.sort_values("sin_cobertura", ascending=False).iloc[0]
    max_pasadas = paradas["pasadas_lv"].max()
    empatadas = paradas.loc[paradas["pasadas_lv"] == max_pasadas, "nombre"].drop_duplicates().tolist()
    if len(empatadas) > 1:
        texto_parada = (f"Las paradas más transitadas son <b>{unir_nombres(empatadas)}</b>, con "
                        f"<b>{formato(max_pasadas)}</b> camiones al día cada una.")
    else:
        texto_parada = (f"La parada más transitada es <b>{empatadas[0]}</b>, con "
                        f"<b>{formato(max_pasadas)}</b> camiones al día.")

    hallazgo(1, f"<b>El transporte está muy concentrado.</b> El municipio de {top['municipio']} recibe el "
                f"<b>{share:.0f}%</b> de todo el servicio diario. {texto_parada}")
    hallazgo(2, f"<b>En general la cobertura es {calificar(pct_cubierta)}.</b> El <b>{pct_cubierta:.0f}%</b> de "
                f"la gente vive a menos de 500 metros de una parada, y el <b>{pct_frecuente:.0f}%</b> además tiene un "
                f"tiempo de espera de 15 minutos o menos entre camiones.")
    if peor["municipio"] != top["municipio"] and peor["sin_cobertura"] > top["sin_cobertura"]:
        veces = top["poblacion_urbana"] / peor["poblacion_urbana"]
        hallazgo(3, f"<b>{peor['municipio']} es el municipio con más personas sin cobertura:</b> unas "
                    f"<b>{formato(peor['sin_cobertura'])}</b> personas. En el municipio de {top['municipio']} son "
                    f"<b>{formato(top['sin_cobertura'])}</b>, aunque ahí vive mucha más gente (unas {veces:.0f} "
                    f"veces más). Es decir, en proporción, en {peor['municipio']} hay muchas más personas sin "
                    f"servicio cercano.", alerta=True)
    else:
        hallazgo(3, f"<b>{peor['municipio']} es el municipio con más personas sin cobertura:</b> unas "
                    f"<b>{formato(peor['sin_cobertura'])}</b> personas.", alerta=True)
    hallazgo(4, f"<b>Hay {len(deficit)} zonas con poca o nula cobertura,</b> donde viven "
                f"<b>{formato(deficit['poblacion'].sum())}</b> personas. En ellas hay "
                f"<b>{formato(deficit['viviendas_sin_auto'].sum())}</b> viviendas sin auto: familias que "
                f"dependen más del transporte público.", alerta=True)

    seccion("Por municipio", "Cobertura del transporte en cada municipio",
            "Porcentaje de la población de la zona urbana de cada municipio que vive a menos de 500 m de una "
            "parada de Qrobús con servicio.")
    grafica(grafica_cobertura(municipios))

    # ---- propuestas
    seccion("Propuestas", "¿Qué se podría mejorar?",
            "Con base en los resultados, estas son las acciones que me parecen más importantes.")
    propuestas = []
    zonas_peor = deficit[(deficit["municipio"] == peor["municipio"]) & (deficit["localidad"] != "")]
    nombres_peor = zonas_peor["localidad"].str.replace(r"\s*\[.*\]", "", regex=True).drop_duplicates().head(3)
    if len(nombres_peor):
        propuestas.append(
            f"<b>Ampliar el servicio a las zonas de {peor['municipio']} que hoy no tienen cobertura,</b> empezando por "
            f"{unir_nombres(nombres_peor)}. Es el municipio con más personas sin cobertura.")
    fracc = deficit[deficit["localidad"].str.contains("Fraccionamiento", case=False, na=False)]
    nombres_fracc = fracc["localidad"].str.replace(r"\s*\[.*\]", "", regex=True).drop_duplicates().head(3)
    if len(nombres_fracc):
        propuestas.append(
            f"<b>Revisar los fraccionamientos nuevos,</b> como {unir_nombres(nombres_fracc)}. Son zonas que "
            f"crecieron en los últimos años y que todavía no tienen servicio de transporte.")
    brecha = municipios[municipios["poblacion_urbana"] > 0].assign(
        dif=lambda d: d["cobertura_pct"] - d["cobertura_frec_pct"])
    brecha = brecha[brecha["dif"] >= 5].sort_values("dif", ascending=False).head(2)
    if len(brecha):
        propuestas.append(
            f"<b>Aumentar la frecuencia en {unir_nombres(brecha['municipio'])}.</b> Ahí la cobertura es alta, "
            f"pero el tiempo de espera entre camiones es mayor a 15 minutos.")
    bajos = municipios[(municipios["poblacion_urbana"] > 0) & (municipios["cobertura_pct"] < 30)]
    if len(bajos):
        propuestas.append(
            f"<b>Integrar al sistema las rutas que dan servicio a {unir_nombres(bajos['municipio'])},</b> o por lo "
            f"menos publicarlas en los datos abiertos. Con los datos de Qrobús casi no tienen cobertura.")
    propuestas.append(
        "<b>Completar los datos abiertos de Qrobús.</b> El archivo no incluye el trazo real de las rutas y muchas "
        "rutas del catálogo no tienen horarios. Con datos completos este análisis podría ser más preciso.")
    for i, texto in enumerate(propuestas, start=1):
        hallazgo(i, texto)

# ------------------------------------------------------------------ mapa
if pestana == "Mapa":
    seccion("Mapa interactivo", "La cobertura del transporte, zona por zona",
            "Cada zona del mapa es un AGEB, que es como un grupo de manzanas o una colonia. Entre más brillante "
            "el azul, mayor es la cobertura de transporte en esa zona. Las zonas en rojo tienen poca o nula "
            "cobertura.")
    st.markdown(LEYENDA_MAPA, unsafe_allow_html=True)
    with st.expander("¿Cómo uso el mapa?"):
        st.markdown(
            "- **Acércate o aléjate** con la rueda del mouse, con los botones + y −, o con dos dedos en el celular.\n"
            "- **Coloca el cursor** (o toca en el celular) sobre una zona, una parada o una ruta para ver sus datos.\n"
            "- En el **ícono de capas** (arriba a la derecha) puedes prender o apagar las rutas, las paradas y "
            "las zonas, o cambiar al mapa de calles normal.")
    mostrar_mapa(html_mapa(None, VERSION_MAPAS), 680)

# ------------------------------------------------------------------ explora tu zona
if pestana == "Explora tu zona":
    seccion("Explora tu zona", "Elige un municipio")
    lista_mun = municipios.sort_values("poblacion_urbana", ascending=False)["municipio"].tolist()
    municipio = st.selectbox("Municipio", lista_mun, label_visibility="collapsed")
    fila = municipios[municipios["municipio"] == municipio].iloc[0]

    fila_tarjetas([
        (formato(fila["poblacion_urbana"]), "Personas viven en su zona urbana"),
        (f"{fila['cobertura_pct']:.0f}%", "Vive a menos de 500 m de una parada", fila["cobertura_pct"] < 40),
        (formato(fila["paradas"]), "Paradas con servicio"),
        (formato(fila["rutas"]), "Rutas dan servicio al municipio"),
    ])

    izq, der = st.columns([1, 1], gap="large")
    with izq:
        st.markdown(f"#### La cobertura en {municipio} es {calificar(fila['cobertura_pct'])}")
        if fila["cobertura_pct"] >= 60:
            st.markdown(f"El **{fila['cobertura_pct']:.0f}%** de la gente vive a menos de 500 m de una parada. Aun así, "
                        f"unas **{formato(fila['sin_cobertura'])}** personas (el {100 - fila['cobertura_pct']:.0f}%) "
                        f"todavía no cuentan con servicio a distancia caminable.")
        else:
            st.markdown(f"Solo el **{fila['cobertura_pct']:.0f}%** de la gente vive a menos de 500 m de una parada. "
                        f"Unas **{formato(fila['sin_cobertura'])}** personas no cuentan con servicio a distancia "
                        f"caminable.")
        st.write("")
        st.markdown(barra("Viven a menos de 500 m de una parada", fila["cobertura_pct"], AZUL), unsafe_allow_html=True)
        st.markdown(barra("Y con salidas cada 15 min o menos", fila["cobertura_frec_pct"], AZUL_CLARO),
                    unsafe_allow_html=True)
    with der:
        st.markdown("#### Comparado con los demás municipios")
        grafica(grafica_comparar(municipios, municipio))

    seccion("Mapa", f"{municipio}")
    st.markdown(LEYENDA_MAPA, unsafe_allow_html=True)
    mostrar_mapa(html_mapa(municipio, VERSION_MAPAS), 560)

    criticas = deficit[deficit["municipio"] == municipio]
    if len(criticas):
        seccion("Zonas prioritarias", f"Zonas de {municipio} con poca o nula cobertura")
        st.markdown("La columna *Parada más cercana* sirve de referencia para ubicar cada zona, y muestra qué "
                    "tan lejos queda del centro de la zona.")
        tabla = criticas[["localidad", "cerca_de", "distancia_km", "poblacion", "viviendas_sin_auto",
                          "cobertura_pct"]].head(10).rename(
            columns={"localidad": "Localidad", "cerca_de": "Parada más cercana", "distancia_km": "Distancia",
                     "poblacion": "Habitantes", "viviendas_sin_auto": "Viviendas sin auto",
                     "cobertura_pct": "% con cobertura"})
        st.dataframe(tabla, hide_index=True, width="stretch",
                     column_config={
                         "Habitantes": st.column_config.NumberColumn(format="localized"),
                         "Viviendas sin auto": st.column_config.NumberColumn(format="localized"),
                         "Distancia": st.column_config.NumberColumn(format="%.1f km"),
                         "% con cobertura": st.column_config.ProgressColumn(
                             format="%.0f%%", min_value=0, max_value=100)})
    else:
        st.success(f"{municipio} no tiene zonas urbanas con poca cobertura.")

    seccion("Buscador", "¿Tu localidad tiene transporte cerca?")
    por_loc = (ageb[ageb["localidad"] != ""]
               .groupby(["localidad", "municipio"], as_index=False)
               .agg(poblacion=("poblacion", "sum"), pob_cubierta=("pob_cubierta", "sum"),
                    paradas=("paradas", "sum"), pasadas=("pasadas_lv", "sum")))
    por_loc = por_loc[por_loc["poblacion"] > 0]
    por_loc["cobertura"] = por_loc["pob_cubierta"] / por_loc["poblacion"] * 100
    por_loc["opcion"] = por_loc["localidad"] + " (" + por_loc["municipio"] + ")"

    eleccion = st.selectbox("Escribe o elige el nombre de tu localidad", sorted(por_loc["opcion"]),
                            index=None, placeholder="Por ejemplo: El Pueblito, La Griega, Santa Rosa Jáuregui…")
    if eleccion:
        loc = por_loc[por_loc["opcion"] == eleccion].iloc[0]
        fila_tarjetas([
            (f"{loc['cobertura']:.0f}%", "De sus habitantes vive a menos de 500 m de una parada", loc["cobertura"] < 40),
            (formato(loc["paradas"]), "Paradas con servicio"),
            (formato(loc["pasadas"]), "Camiones al día en sus paradas"),
        ])
        if loc["cobertura"] >= 85:
            st.success(f"En {loc['localidad']} casi toda la población tiene cobertura de transporte.")
        elif loc["cobertura"] >= 40:
            st.info(f"En {loc['localidad']} una parte de la población tiene cobertura, pero otra parte no.")
        else:
            st.warning(f"En {loc['localidad']} la mayoría de la población no tiene cobertura de Qrobús.")

# ------------------------------------------------------------------ rutas
if pestana == "Rutas":
    seccion("Rutas", "Las rutas de Qrobús",
            "Qrobús tiene tres tipos principales de rutas: las troncales (naranja), que van por las avenidas "
            "principales; las locales (amarillo), que recorren el interior de las colonias; y las complementarias (verde), que "
            "conectan otras zonas.")
    lv = rutas[rutas["viajes_lv"] > 0]
    fila_tarjetas([
        (formato(len(rutas)), "Rutas con servicio"),
        (formato(rutas["viajes_lv"].sum()), "Viajes al día entre semana"),
        (f"{lv['intervalo_min'].median():.0f} min", "Tiempo típico de espera entre camiones"),
        (f"{lv['duracion_mediana_min'].median():.0f} min", "Duración típica de un recorrido completo"),
    ])


    # ---- horario del servicio y fin de semana
    por_hora = cargar_por_hora()
    seccion("Horario", "¿A qué hora hay más camiones en la calle?",
            "Número de viajes en servicio a cada hora del día. Un viaje cuenta mientras el camión está haciendo su "
            "recorrido.")
    if por_hora is not None:
        lv_hora = por_hora[por_hora["tipo_dia"] == "Lunes a viernes"].sort_values("hora")
        pico = lv_hora.loc[lv_hora["camiones"].idxmax()]
        noche = lv_hora[lv_hora["hora"] == 22]["camiones"].sum()
        izq, der = st.columns([2, 1], gap="large")
        with izq:
            grafica(grafica_por_hora(por_hora))
        with der:
            st.write("")
            st.markdown(tarjeta(formato(pico["camiones"]), f"Viajes en servicio a las {int(pico['hora'])}:00, "
                                                            "la hora con más servicio"), unsafe_allow_html=True)
            st.markdown(tarjeta(formato(noche), "Viajes en servicio a las 22:00, cuando el servicio empieza a "
                                               "terminar", noche < pico["camiones"] * 0.5), unsafe_allow_html=True)
    else:
        st.info("Para ver esta gráfica, vuelve a correr el notebook para generar el archivo camiones_por_hora.csv.")

    viajes_dia = {"Lunes a viernes": rutas["viajes_lv"].sum(), "Sábado": rutas["viajes_sab"].sum(),
                  "Domingo": rutas["viajes_dom"].sum()}
    menos_dom = (1 - viajes_dia["Domingo"] / viajes_dia["Lunes a viernes"]) * 100
    seccion("Fin de semana", "Entre semana vs. fin de semana",
            f"En domingo hay {menos_dom:.0f}% menos viajes que en un día entre semana.")
    fila_tarjetas([(formato(v), f"Viajes en un {k.lower()}" if k != "Lunes a viernes" else "Viajes en un día entre semana")
                   for k, v in viajes_dia.items()])
    grafica(grafica_barras(list(viajes_dia.values()), list(viajes_dia.keys()), [AZUL, AZUL_CLARO, "#8a8a8a"],
                           [f"{formato(v)} viajes" for v in viajes_dia.values()], 220))

    seccion("Ranking", "Las 15 rutas con más viajes al día")
    top_rutas = rutas.sort_values("viajes_lv", ascending=False).head(15).iloc[::-1]
    etiquetas = (top_rutas["clave"] + "   " + top_rutas["nombre"].str.slice(0, 38)).tolist()
    hover = [f"Ruta {t}, frecuencia de {i:.0f} min" if pd.notna(i) else f"Ruta {t}"
             for t, i in zip(top_rutas["tipo_ruta"], top_rutas["intervalo_min"])]
    grafica(grafica_barras(top_rutas["viajes_lv"], etiquetas, top_rutas["color"].tolist(), hover, 560))

    seccion("Buscador", "Busca una ruta")
    rutas["opcion"] = rutas["clave"] + ": " + rutas["nombre"]
    orden = rutas.sort_values("viajes_lv", ascending=False)
    eleccion = st.selectbox("Elige una ruta (están ordenadas de la que hace más viajes a la que hace menos)",
                            orden["opcion"].tolist())
    r = rutas[rutas["opcion"] == eleccion].iloc[0]

    st.markdown(f'<span class="pastilla" style="background:{r["color"]}">{r["clave"]}</span>'
                f'<span class="nombre-ruta">{r["nombre"]}</span>', unsafe_allow_html=True)
    horario = f"{r['primera_salida']} a {r['ultima_salida']}" if pd.notna(r["primera_salida"]) else "Sin servicio"
    intervalo = f"{r['intervalo_min']:.0f} min" if pd.notna(r["intervalo_min"]) else "-"
    duracion = f"{r['duracion_mediana_min']:.0f} min" if pd.notna(r["duracion_mediana_min"]) else "-"
    fila_tarjetas([
        (r["tipo_ruta"], "Tipo de ruta"),
        (horario, "Horario entre semana"),
        (intervalo, "Tiempo de espera entre camiones"),
        (duracion, f"Duración del recorrido ({formato(r['n_paradas'])} paradas)"),
    ])

    if (recorridos["route_id"] == r["route_id"]).any():
        mostrar_mapa(html_mapa_ruta(r["route_id"], r["color"], VERSION_MAPAS), 480)
        n_sentidos = recorridos.loc[recorridos["route_id"] == r["route_id"], "direction_id"].nunique()
        if n_sentidos == 1:
            explicacion = "Esta ruta solo tiene registrado un sentido en los datos (normalmente es un circuito)."
        else:
            explicacion = "La línea de color es la ida y la gris el regreso."
        st.caption(explicacion + " El recorrido se dibuja uniendo las paradas en orden, porque los datos no "
                   "incluyen el trazo exacto por las calles.")

    seccion("Paradas", "Las 10 paradas más transitadas",
            "Número de camiones al día entre semana, sumando todas las rutas que dan servicio en cada parada.")
    top_paradas = paradas.sort_values(["pasadas_lv", "n_rutas"], ascending=False).head(10).iloc[::-1].copy()
    top_paradas["etiqueta"] = top_paradas["nombre"].str.slice(0, 45)
    top_paradas["etiqueta"] = top_paradas["etiqueta"] + top_paradas.groupby("etiqueta").cumcount().map(
        lambda k: "" if k == 0 else f" ({k + 1})")
    hover = [f"{n} rutas, {m}" for n, m in zip(top_paradas["n_rutas"], top_paradas["municipio"])]
    grafica(grafica_barras(top_paradas["pasadas_lv"], top_paradas["etiqueta"], AZUL, hover, 440))

# ------------------------------------------------------------------ metodología
if pestana == "Metodología":
    seccion("Metodología", "¿Cómo se hizo este proyecto?",
            "Qronecta es el proyecto que hice como parte de mi estadía en el TSU en Datos e "
            "Inteligencia Artificial. La pregunta que quería responder era: ¿cómo están distribuidas las rutas y paradas del "
            "transporte público en Querétaro y qué zonas tienen una mayor concentración de transporte?")

    pasos = [
        ("Datos", "Reuní los datos oficiales de Qrobús y los mapas y la población del INEGI."),
        ("Limpieza", "Revisé y corregí errores: paradas repetidas, viajes con horarios imposibles, etc."),
        ("Base de datos", "Organicé todo en una base de datos con tablas de rutas, paradas y viajes."),
        ("Análisis", "Ubiqué cada parada en su zona y calculé cuánta gente vive a menos de 500 m de una."),
        ("Resultados", "Hice mapas, gráficas y esta página para mostrar lo que encontré."),
    ]
    for i, (col, (titulo, texto)) in enumerate(zip(st.columns(len(pasos), gap="medium"), pasos), start=1):
        col.markdown(f'<div class="paso"><div class="numero-paso">{i:02d}</div><div class="titulo">{titulo}</div>'
                     f'<div class="texto">{texto}</div></div>', unsafe_allow_html=True)

    izq, der = st.columns([1, 1], gap="large")
    with izq:
        seccion("Glosario", "Palabras que se usan en la página")
        with st.expander("¿Qué es un AGEB?"):
            st.markdown("Es la forma en que el INEGI divide las ciudades en zonas pequeñas para contar a la gente. "
                        "Un AGEB urbano es un grupo de manzanas, más o menos del tamaño de una colonia. En esta "
                        "página cada zona pintada del mapa es un AGEB.")
        with st.expander("¿Qué significa tener cobertura?"):
            st.markdown("Que la persona vive a **menos de 500 metros** de una parada, que son unos 6 o 7 minutos caminando. "
                        "Para calcularlo dibujé un círculo de 500 m alrededor de cada parada y medí qué parte de "
                        "cada zona queda dentro. Si el 60% de una zona queda dentro, se cuenta que el 60% de su "
                        "gente tiene cobertura.")
        with st.expander("¿Qué es la buena frecuencia?"):
            st.markdown(f"Una parada tiene buena frecuencia si recibe **{PASADAS_FRECUENTE} camiones o más al día** "
                        "entre semana, más o menos uno cada 15 minutos. La cercanía sirve de poco si el tiempo de "
                        "espera es de una hora.")
        with st.expander("¿Qué son los camiones al día?"):
            st.markdown("Es el número de camiones que dan servicio en una parada en un día entre semana, sumando "
                        "todas las rutas. Si en una parada dan servicio 3 rutas y cada una lo hace 50 veces, son 150 "
                        "camiones al día.")
        with st.expander("¿Qué es una zona con poca cobertura?"):
            st.markdown(f"Una zona donde menos del **{COBERTURA_BAJA}%** de su área queda a 500 m de una parada. "
                        "Es decir, la mayoría de la gente que vive ahí tiene que caminar mucho para tomar el camión.")
    with der:
        seccion("Fuentes", "De dónde salen los datos")
        st.markdown(
            "- **Rutas, paradas y horarios:** datos GTFS de Qrobús, publicados por la Agencia de Movilidad del "
            "Estado de Querétaro ([qrobus.gob.mx](https://qrobus.gob.mx/gtfs/latest)). Horarios vigentes de "
            "octubre 2025 a octubre 2026.\n"
            "- **Mapas de municipios, localidades y AGEB:** Marco Geoestadístico 2020, INEGI.\n"
            "- **Población y viviendas:** Censo de Población y Vivienda 2020, INEGI.")
        seccion("Limitaciones", "Lo que hay que tomar en cuenta")
        st.markdown(
            "- Solo se incluye el sistema **Qrobús**. Algunas localidades pueden tener camiones suburbanos o "
            "foráneos que no aparecen en estos datos.\n"
            "- Se supone que la gente está repartida de forma pareja dentro de cada zona.\n"
            "- La distancia de 500 m se mide en línea recta, no por las calles.\n"
            "- La población es del Censo 2020; algunas zonas nuevas pueden tener más gente hoy.\n"
            "- Los datos no traen el trazo exacto de las rutas, por eso se dibujan uniendo paradas.")

    # ---- descarga de datos
    seccion("Datos abiertos", "Consulta los datos",
            "Todas las tablas que usa esta página, en formato CSV para abrirlas en Excel, Power BI o Python.")
    st.download_button("Guardar datos (ZIP)", data=zip_de_datos(), file_name="transporte_queretaro_datos.zip",
                       mime="application/zip")

    # ---- sobre mí
    seccion("Sobre mí", AUTOR)
    st.markdown(
        f"Soy estudiante del **{CARRERA}** en la **{UNIVERSIDAD}**. Hice este proyecto para mi estadía porque "
        "quería trabajar con datos reales de mi ciudad y mostrar los resultados de una forma que cualquier "
        "persona pueda entender, sepa o no de programación.")
    links = [(nombre, url) for nombre, url in [("GitHub", GITHUB), ("LinkedIn", LINKEDIN),
                                              ("Correo", f"mailto:{CORREO}" if CORREO else "")] if url]
    if links:
        st.markdown(" &nbsp;&nbsp;/&nbsp;&nbsp; ".join(f"[{n}]({u})" for n, u in links), unsafe_allow_html=True)

st.markdown('<div class="pie">Qronecta &nbsp;/&nbsp; Javier Yael Narváez Olguín &nbsp;/&nbsp; TSU en Datos e Inteligencia Artificial'
            '&nbsp;/&nbsp; Proyecto de estadía</div>', unsafe_allow_html=True)

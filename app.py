"""
Inteligencia Artificial — versión web (Streamlit) de la app de escritorio.
Ejecutar localmente con:  streamlit run app.py
"""

import html
import os
import unicodedata

import streamlit as st

import contenido as C

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(BASE_DIR, "imagenes")
DOC = os.path.join(BASE_DIR, "documentos")

TITULO_APP = "Inteligencia Artificial"

st.set_page_config(page_title=TITULO_APP, layout="wide")


# ----------------------------------------------------------------------------
# Utilidades
# ----------------------------------------------------------------------------
def normalizar(texto: str) -> str:
    sin = unicodedata.normalize("NFKD", texto)
    return "".join(c for c in sin if not unicodedata.combining(c)).lower().strip()


def encabezado(titulo: str):
    st.header(titulo, divider="red")


def existe(ruta: str) -> bool:
    return bool(ruta) and os.path.exists(ruta)


def mostrar_imagen(ruta: str, **kwargs):
    if existe(ruta):
        st.image(ruta, **kwargs)
    else:
        st.warning(f"No se encontró la imagen: {os.path.basename(ruta)}")


@st.cache_data(show_spinner="Cargando documento...")
def paginas_pdf(ruta: str, zoom: float = 1.8) -> list:
    import fitz  # PyMuPDF

    paginas = []
    with fitz.open(ruta) as doc:
        for pagina in doc:
            pix = pagina.get_pixmap(matrix=fitz.Matrix(zoom, zoom))
            paginas.append(pix.tobytes("png"))
    return paginas


def mostrar_pdf(nombre: str):
    ruta = os.path.join(DOC, nombre)
    if not existe(ruta):
        st.warning(f"No se encontró el documento: {nombre}")
        return
    with open(ruta, "rb") as f:
        st.download_button("⬇️ Descargar PDF", f.read(), file_name=nombre,
                           mime="application/pdf")
    for i, png in enumerate(paginas_pdf(ruta), start=1):
        st.image(png, width="stretch", caption=f"Página {i}")


def _runs_a_html(parrafo) -> str:
    partes = []
    for run in parrafo.runs:
        if not run.text:
            continue
        t = html.escape(run.text)
        if run.bold:
            t = f"<b>{t}</b>"
        if run.italic:
            t = f"<i>{t}</i>"
        if run.underline:
            t = f"<u>{t}</u>"
        partes.append(t)
    return "".join(partes)


@st.cache_data(show_spinner="Cargando documento...")
def word_a_html(ruta: str) -> str:
    import docx
    from docx.table import Table
    from docx.text.paragraph import Paragraph

    doc = docx.Document(ruta)
    bloques = []
    for hijo in doc.element.body.iterchildren():
        etiqueta = hijo.tag.rsplit("}", 1)[-1]
        if etiqueta == "p":
            p = Paragraph(hijo, doc)
            contenido = _runs_a_html(p)
            if not contenido.strip():
                continue
            nombre = (p.style.name if p.style is not None else "").lower()
            if nombre in ("title", "título"):
                bloques.append(f"<h2>{contenido}</h2>")
            elif nombre.startswith(("heading ", "título ", "encabezado ")):
                bloques.append(f"<h3>{contenido}</h3>")
            else:
                alin = int(p.alignment) if p.alignment is not None else 3
                estilo = {1: "center", 2: "right"}.get(alin, "justify")
                bloques.append(f'<p style="text-align:{estilo}">{contenido}</p>')
        elif etiqueta == "tbl":
            t = Table(hijo, doc)
            filas = []
            for r, fila in enumerate(t.rows):
                celdas, previa = [], None
                for c in fila.cells:
                    if c._tc is previa:
                        continue
                    previa = c._tc
                    tag = "th" if r == 0 else "td"
                    celdas.append(f"<{tag} style='border:1px solid gray;padding:4px 8px'>"
                                  f"{html.escape(c.text.strip())}</{tag}>")
                filas.append("<tr>" + "".join(celdas) + "</tr>")
            bloques.append("<table style='border-collapse:collapse;margin-bottom:12px'>"
                           + "".join(filas) + "</table>")
    return "\n".join(bloques)


def mostrar_word(nombre: str):
    ruta = os.path.join(DOC, nombre)
    if not existe(ruta):
        st.warning(f"No se encontró el documento: {nombre}")
        return
    with open(ruta, "rb") as f:
        st.download_button(
            "⬇️ Descargar Word", f.read(), file_name=nombre,
            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )
    try:
        st.markdown(word_a_html(ruta), unsafe_allow_html=True)
    except Exception as e:  # noqa: BLE001
        st.error(f"No se pudo mostrar el documento: {e}")


# ----------------------------------------------------------------------------
# Secciones
# ----------------------------------------------------------------------------
def seccion_portada():
    st.markdown(f"<h1 style='text-align:center'>{TITULO_APP}</h1>", unsafe_allow_html=True)
    _, centro, _ = st.columns([1, 1, 1])
    with centro:
        mostrar_imagen(os.path.join(IMG, "portada.png"), width="stretch")
    st.caption("Elige una sección en el menú de arriba o usa el buscador.")
    st.write("")
    cols = st.columns(len(C.LINKS_INICIO))
    for col, (texto, url) in zip(cols, C.LINKS_INICIO):
        with col:
            if url.startswith("seccion:"):
                st.button(texto, key=f"link_{texto}", width="stretch",
                          on_click=lambda t=url[len("seccion:"):]: st.session_state.update(seccion=t))
            elif url:
                st.link_button(texto, url, width="stretch")
            else:
                st.button(f"{texto} (enlace pendiente)", key=f"link_{texto}",
                          disabled=True, width="stretch")


def seccion_concepto():
    encabezado("¿Qué es la IA?")
    st.subheader("¿Qué es la Inteligencia Artificial?")
    st.write(C.TEXTO_DEFINICION_IA)
    st.write("")
    cols = st.columns(len(C.IMAGENES_BANNER))
    for col, (archivo, _ancho) in zip(cols, C.IMAGENES_BANNER):
        with col:
            mostrar_imagen(os.path.join(IMG, "concepto", archivo), width="stretch")


def seccion_antecedentes():
    encabezado("Antecedentes de la IA")
    mostrar_imagen(os.path.join(IMG, "antecedentes", "LineaTiempo.png"), width="stretch")


def seccion_clasificacion():
    encabezado("Clasificación de la IA")
    tipos = list(C.TIPOS_IA)
    if st.session_state.get("sub_tipo") not in tipos:
        st.session_state["sub_tipo"] = tipos[0]
    tipo = st.selectbox("Selecciona un tipo de IA", tipos, key="sub_tipo")
    info = C.TIPOS_IA[tipo]
    _, centro, _ = st.columns([1, 2, 1])
    with centro:
        mostrar_imagen(os.path.join(BASE_DIR, info["imagen"]), width="stretch")


def seccion_herramientas():
    encabezado("Herramienta que utilizo")
    for nombre, definicion, url, logo in C.HERRAMIENTAS:
        col_logo, col_texto = st.columns([1, 8], vertical_alignment="center")
        with col_logo:
            ruta = os.path.join(IMG, "herramientas", logo)
            if existe(ruta):
                st.image(ruta, width=64)
        with col_texto:
            enlace = url.replace("https://", "").rstrip("/")
            with st.container(border=True):
                st.subheader(nombre)
                st.write(definicion)
                st.markdown(f"🌐 [{enlace}]({url})")


def seccion_disciplinas():
    encabezado("Disciplinas que formaron las bases")
    st.write(C.INTRO)
    st.write("")
    for titulo, cuerpo in C.DISCIPLINAS:
        with st.container(border=True):
            st.subheader(titulo)
            st.write(cuerpo)


def seccion_esquema():
    encabezado("Esquema de Sistema Inteligente")
    mostrar_imagen(os.path.join(IMG, "esquema", "EsquemaSistemaInteligente.png"),
                   width="stretch")


def seccion_glosario():
    encabezado("Glosario")
    terminos = list(C.TERMINOS)
    if st.session_state.get("sub_termino") not in terminos:
        st.session_state["sub_termino"] = terminos[0]

    izq, der = st.columns([2, 3])
    with izq:
        st.markdown(f"**Términos ({len(terminos)})**")
        st.radio("Términos", terminos, key="sub_termino", label_visibility="collapsed")
    with der:
        termino = st.session_state["sub_termino"]
        idx = terminos.index(termino) + 1
        with st.container(border=True):
            st.subheader(f"{idx}. {termino}")
            st.write(C.TERMINOS[termino])


def seccion_ensayo():
    encabezado("Ensayo")
    mostrar_pdf("SubProducto5.pdf")


def seccion_busquedas():
    encabezado("Búsquedas de algoritmo")
    mostrar_word("Subproducto1_Unidad2.docx")


def seccion_clasif_busqueda():
    encabezado("Clasificación de búsqueda de algoritmo")
    mostrar_pdf("ClasificacionBusquedaAlgoritmo.pdf")


def seccion_producto():
    encabezado("Producto")
    st.write(C.DESCRIPCION_PRODUCTO)
    video = C.VIDEO_PRODUCTO
    if not video:  # buscar documentos/producto.mp4 | .webm | .mov
        for ext in ("mp4", "webm", "mov"):
            if os.path.exists(os.path.join(BASE_DIR, DOC, f"producto.{ext}")):
                video = f"{DOC}/producto.{ext}"
                break
    if not video:
        st.info("El video del producto se agregará próximamente.")
    elif video.startswith("http"):
        st.video(video)
    else:
        ruta = os.path.join(BASE_DIR, video)
        if os.path.exists(ruta):
            st.video(ruta)
        else:
            st.warning(f"No se encontró el video: {video}")


def seccion_alg_busqueda():
    encabezado("Algoritmos De Búsqueda Ciega, Heurística y Algoritmos Evolutivos")
    mostrar_pdf("Subproducto2_Unidad2.pdf")


def seccion_aprendizaje():
    encabezado("Aprendizaje Automático")
    mostrar_pdf("Subproducto1_Unidad3.pdf")


def seccion_supervisado():
    encabezado("Aprendizaje Automático Supervisado")
    mostrar_pdf("Subproducto2_Unidad3.pdf")


def seccion_no_supervisado():
    encabezado("Aprendizaje Automático No Supervisado")
    mostrar_pdf("Subproducto3_Unidad3.pdf")


# (clave, título, función, nombre de la clave de sub-opción o None, lista de sub-opciones)
SECCIONES = [
    ("portada", "🏠 Inicio", seccion_portada, None, []),
    ("concepto", "¿Qué es la IA?", seccion_concepto, None, []),
    ("antecedentes", "Antecedentes de la IA", seccion_antecedentes, None, []),
    ("clasificacion", "Clasificación de la IA", seccion_clasificacion, "sub_tipo", list(C.TIPOS_IA)),
    ("herramientas", "Herramienta que utilizo", seccion_herramientas, None, []),
    ("disciplinas", "Disciplinas que formaron las bases", seccion_disciplinas, None, []),
    ("esquema", "Esquema de Sistema Inteligente", seccion_esquema, None, []),
    ("producto", "Producto", seccion_producto, None, []),
    ("alg_busqueda", "Algoritmos De Búsqueda Ciega, Heurística y Algoritmos Evolutivos", seccion_alg_busqueda, None, []),
    ("aprendizaje", "Aprendizaje Automático", seccion_aprendizaje, None, []),
    ("supervisado", "Aprendizaje Automático Supervisado", seccion_supervisado, None, []),
    ("no_supervisado", "Aprendizaje Automático No Supervisado", seccion_no_supervisado, None, []),
    ("glosario", "Glosario", seccion_glosario, "sub_termino", list(C.TERMINOS)),
    ("ensayo", "Ensayo", seccion_ensayo, None, []),
    ("busquedas", "Búsquedas de algoritmo", seccion_busquedas, None, []),
    ("clasif_busqueda", "Clasificación de búsqueda de algoritmo", seccion_clasif_busqueda, None, []),
]
TITULOS = [s[1] for s in SECCIONES]


# ----------------------------------------------------------------------------
# Navegación y buscador (barra superior)
# ----------------------------------------------------------------------------
INICIO = TITULOS[0]
if "seccion" not in st.session_state:
    st.session_state["seccion"] = INICIO

# Opciones del buscador: cada sección y cada sub-opción (tipos de IA, términos del glosario)
OPCIONES = {}
for _clave, _titulo, _f, _clave_sub, _subs in SECCIONES[1:]:
    OPCIONES[_titulo] = (_titulo, None, None)
    for _s in _subs:
        OPCIONES[f"{_s} · {_titulo}"] = (_titulo, _clave_sub, _s)


def ir_inicio():
    st.session_state["seccion"] = INICIO
    st.session_state["nav"] = None


def ir_a_opcion():
    elegido = st.session_state.get("nav")
    if elegido in OPCIONES:
        titulo, clave_sub, sub = OPCIONES[elegido]
        st.session_state["seccion"] = titulo
        if clave_sub and sub:
            st.session_state[clave_sub] = sub
    st.session_state["nav"] = None


with st.container(border=True):
    c_inicio, c_buscar = st.columns([1, 8], vertical_alignment="center")
    with c_inicio:
        st.button("🏠", key="btn_inicio", on_click=ir_inicio, width="stretch",
                  help="Ir al inicio")
    with c_buscar:
        st.selectbox("Sección", list(OPCIONES), index=None, key="nav",
                     placeholder="Buscar o elegir una sección...",
                     label_visibility="collapsed", on_change=ir_a_opcion)

# ----------------------------------------------------------------------------
# Contenido
# ----------------------------------------------------------------------------
for _clave, titulo, funcion, _cs, _subs in SECCIONES:
    if titulo == st.session_state["seccion"]:
        funcion()
        break

"""SIP Alerta Río — interfaz Tkinter conectada a semillasf (MySQL/MariaDB)."""

from pathlib import Path
from datetime import date
import io
import tempfile
import base_datos as db
from mapa_dinamico import VistaGeografica
from paneles_sip import VistaEstadisticas, VistaUsuarios, VistaSolicitudes, VistaConexion, editar_dialogo
import random
import secrets
import os
import sys
import subprocess
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, simpledialog
from PIL import Image, ImageTk, ImageOps, ImageDraw


# Caché de pantalla; la fuente de verdad es MySQL/MariaDB.
comunidades, afectaciones, marcadores = [], [], []

TIPOS_COMUNIDAD = ["Sin clasificar", "Indígena", "Campesina", "Afro originaria", "Urbana"]
MUNICIPIOS = ["Guanay", "Chulumani"]
TIPOS_DANO = ["Río contaminado", "Cauce desviado", "Maquinaria sin permiso",
              "Cultivos dañados", "Inundación", "Deforestación", "Tala de árboles", "Pérdida de fuentes de agua",
              "Conflictos comunitarios", "Afectación de animales silvestres", "Abandono de territorios agrícolas",
              "Contaminación por mercurio", "Daño a caminos y puentes", "Falta de control territorial",
              "Erosión y deslizamiento de suelos", "Pérdida de biodiversidad", "Afectación de salud pública",
              "Sedimentación de ríos", "Contaminación acústica por maquinaria"]
ESTADOS = ["Pendiente", "En proceso", "Validada", "Resuelta", "Rechazada"]

# Formatos permitidos para adjuntar evidencias a una denuncia.
EXTENSIONES_IMAGEN = {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".tif", ".tiff", ".heic"}
EXTENSIONES_VIDEO = {".mp4", ".mov", ".avi", ".mkv", ".webm", ".wmv", ".mpeg", ".mpg", ".3gp"}
EXTENSIONES_AUDIO = {".mp3", ".wav", ".m4a", ".aac", ".ogg", ".flac", ".wma", ".opus"}
EXTENSIONES_PERMITIDAS = EXTENSIONES_IMAGEN | EXTENSIONES_VIDEO | EXTENSIONES_AUDIO

FILTROS_EVIDENCIA = [
    ("Archivos multimedia", "*.jpg *.jpeg *.png *.gif *.bmp *.webp *.tif *.tiff *.heic *.mp4 *.mov *.avi *.mkv *.webm *.wmv *.mpeg *.mpg *.3gp *.mp3 *.wav *.m4a *.aac *.ogg *.flac *.wma *.opus"),
    ("Fotos e imágenes", "*.jpg *.jpeg *.png *.gif *.bmp *.webp *.tif *.tiff *.heic"),
    ("Videos", "*.mp4 *.mov *.avi *.mkv *.webm *.wmv *.mpeg *.mpg *.3gp"),
    ("Audios", "*.mp3 *.wav *.m4a *.aac *.ogg *.flac *.wma *.opus"),
    ("Todos los archivos", "*.*"),
]


def clasificar_evidencia(ruta):
    """Devuelve Foto, Video o Audio según la extensión del archivo."""
    extension = Path(ruta).suffix.lower()
    if extension in EXTENSIONES_IMAGEN:
        return "Foto"
    if extension in EXTENSIONES_VIDEO:
        return "Video"
    if extension in EXTENSIONES_AUDIO:
        return "Audio"
    return "Archivo multimedia"

COLOR_FONDO = "#DDF3DD"
COLOR_TEXTO = "#1F3D2B"
COLOR_TITULO = "#1F5D38"

# Colores del panel principal (menú lateral, tarjetas y mapa)
COLOR_SIDEBAR = "#0E4F2C"
COLOR_SIDEBAR_HOVER = "#17663C"
COLOR_ACTIVO = "#53B13E"
COLOR_AMARILLO = "#FFD83D"
COLOR_PIN = {"critica": "#E53935", "riesgo": "#FBC02D", "atendida": "#43A047"}
ESTADO_ESTILO = {            # estado: (fondo, texto)
    "Pendiente": ("#FFF3CD", "#795600"),
    "Validada": ("#C8E6C9", "#1B5E20"),
    "Rechazada": ("#FFCDD2", "#B71C1C"),
    "Denunciada": ("#FFE9A8", "#6D4C00"),
    "En inspección": ("#FFE9A8", "#6D4C00"),
    "Atendida": ("#C8E6C9", "#1B5E20"),
    "Sin respuesta": ("#FFCDD2", "#B71C1C"),
}


def siguiente_id(lista):
    return max((x["id"] for x in lista), default=0) + 1


def municipio_de_comunidad(nombre):
    for c in comunidades:
        if c["nombre"] == nombre:
            return c["municipio"]
    return ""


def nivel_estado(estado):
    """Clasifica una afectación para el mapa: crítica, riesgo o atendida."""
    if estado in ("Sin respuesta", "Denunciada"):
        return "critica"
    if estado == "Atendida":
        return "atendida"
    return "riesgo"


def fecha_dmy(fecha_iso):
    """2026-10-05 -> 05/10/2026"""
    return f"{fecha_iso[8:10]}/{fecha_iso[5:7]}/{fecha_iso[:4]}"


def mostrar_detalle_afectacion(a, app):
    """Muestra los datos de una denuncia y permite abrir sus evidencias adjuntas."""
    ventana = tk.Toplevel()
    ventana.title(f"Detalle de la demanda {a['fecha'][:4]}-{a['id']:04d}")
    ventana.geometry("760x500")
    ventana.minsize(620, 400)
    ventana.configure(bg=COLOR_FONDO)
    ventana.transient(tk._default_root)

    encabezado = tk.Frame(ventana, bg=COLOR_FONDO)
    encabezado.pack(fill="x", padx=18, pady=(16, 8))
    tk.Label(encabezado, text=f"Demanda {a['fecha'][:4]}-{a['id']:04d}",
             bg=COLOR_FONDO, fg=COLOR_TITULO,
             font=("Arial", 15, "bold")).pack(anchor="w")
    detalle = (
        f"Fecha: {fecha_dmy(a['fecha'])}     |     Municipio: {municipio_de_comunidad(a['comunidad'])}\n"
        f"Comunidad: {a['comunidad']}     |     Tipo de daño: {a['tipo']}\n"
        f"Estado: {a['estado']} | Ediciones: {a.get('ediciones',0)} | Solicitud: {a.get('solicitud') or '—'}\n"
        f"Ubicación: {a.get('latitud') if a.get('latitud') is not None else 'Sin ubicar'}, {a.get('longitud') if a.get('longitud') is not None else '—'} | Nivel: {a.get('nivel_zona') or 'Sin clasificar'}\n"
        f"Área estimada: {a.get('area_ha') if a.get('area_ha') is not None else 'Sin medición'} ha\n"
        + ("Registro de prueba.\n" if a.get('es_simulada') else "") + (f"Observación técnica: {a['nota_tecnica']}\n" if a.get('nota_tecnica') else "") + f"Descripción: {a.get('descripcion') or 'Sin descripción'}"
    )
    tk.Label(encabezado, text=detalle, bg=COLOR_FONDO, fg=COLOR_TEXTO,
             font=("Arial", 10), justify="left", anchor="w",
             wraplength=710).pack(fill="x", pady=(8, 0))

    caja = ttk.LabelFrame(ventana, text="Evidencias adjuntas", padding=10)
    caja.pack(fill="both", expand=True, padx=18, pady=8)
    evidencias = a.get("evidencias", [])

    if not evidencias:
        ttk.Label(caja, text="Esta denuncia no tiene evidencias adjuntas.").pack(anchor="w", pady=8)
    else:
        tabla = ttk.Treeview(caja, columns=("tipo", "archivo", "descripcion"),
                             show="headings", height=9)
        tabla.heading("tipo", text="Tipo")
        tabla.heading("archivo", text="Archivo")
        tabla.heading("descripcion", text="Descripción de la evidencia")
        tabla.column("tipo", width=85, stretch=False)
        tabla.column("archivo", width=190, stretch=False)
        tabla.column("descripcion", width=360, stretch=True)
        tabla.pack(fill="both", expand=True)

        for indice, evidencia in enumerate(evidencias):
            tabla.insert("", tk.END, iid=str(indice), values=(
                evidencia.get("tipo", "Multimedia"),
                evidencia.get("nombre", "Archivo"),
                evidencia.get("descripcion", "Sin descripción")
            ))

        def abrir_evidencia():
            seleccion = tabla.selection()
            if not seleccion:
                messagebox.showinfo("Selecciona una evidencia",
                                    "Selecciona primero el archivo que deseas abrir.", parent=ventana)
                return
            evidencia = evidencias[int(seleccion[0])]
            try:
                contenido = db.leer_evidencia(app.id_usuario, app.rol_actual, evidencia["id"], a["id"])
                if contenido is None:
                    messagebox.showerror("Archivo no disponible", "Esta evidencia antigua no tiene contenido almacenado en SQL.", parent=ventana)
                    return
                extension = Path(evidencia.get("nombre") or "").suffix.lower()
                if extension not in EXTENSIONES_PERMITIDAS:
                    raise ValueError("Formato de evidencia no permitido.")
                ruta = Path(app.cache.name) / f"evidencia_{evidencia['id']}_{secrets.token_hex(4)}{extension}"
                ruta.write_bytes(contenido)
            except Exception as exc:
                messagebox.showerror("Error de evidencia", str(exc), parent=ventana)
                return
            try:
                if os.name == "nt":
                    os.startfile(str(ruta))
                elif sys.platform == "darwin":
                    subprocess.Popen(["open", str(ruta)])
                else:
                    subprocess.Popen(["xdg-open", str(ruta)])
            except OSError as exc:
                messagebox.showerror("No se pudo abrir", str(exc), parent=ventana)

        ttk.Button(caja, text="Abrir evidencia seleccionada",
                   command=abrir_evidencia).pack(anchor="e", pady=(8, 0))

    ttk.Button(ventana, text="Cerrar", command=ventana.destroy).pack(pady=(0, 14))
    ventana.grab_set()


def crear_tarjeta(padre, titulo, icono=""):
    """Tarjeta blanca con encabezado verde. Devuelve (tarjeta, cabecera, cuerpo)."""
    tarjeta = tk.Frame(padre, bg="white", highlightbackground="#B9DDBA", highlightthickness=1)
    cabecera = tk.Frame(tarjeta, bg="white")
    cabecera.pack(fill="x", padx=10, pady=(7, 3))
    tk.Label(cabecera, text=f"{icono}  {titulo}".strip(), bg="white", fg=COLOR_TITULO,
             font=("Arial", 11, "bold")).pack(side="left")
    cuerpo = tk.Frame(tarjeta, bg="white")
    cuerpo.pack(fill="both", expand=True, padx=8, pady=(0, 8))
    return tarjeta, cabecera, cuerpo


# ---------------- Pestaña: Comunidades ----------------
class PestanaComunidades(ttk.Frame):
    def __init__(self, padre, al_cambiar, app):
        super().__init__(padre, padding=10)
        self.app = app
        self.al_cambiar = al_cambiar

        form = ttk.LabelFrame(self, text="Nueva comunidad", padding=10)
        form.pack(fill="x")

        ttk.Label(form, text="Nombre:").grid(row=0, column=0, sticky="w")
        self.nombre = ttk.Entry(form, width=30)
        self.nombre.grid(row=0, column=1, padx=5, pady=3)

        ttk.Label(form, text="Municipio:").grid(row=1, column=0, sticky="w")
        self.var_municipio = tk.StringVar(value=MUNICIPIOS[0])
        self.municipio = ttk.Combobox(form, textvariable=self.var_municipio,
                                      values=MUNICIPIOS, state="readonly", width=27)
        self.municipio.grid(row=1, column=1, padx=5, pady=3)

        ttk.Label(form, text="Tipo:").grid(row=2, column=0, sticky="w")
        self.var_tipo = tk.StringVar(value=TIPOS_COMUNIDAD[0])
        self.tipo = ttk.Combobox(form, textvariable=self.var_tipo,
                                 values=TIPOS_COMUNIDAD, state="readonly", width=27)
        self.tipo.grid(row=2, column=1, padx=5, pady=3)

        ttk.Button(form, text="Guardar", command=self.guardar).grid(row=3, column=1, sticky="e", pady=5)

        filtros = ttk.Frame(self)
        filtros.pack(fill="x", pady=(10, 0))
        ttk.Label(filtros, text="Municipio:").pack(side="left")
        self.var_filtro = tk.StringVar(value="Todos")
        filtro = ttk.Combobox(filtros, textvariable=self.var_filtro,
                              values=["Todos"] + MUNICIPIOS, state="readonly", width=16)
        filtro.pack(side="left", padx=6)
        filtro.bind("<<ComboboxSelected>>", lambda e: self.refrescar())
        self.lbl_total = ttk.Label(filtros, text="")
        self.lbl_total.pack(side="right")

        cols = ("id", "nombre", "municipio", "tipo")
        contenedor = ttk.Frame(self)
        contenedor.pack(fill="both", expand=True, pady=10)
        self.tabla = ttk.Treeview(contenedor, columns=cols, show="headings", height=8)
        for c in cols:
            self.tabla.heading(c, text=c.capitalize())
        self.tabla.column("id", width=45, stretch=False)
        self.tabla.column("nombre", width=200)
        self.tabla.column("municipio", width=115)
        self.tabla.column("tipo", width=125)
        barra = ttk.Scrollbar(contenedor, orient="vertical", command=self.tabla.yview)
        self.tabla.configure(yscrollcommand=barra.set)
        barra.pack(side="right", fill="y")
        self.tabla.pack(side="left", fill="both", expand=True)

        self.refrescar()

    def guardar(self):
        if self.app.rol_actual not in db.REVISORES:
            return
        nombre = self.nombre.get().strip()
        municipio = self.var_municipio.get()
        tipo = self.var_tipo.get()
        if not nombre or not municipio or not tipo:
            messagebox.showwarning("Faltan datos", "Completa todos los campos.")
            return
        if any(c["nombre"].casefold() == nombre.casefold() for c in comunidades):
            messagebox.showwarning("Comunidad existente", "Ya existe una comunidad con ese nombre.")
            return
        if len(nombre) > 150:
            messagebox.showwarning("Nombre", "Máximo 150 caracteres.")
            return
        if not self.app.operacion(db.nueva_comunidad, self.app.id_usuario, nombre, municipio, tipo):
            return
        self.nombre.delete(0, tk.END)
        self.refrescar()
        self.al_cambiar()

    def refrescar(self):
        self.tabla.delete(*self.tabla.get_children())
        municipio = self.var_filtro.get()
        visibles = [c for c in comunidades if municipio == "Todos" or c["municipio"] == municipio]
        for c in visibles:
            self.tabla.insert("", tk.END, values=(c["id"], c["nombre"], c["municipio"], c["tipo"]))
        self.lbl_total.configure(text=f"Comunidades: {len(visibles)} de {len(comunidades)}")


# ---------------- Pestaña: Afectaciones ----------------
class PestanaAfectaciones(ttk.Frame):
    """modo: 'completo' (formulario + tabla), 'registrar' (solo formulario)
    o 'lista' (solo tabla con filtros para consultar las demandas)."""

    def __init__(self, padre, al_cambiar, app, modo="lista"):
        super().__init__(padre, padding=10)
        self.al_cambiar = al_cambiar
        self.modo = modo
        self.app = app
        self.tiene_form = modo == "registrar" and app.rol_actual in db.DENUNCIANTES
        self.tiene_tabla = modo == "lista"

        if self.tiene_form:
            self.crear_formulario()
        if self.tiene_tabla:
            self.crear_tabla()
        if self.tiene_form:
            self.actualizar_comunidades()
        if self.tiene_tabla:
            self.refrescar()

    def crear_formulario(self):
        form = ttk.LabelFrame(self, text="Nueva afectación", padding=10)
        form.pack(fill="x")
        ttk.Label(form, text="Las denuncias se envían al equipo técnico para su validación.").grid(row=7, column=0, columnspan=2, sticky="w")

        ttk.Label(form, text="Fecha (AAAA-MM-DD):").grid(row=0, column=0, sticky="w")
        self.fecha = ttk.Entry(form, width=30)
        self.fecha.insert(0, date.today().isoformat())
        self.fecha.grid(row=0, column=1, padx=5, pady=3)

        ttk.Label(form, text="Municipio:").grid(row=1, column=0, sticky="w")
        self.var_municipio = tk.StringVar(value=MUNICIPIOS[0])
        self.municipio = ttk.Combobox(form, textvariable=self.var_municipio,
                                      values=MUNICIPIOS, state="readonly", width=27)
        self.municipio.grid(row=1, column=1, padx=5, pady=3)
        self.municipio.bind("<<ComboboxSelected>>", lambda e: self.actualizar_comunidades())

        ttk.Label(form, text="Comunidad:").grid(row=2, column=0, sticky="w")
        self.var_comunidad = tk.StringVar()
        self.comunidad = ttk.Combobox(form, textvariable=self.var_comunidad,
                                      state="readonly", width=27)
        self.comunidad.grid(row=2, column=1, padx=5, pady=3)

        ttk.Label(form, text="Tipo de daño:").grid(row=3, column=0, sticky="w")
        self.var_tipo = tk.StringVar(value=TIPOS_DANO[0])
        self.tipo = ttk.Combobox(form, textvariable=self.var_tipo,
                                 values=TIPOS_DANO, state="readonly", width=27)
        self.tipo.grid(row=3, column=1, padx=5, pady=3)

        ttk.Label(form, text="Descripción:").grid(row=4, column=0, sticky="w")
        self.descripcion = ttk.Entry(form, width=30)
        self.descripcion.grid(row=4, column=1, padx=5, pady=3)

        # Evidencias: se puede adjuntar una o varias fotos, videos o grabaciones de audio.
        self.evidencias_pendientes = []
        self.archivo_evidencia_actual = None

        caja_evidencias = ttk.LabelFrame(
            form, text="Evidencias adjuntas (opcional: foto, video o audio)", padding=8
        )
        caja_evidencias.grid(row=5, column=0, columnspan=2, sticky="ew", padx=4, pady=(8, 5))
        caja_evidencias.columnconfigure(1, weight=1)

        ttk.Button(caja_evidencias, text="Seleccionar archivo",
                   command=self.seleccionar_archivo_evidencia).grid(
                       row=0, column=0, sticky="w", padx=(0, 8), pady=3)
        self.lbl_archivo_evidencia = ttk.Label(
            caja_evidencias, text="Ningún archivo seleccionado", width=48
        )
        self.lbl_archivo_evidencia.grid(row=0, column=1, sticky="w", pady=3)

        ttk.Label(caja_evidencias, text="Descripción de la evidencia:").grid(
            row=1, column=0, sticky="w", padx=(0, 8), pady=3)
        self.descripcion_evidencia = ttk.Entry(caja_evidencias, width=48)
        self.descripcion_evidencia.grid(row=1, column=1, sticky="ew", pady=3)

        ttk.Button(caja_evidencias, text="Añadir evidencia a la denuncia",
                   command=self.agregar_evidencia).grid(
                       row=2, column=1, sticky="e", pady=(4, 6))

        self.lista_evidencias = tk.Listbox(
            caja_evidencias, height=3, bg="#F4FFF4", fg=COLOR_TEXTO,
            selectbackground="#B7E4B8", selectforeground=COLOR_TEXTO,
            relief="solid", bd=1, font=("Arial", 9)
        )
        self.lista_evidencias.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(2, 4))
        ttk.Button(caja_evidencias, text="Quitar evidencia seleccionada",
                   command=self.quitar_evidencia).grid(row=4, column=1, sticky="e")

        ttk.Button(form, text="Guardar denuncia", command=self.guardar).grid(
            row=6, column=1, sticky="e", pady=7)

    def crear_tabla(self):
        if self.modo == "lista":
            titulo = "Validación de denuncias" if self.app.rol_actual in db.REVISORES else "Mis denuncias"
            ttk.Label(self, text=titulo, font=("Arial", 17, "bold")).pack(anchor="w", pady=(0, 8))
            filtros = ttk.LabelFrame(self, text="Filtrar denuncias", padding=8)
            filtros.pack(fill="x")
            ttk.Label(filtros, text="Estado:").pack(side="left")
            self.var_f_estado = tk.StringVar(value="Todos")
            f_estado = ttk.Combobox(filtros, textvariable=self.var_f_estado,
                                    values=["Todos"] + ESTADOS, state="readonly", width=15)
            f_estado.pack(side="left", padx=(5, 15))
            ttk.Label(filtros, text="Municipio:").pack(side="left")
            self.var_f_municipio = tk.StringVar(value="Todos")
            f_municipio = ttk.Combobox(filtros, textvariable=self.var_f_municipio,
                                       values=["Todos"] + MUNICIPIOS, state="readonly", width=15)
            f_municipio.pack(side="left", padx=5)
            f_estado.bind("<<ComboboxSelected>>", lambda e: self.refrescar())
            f_municipio.bind("<<ComboboxSelected>>", lambda e: self.refrescar())

        cols = ("id", "fecha", "comunidad", "tipo", "descripcion", "evidencias", "estado", "ediciones", "solicitud", "origen")
        titulos = {"id": "N°", "fecha": "Fecha", "comunidad": "Comunidad", "tipo": "Tipo",
                   "descripcion": "Descripción", "evidencias": "Evidencias", "estado": "Estado", "ediciones": "Ediciones", "solicitud": "Solicitud", "origen": "Origen"}
        self.tabla = ttk.Treeview(self, columns=cols, show="headings", height=8)
        for c in cols:
            self.tabla.heading(c, text=titulos[c])
        anchos = {"id": 45, "fecha": 95, "comunidad": 120, "tipo": 160,
                  "descripcion": 210, "evidencias": 85, "estado": 100, "ediciones": 65, "solicitud": 85, "origen": 85}
        for c in cols:
            self.tabla.column(c, width=anchos[c], stretch=(c == "descripcion"))
        scrollx = ttk.Scrollbar(self, orient="horizontal", command=self.tabla.xview)
        self.tabla.configure(xscrollcommand=scrollx.set)
        scrollx.pack(side="bottom", fill="x")
        self.tabla.pack(fill="both", expand=True, pady=10)

        abajo = ttk.Frame(self)
        abajo.pack(fill="x")
        if self.app.rol_actual in db.REVISORES:
            ttk.Button(abajo, text="Validar denuncia", command=lambda: self.cambiar_estado("Validada")).pack(side="left")
            ttk.Button(abajo, text="Rechazar denuncia", command=lambda: self.cambiar_estado("Rechazada")).pack(side="left", padx=5)
        if self.app.rol_actual == "usuario":
            ttk.Button(abajo, text="Editar", command=self.editar_seleccionada).pack(side="left")
            ttk.Button(abajo, text="Solicitar edición", command=self.solicitar_edicion).pack(side="left", padx=4)
            ttk.Button(abajo, text="Ubicar en mapa", command=self.ubicar_seleccionada).pack(side="left", padx=4)
        ttk.Button(abajo, text="Actualizar", command=self.actualizar_desde_sql).pack(side="left", padx=5)
        ttk.Button(abajo, text="Ver detalle y evidencias",
                   command=self.ver_detalle_seleccionada).pack(side="left", padx=(10, 0))
        self.tabla.bind("<Double-1>", lambda evento: self.ver_detalle_seleccionada())

    def seleccionar_archivo_evidencia(self):
        ruta = filedialog.askopenfilename(
            parent=self,
            title="Seleccionar evidencia para la denuncia",
            filetypes=FILTROS_EVIDENCIA
        )
        if ruta:
            self.archivo_evidencia_actual = Path(ruta)
            self.lbl_archivo_evidencia.config(text=self.archivo_evidencia_actual.name)

    def agregar_evidencia(self):
        ruta = self.archivo_evidencia_actual
        descripcion = self.descripcion_evidencia.get().strip()

        if not ruta or not ruta.is_file():
            messagebox.showwarning("Falta el archivo", "Selecciona primero una foto, video o audio.")
            return
        if ruta.suffix.lower() not in EXTENSIONES_PERMITIDAS:
            messagebox.showwarning(
                "Formato no compatible",
                "Solo puedes adjuntar fotos, videos o audios en formatos compatibles."
            )
            return
        if ruta.stat().st_size > db.MAX_ARCHIVO:
            messagebox.showwarning("Archivo demasiado grande", "Máximo 8 MB por evidencia.")
            return
        if len(descripcion) > 255:
            messagebox.showwarning("Descripción", "Máximo 255 caracteres por evidencia.")
            return
        if not descripcion:
            messagebox.showwarning(
                "Falta la descripción", "Escribe una breve descripción de esta evidencia."
            )
            self.descripcion_evidencia.focus_set()
            return

        self.evidencias_pendientes.append({
            "origen": str(ruta),
            "nombre": ruta.name,
            "tipo": clasificar_evidencia(ruta),
            "descripcion": descripcion,
        })
        self.lista_evidencias.insert(
            tk.END, f"{clasificar_evidencia(ruta)} | {ruta.name} — {descripcion}"
        )
        self.archivo_evidencia_actual = None
        self.lbl_archivo_evidencia.config(text="Ningún archivo seleccionado")
        self.descripcion_evidencia.delete(0, tk.END)

    def quitar_evidencia(self):
        seleccion = self.lista_evidencias.curselection()
        if not seleccion:
            messagebox.showinfo("Selecciona una evidencia",
                                "Selecciona de la lista la evidencia que deseas quitar.")
            return
        indice = seleccion[0]
        self.lista_evidencias.delete(indice)
        del self.evidencias_pendientes[indice]

    def limpiar_evidencias(self):
        self.evidencias_pendientes.clear()
        self.lista_evidencias.delete(0, tk.END)
        self.archivo_evidencia_actual = None
        self.lbl_archivo_evidencia.config(text="Ningún archivo seleccionado")
        self.descripcion_evidencia.delete(0, tk.END)

    def actualizar_comunidades(self):
        if not self.tiene_form:
            return
        nombres = [c["nombre"] for c in comunidades if c["municipio"] == self.var_municipio.get()]
        self.comunidad["values"] = nombres
        if self.var_comunidad.get() not in nombres:
            self.var_comunidad.set("")

    def guardar(self):
        if self.app.rol_actual not in db.DENUNCIANTES or not self.tiene_form:
            return
        fecha = self.fecha.get().strip()
        try:
            if date.fromisoformat(fecha) > date.today():
                messagebox.showwarning("Fecha inválida", "La fecha no puede ser futura.")
                return
        except ValueError:
            messagebox.showwarning("Fecha inválida", "Usa el formato AAAA-MM-DD.")
            return
        if not any(c["nombre"] == self.var_comunidad.get() and c["municipio"] == self.var_municipio.get() for c in comunidades) or not self.var_tipo.get():
            messagebox.showwarning("Faltan datos", "Elige comunidad y tipo de daño.")
            return
        descripcion = self.descripcion.get().strip()
        if not descripcion:
            messagebox.showwarning("Faltan datos", "Escribe una descripción de la denuncia.")
            return
        if not self.app.operacion(db.nueva_denuncia, self.app.id_usuario, fecha,
                                  self.var_comunidad.get(), self.var_municipio.get(),
                                  self.var_tipo.get(), descripcion, self.evidencias_pendientes):
            return
        self.descripcion.delete(0, tk.END)
        self.limpiar_evidencias()
        self.refrescar()
        self.al_cambiar()
        if self.modo == "registrar":
            messagebox.showinfo("Demanda registrada",
                                "La denuncia se registró correctamente. "
                                + ("Puedes verla en «Validar denuncias». Otro revisor debe validarla."
                                   if self.app.rol_actual == "tecnico" else "Puedes verla en «Mis denuncias»."))

    def seleccion_denuncia(self):
        sel = self.tabla.selection()
        if not sel:
            messagebox.showinfo("Aviso", "Selecciona una denuncia.", parent=self)
            return None
        did = int(self.tabla.item(sel[0])["values"][0])
        return next((d for d in afectaciones if d['id']==did), None)

    def editar_seleccionada(self):
        d = self.seleccion_denuncia()
        if not d: return
        if d.get('ediciones',0) and d.get('solicitud') != 'Aprobada':
            messagebox.showinfo('Edición','Solicita autorización al administrador para otra edición.',parent=self)
            return
        editar_dialogo(self, self.app, d, comunidades, TIPOS_DANO, self.refrescar)

    def solicitar_edicion(self):
        d = self.seleccion_denuncia()
        if not d: return
        motivo = simpledialog.askstring('Solicitud de edición','¿Por qué necesitas editar nuevamente?',parent=self)
        if motivo and self.app.operacion(db.solicitar_edicion,self.app.id_usuario,d['id'],motivo):
            self.refrescar()
            messagebox.showinfo('Solicitud','Enviada al administrador.',parent=self)

    def ubicar_seleccionada(self):
        d = self.seleccion_denuncia()
        if not d: return
        self.app.navegar('mapa')
        self.app.vistas['mapa'].geo.seleccionar_denuncia(d['id'])

    def actualizar_desde_sql(self):
        if self.app.recargar_datos():
            self.refrescar()

    def ver_detalle_seleccionada(self):
        seleccion = self.tabla.selection()
        if not seleccion:
            messagebox.showinfo("Selecciona una denuncia", "Selecciona una denuncia de la tabla.")
            return
        valores = self.tabla.item(seleccion[0])["values"]
        id_seleccionado = int(valores[0])
        denuncia = next((a for a in afectaciones if a["id"] == id_seleccionado), None)
        if denuncia and (self.app.rol_actual in db.REVISORES or denuncia.get("usuario") == self.app.usuario_actual.casefold()):
            mostrar_detalle_afectacion(denuncia, self.app)

    def cambiar_estado(self, estado):
        if self.app.rol_actual not in db.REVISORES or estado not in ("Validada", "Rechazada"):
            return
        sel = self.tabla.selection()
        if not sel:
            messagebox.showinfo("Aviso", "Selecciona una denuncia.")
            return
        id_sel = int(self.tabla.item(sel[0])["values"][0])
        a = next((a for a in afectaciones if a["id"] == id_sel), None)
        if not a:
            return
        if a.get("usuario") == self.app.usuario_actual.casefold():
            messagebox.showinfo("Aviso", "Otro técnico o administrador debe revisar tu denuncia.")
            return
        if a["estado"] not in ("Pendiente", "En proceso"):
            messagebox.showinfo("Aviso", "Esta denuncia ya fue revisada.")
            return
        if not messagebox.askyesno("Confirmar", f"¿Marcar la denuncia #{id_sel} como {estado.lower()}?"):
            return
        if not self.app.operacion(db.revisar, self.app.id_usuario, id_sel, estado):
            return
        self.refrescar()
        self.al_cambiar()

    def refrescar(self):
        if not self.tiene_tabla:
            return
        self.tabla.delete(*self.tabla.get_children())
        for a in afectaciones:
            if self.app.rol_actual not in db.REVISORES and a.get("usuario") != self.app.usuario_actual.casefold():
                continue
            if self.modo == "lista":
                if self.var_f_estado.get() not in ("Todos", a["estado"]):
                    continue
                if self.var_f_municipio.get() not in ("Todos", municipio_de_comunidad(a["comunidad"])):
                    continue
            self.tabla.insert("", tk.END, values=(a["id"], a["fecha"], a["comunidad"],
                                                  a["tipo"], a["descripcion"],
                                                  len(a.get("evidencias", [])), a["estado"], a.get("ediciones",0), a.get("solicitud") or "—", "Prueba" if a.get("es_simulada") else "Registrada"))


# ---------------- Pestaña: Reportes ----------------
class PestanaReportes(ttk.Frame):
    def __init__(self, padre):
        super().__init__(padre, padding=10)
        self.texto = tk.Text(self, height=20, width=70, state="disabled",
                             bg="#F4FFF4", fg=COLOR_TEXTO, font=("Arial", 10), relief="solid", bd=1)
        self.texto.pack(fill="both", expand=True)
        ttk.Button(self, text="Actualizar reporte", command=self.refrescar).pack(anchor="e", pady=5)
        self.refrescar()

    def refrescar(self):
        municipio_de = {c["nombre"]: c["municipio"] for c in comunidades}
        lineas = [f"Total de afectaciones: {len(afectaciones)}", ""]

        lineas.append("Por estado:")
        for e in ESTADOS:
            n = sum(1 for a in afectaciones if a["estado"] == e)
            lineas.append(f"  {e}: {n}")

        lineas += ["", "Por municipio:"]
        for m in MUNICIPIOS:
            n = sum(1 for a in afectaciones if municipio_de.get(a["comunidad"]) == m)
            lineas.append(f"  {m}: {n}")

        lineas += ["", "Por tipo de daño:"]
        for t in TIPOS_DANO:
            n = sum(1 for a in afectaciones if a["tipo"] == t)
            if n:
                lineas.append(f"  {t}: {n}")

        sin_resp = [a for a in afectaciones if a["estado"] == "Sin respuesta"]
        lineas += ["", f"Denuncias sin respuesta: {len(sin_resp)}"]
        for a in sin_resp:
            lineas.append(f"  #{a['id']} {a['fecha']} - {a['comunidad']} - {a['tipo']}")

        self.texto.config(state="normal")
        self.texto.delete("1.0", tk.END)
        self.texto.insert(tk.END, "\n".join(lineas))
        self.texto.config(state="disabled")


# ---------------- Mapa esquemático ----------------
class MapaMineria(tk.Canvas):
    """Mapa esquemático (no usa coordenadas reales) con un marcador por afectación.
    Los marcadores se ubican por municipio, sin mostrar lugares exactos."""

    ZONAS = {"Guanay": (0.14, 0.32, 0.46, 0.64), "Chulumani": (0.54, 0.38, 0.88, 0.72)}
    LIMITE = [(0.06, 0.30), (0.18, 0.10), (0.40, 0.06), (0.55, 0.18), (0.74, 0.14),
              (0.92, 0.32), (0.94, 0.58), (0.84, 0.86), (0.62, 0.92), (0.40, 0.84),
              (0.20, 0.74), (0.08, 0.54)]
    RIO = [(0.10, 0.72), (0.30, 0.56), (0.45, 0.62), (0.60, 0.46), (0.78, 0.52), (0.95, 0.38)]

    def __init__(self, padre, **opciones):
        super().__init__(padre, bg="#2F6B3A", highlightthickness=1,
                         highlightbackground="#A7D7A9", **opciones)
        self.bind("<Configure>", lambda evento: self.dibujar())

    def refrescar(self):
        self.dibujar()

    def dibujar(self):
        self.delete("all")
        w, h = self.winfo_width(), self.winfo_height()
        if w < 60 or h < 60:
            return

        # Fondo con textura de bosque
        rng = random.Random(7)
        tonos = ["#2F6B3A", "#3A7A44", "#285F33", "#45874D", "#235A2E"]
        for _ in range(90):
            x, y, r = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(14, 40)
            self.create_oval(x - r, y - r * 0.7, x + r, y + r * 0.7,
                             fill=rng.choice(tonos), outline="")

        # Río y límite del sector
        self.create_line(*[v for p in self.RIO for v in (p[0] * w, p[1] * h)],
                         fill="#7FC8E8", width=3, smooth=True)
        self.create_polygon(*[v for p in self.LIMITE for v in (p[0] * w, p[1] * h)],
                            fill="", outline="white", width=2, dash=(5, 3))

        # Nombres de municipios
        for texto, (px, py) in (("GUANAY", (0.30, 0.17)), ("CHULUMANI", (0.72, 0.84))):
            self.create_text(px * w + 1, py * h + 1, text=texto, fill="#173D22",
                             font=("Arial", 9, "bold"))
            self.create_text(px * w, py * h, text=texto, fill="white", font=("Arial", 9, "bold"))

        # Un marcador por afectación
        for a in afectaciones:
            zona = self.ZONAS.get(municipio_de_comunidad(a["comunidad"]), (0.3, 0.3, 0.7, 0.7))
            azar = random.Random(a["id"] * 977)
            x = (zona[0] + azar.random() * (zona[2] - zona[0])) * w
            y = (zona[1] + azar.random() * (zona[3] - zona[1])) * h
            color = COLOR_PIN[nivel_estado(a["estado"])]
            etiqueta = f"pin{a['id']}"
            self.create_polygon(x - 5, y - 9, x + 5, y - 9, x, y + 4,
                                fill=color, outline="white", tags=(etiqueta,))
            self.create_oval(x - 7, y - 18, x + 7, y - 4, fill=color, outline="white",
                             tags=(etiqueta,))
            self.create_oval(x - 2.5, y - 13.5, x + 2.5, y - 8.5, fill="white", outline="",
                             tags=(etiqueta,))
            self.tag_bind(etiqueta, "<Button-1>", lambda e, a=a: mostrar_detalle_afectacion(a, self.app))
            self.tag_bind(etiqueta, "<Enter>", lambda e: self.config(cursor="hand2"))
            self.tag_bind(etiqueta, "<Leave>", lambda e: self.config(cursor=""))

        # Leyenda
        lx, ly = 10, h - 66
        self.create_rectangle(lx, ly, lx + 132, h - 10, fill="#F4FFF4", outline="#A7D7A9")
        leyenda = (("Zonas críticas", COLOR_PIN["critica"]),
                   ("Zonas de riesgo", COLOR_PIN["riesgo"]),
                   ("Atendidas", COLOR_PIN["atendida"]))
        for i, (texto, color) in enumerate(leyenda):
            yy = ly + 12 + i * 17
            self.create_oval(lx + 8, yy - 5, lx + 18, yy + 5, fill=color, outline="")
            self.create_text(lx + 26, yy, text=texto, anchor="w", fill=COLOR_TEXTO,
                             font=("Arial", 8, "bold"))


# ---------------- Vista: Mapa de Minería Ilegal ----------------
class VistaMapasAnteriores(ttk.Frame):
    MAPAS = {"Guanay": "guanay.png", "Chulumani": "chulumani.png", "Vista general": "general.png"}
    NIVELES = {"Zona con avistamientos": "#FACC15", "Zona medianamente afectada": "#F97316", "Zona completamente afectada": "#DC2626"}

    def __init__(self, padre, app):
        super().__init__(padre, padding=10)
        self.app = app
        self.seleccion = None
        self.posicion = None
        self.rect = None
        self.imagen = None
        ttk.Label(self, text="Mapa de zonas afectadas", font=("Arial", 17, "bold")).pack(anchor="w")
        barra = ttk.Frame(self)
        barra.pack(fill="x", pady=(6, 4))
        ttk.Label(barra, text="Mapa:").pack(side="left")
        self.var_mapa = tk.StringVar(value="Vista general")
        combo = ttk.Combobox(barra, textvariable=self.var_mapa, values=list(self.MAPAS), state="readonly", width=17)
        combo.pack(side="left", padx=5)
        combo.bind("<<ComboboxSelected>>", self.cambiar_mapa)
        ttk.Label(barra, text="Nivel:").pack(side="left", padx=(12, 0))
        self.var_nivel = tk.StringVar(value=next(iter(self.NIVELES)))
        ttk.Combobox(barra, textvariable=self.var_nivel, values=list(self.NIVELES), state="readonly", width=32).pack(side="left", padx=5)
        leyenda = ttk.Frame(self)
        leyenda.pack(fill="x", pady=3)
        for nivel, color in self.NIVELES.items():
            tk.Label(leyenda, text="■", fg=color, bg=COLOR_FONDO, font=("Arial", 14, "bold")).pack(side="left")
            ttk.Label(leyenda, text=nivel, font=("Arial", 9)).pack(side="left", padx=(2, 9))
        self.canvas = tk.Canvas(self, bg="#213B2E", highlightthickness=0, cursor="crosshair", height=280)
        self.canvas.pack(fill="both", expand=True, pady=4)
        self.canvas.bind("<Configure>", lambda e: self.dibujar())
        self.canvas.bind("<Button-1>", self.clic_mapa)
        inferior = ttk.Frame(self)
        inferior.pack(fill="x", pady=3)
        ttk.Label(inferior, text="Descripción:").pack(side="left")
        self.descripcion = ttk.Entry(inferior)
        self.descripcion.pack(side="left", fill="x", expand=True, padx=5)
        ttk.Button(inferior, text="Guardar", command=self.guardar_marca).pack(side="left", padx=3)
        ttk.Button(inferior, text="Eliminar", command=self.eliminar_marca).pack(side="left", padx=3)
        ttk.Button(inferior, text="Cancelar", command=self.cancelar).pack(side="left", padx=3)
        self.aviso = tk.StringVar(value="")
        ttk.Label(self, textvariable=self.aviso, wraplength=720).pack(anchor="w")
        ttk.Label(self, text="Capturas estáticas de referencia. Las marcas son aproximadas y se guardan por mapa.", font=("Arial", 9)).pack(anchor="w")
        self.cambiar_mapa()

    def cambiar_mapa(self, evento=None):
        self.imagen = None
        ruta = Path(__file__).resolve().parent / "mapas" / self.MAPAS[self.var_mapa.get()]
        try:
            with Image.open(ruta) as img:
                self.imagen = img.convert("RGB")
        except (OSError, ValueError):
            messagebox.showerror("Mapa", f"No se pudo abrir {ruta.name}")
        self.cancelar()

    def cancelar(self):
        self.seleccion = None
        self.posicion = None
        self.descripcion.delete(0, tk.END)
        self.aviso.set("Haz clic en una zona nueva o en un cuadrado existente para editarlo.")
        self.dibujar()

    def dibujar(self):
        self.canvas.delete("all")
        self.rect = None
        w, h = self.canvas.winfo_width(), self.canvas.winfo_height()
        if self.imagen is None or w < 10 or h < 10:
            return
        img = ImageOps.contain(self.imagen, (w, h), method=Image.Resampling.LANCZOS)
        iw, ih = img.size
        ox, oy = (w-iw)/2, (h-ih)/2
        self.rect = (ox, oy, iw, ih)
        self.foto = ImageTk.PhotoImage(img)
        self.canvas.create_image(ox, oy, anchor="nw", image=self.foto)
        for marca in marcadores:
            if marca["mapa"] != self.var_mapa.get():
                continue
            x, y = ox + marca["x"]*iw, oy + marca["y"]*ih
            r = 8
            self.canvas.create_rectangle(x-r, y-r, x+r, y+r, fill=self.NIVELES[marca["nivel"]], outline="white", width=2)
            if marca["id"] == self.seleccion:
                self.canvas.create_rectangle(x-r-4, y-r-4, x+r+4, y+r+4, outline="white", width=2)
        if self.posicion is not None and self.seleccion is None:
            x, y = ox+self.posicion[0]*iw, oy+self.posicion[1]*ih
            self.canvas.create_rectangle(x-10, y-10, x+10, y+10, outline="white", width=3, dash=(3, 2))

    def clic_mapa(self, evento):
        if self.app.rol_actual != "administrador" or not self.rect:
            return
        ox, oy, iw, ih = self.rect
        if not (ox <= evento.x <= ox+iw and oy <= evento.y <= oy+ih):
            return
        for marca in reversed(marcadores):
            if marca["mapa"] == self.var_mapa.get() and abs(evento.x-(ox+marca["x"]*iw)) <= 11 and abs(evento.y-(oy+marca["y"]*ih)) <= 11:
                self.seleccion = marca["id"]
                self.posicion = (marca["x"], marca["y"])
                self.var_nivel.set(marca["nivel"])
                self.descripcion.delete(0, tk.END)
                self.descripcion.insert(0, marca.get("descripcion", ""))
                self.aviso.set(f"Marcador #{marca['id']}: {marca['nivel']}. Puedes editarlo o eliminarlo.")
                self.dibujar()
                return
        self.seleccion = None
        self.posicion = ((evento.x-ox)/iw, (evento.y-oy)/ih)
        self.descripcion.delete(0, tk.END)
        self.aviso.set("Zona seleccionada. Elige el nivel y pulsa Guardar.")
        self.dibujar()

    def guardar_marca(self):
        if self.app.rol_actual != "administrador" or self.posicion is None:
            messagebox.showinfo("Mapa", "Selecciona un punto del mapa primero.")
            return
        nivel = self.var_nivel.get()
        if nivel not in self.NIVELES:
            return
        if not self.app.operacion(db.guardar_marcador, self.app.id_usuario, self.seleccion,
                                  self.var_mapa.get(), self.posicion[0], self.posicion[1],
                                  nivel, self.descripcion.get().strip()):
            return
        self.cancelar()
        self.aviso.set(f"Marcador guardado: {nivel}.")

    def eliminar_marca(self):
        if self.app.rol_actual != "administrador" or self.seleccion is None:
            messagebox.showinfo("Mapa", "Selecciona un marcador existente.")
            return
        if not messagebox.askyesno("Mapa", "¿Eliminar el marcador seleccionado?"):
            return
        if not self.app.operacion(db.borrar_marcador, self.app.id_usuario, self.seleccion):
            return
        self.cancelar()
        self.aviso.set("Marcador eliminado.")

    def refrescar(self):
        self.dibujar()


# Mapa dinámico y capturas anteriores: se mantienen separados para no atribuirles coordenadas falsas.
class VistaMapa(ttk.Frame):
    def __init__(self, padre, app):
        super().__init__(padre, padding=4)
        self.activo = False
        self.tabs = ttk.Notebook(self)
        self.tabs.pack(fill="both", expand=True)
        self.geo = VistaGeografica(self.tabs, app, lambda: marcadores, lambda: afectaciones)
        self.legacy = VistaMapasAnteriores(self.tabs, app) if app.rol_actual == "administrador" else None
        self.tabs.add(self.geo, text="Mapa interactivo")
        if self.legacy is not None: self.tabs.add(self.legacy, text="Mapas anteriores (capturas)")
        self.tabs.bind("<<NotebookTabChanged>>", self.cambiar_pestana)

    def cambiar_pestana(self, evento=None):
        self.geo.activar(self.activo and self.tabs.select() == str(self.geo))
        if self.legacy is not None and self.tabs.select() == str(self.legacy):
            self.legacy.refrescar()

    def activar(self, activo):
        self.activo = activo
        self.cambiar_pestana()

    def refrescar(self):
        self.geo.refrescar()
        if self.legacy is not None: self.legacy.refrescar()


# ---------------- Vista: Educación Ambiental ----------------
class VistaEducacion(ttk.Frame):
    TEMAS = [
        ("¿Qué es la minería ilegal?",
         "Es la extracción de minerales, como el oro, sin licencia ni permisos ambientales. "
         "Suele remover suelos y bosques, desviar o rellenar cauces y verter desmontes a los ríos."),
        ("El mercurio y los ríos",
         "El mercurio usado para separar el oro puede pasar al agua y acumularse en peces y otros "
         "organismos acuáticos. Por eso un río contaminado afecta la pesca, los cultivos y la salud "
         "de las comunidades."),
        ("Cómo documentar un daño",
         "Anota la fecha y la zona, toma fotos o videos del daño sin mostrar a las personas y guarda "
         "las actas comunales. Evita confrontar a quienes realizan la actividad y registra la "
         "afectación aquí usando solo datos no sensibles."),
        ("¿Dónde denunciar?",
         "Se puede denunciar ante la Autoridad Jurisdiccional Administrativa Minera (AJAM), por "
         "ventanilla o por su plataforma web, o ante la alcaldía. Conserva la constancia y registra "
         "el estado de la denuncia en este sistema para darle seguimiento."),
    ]

    def __init__(self, padre):
        super().__init__(padre, padding=10)
        self.columnconfigure((0, 1), weight=1, uniform="tema")
        for i, (titulo, texto) in enumerate(self.TEMAS):
            tarjeta, _, cuerpo = crear_tarjeta(self, titulo, "✿")
            tarjeta.grid(row=i // 2, column=i % 2, sticky="nsew", padx=6, pady=6)
            tk.Label(cuerpo, text=texto, bg="white", fg=COLOR_TEXTO, font=("Arial", 10),
                     wraplength=360, justify="left", anchor="nw").pack(fill="both", expand=True, padx=4, pady=4)
        self.rowconfigure((0, 1), weight=1)


# ---------------- Vista: Gestionar Usuarios ----------------
# ---------------- Vista: Inicio (panel principal) ----------------
class PanelInicio(tk.Frame):
    ACCESOS = [
        ("registrar", "✎", "Registrar\nDemanda", "#DDF3DD", "#1F7A3E"),
        ("lista", "⌕", "Consultar\nDemandas", "#DCEBFA", "#1565C0"),
        ("reportes", "▦", "Ver\nReportes", "#EADFF5", "#6A1B9A"),
        ("mapa", "⚑", "Mapa Minería\nIlegal", "#DDF3DD", "#1F7A3E"),
        ("usuarios", "☻", "Gestionar\nUsuarios", "#DCEBFA", "#1565C0"),
        ("educacion", "✿", "Educación\nAmbiental", "#EADFF5", "#6A1B9A"),
    ]

    def __init__(self, padre, app):
        super().__init__(padre, bg=COLOR_FONDO)
        self.app = app
        self.columnconfigure(0, weight=3, uniform="col")
        self.columnconfigure(1, weight=2, uniform="col")
        self.rowconfigure(2, weight=1)

        self.crear_banner()
        self.crear_tarjetas_resumen()

        # Mapa (izquierda) y accesos rápidos (derecha)
        tarj_mapa, cab_mapa, cuerpo_mapa = crear_tarjeta(self, "Mapa de Minería Ilegal", "⚑")
        tarj_mapa.grid(row=2, column=0, sticky="nsew", padx=(0, 8), pady=(8, 0))
        ttk.Button(cab_mapa, text="Ver mapa completo",
                   command=lambda: app.navegar("mapa")).pack(side="right")
        self.mapa = MapaMineria(cuerpo_mapa, height=170)
        self.mapa.pack(fill="both", expand=True)

        tarj_acc, _, cuerpo_acc = crear_tarjeta(self, "Acceso Rápido", "⚡")
        tarj_acc.grid(row=2, column=1, sticky="nsew", pady=(8, 0))
        self.crear_accesos(cuerpo_acc)

        # Últimas demandas (ancho completo)
        tarj_tabla, cab_tabla, self.cuerpo_tabla = crear_tarjeta(self, "Últimas Demandas Registradas", "☰")
        tarj_tabla.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        enlace = tk.Label(cab_tabla, text="Ver todas ›", bg="white", fg="#1F7A3E",
                          font=("Arial", 9, "bold"), cursor="hand2")
        enlace.pack(side="right")
        enlace.bind("<Button-1>", lambda e: app.navegar("lista"))

        self.refrescar()

    # ----- Banner superior -----
    def crear_banner(self):
        self.banner = tk.Canvas(self, height=130, highlightthickness=0, bd=0)
        self.banner.grid(row=0, column=0, columnspan=2, sticky="ew")

        self.caja_objetivos = tk.Frame(self.banner, bg="#EAF5EA", highlightbackground="#B9DDBA",
                                       highlightthickness=1)
        tk.Label(self.caja_objetivos, text="✔  Objetivos", bg="#EAF5EA", fg=COLOR_TITULO,
                 font=("Arial", 11, "bold")).pack(anchor="w", padx=12, pady=(8, 2))
        for texto in ("Reducir la minería ilegal", "Proteger el medio ambiente",
                      "Promover el desarrollo sostenible"):
            tk.Label(self.caja_objetivos, text=f"✔  {texto}", bg="#EAF5EA", fg=COLOR_TEXTO,
                     font=("Arial", 9)).pack(anchor="w", padx=12, pady=1)
        tk.Frame(self.caja_objetivos, bg="#EAF5EA", height=6).pack()

        self.banner.bind("<Configure>", self.dibujar_banner)

    def dibujar_banner(self, evento=None):
        w, h = self.banner.winfo_width(), self.banner.winfo_height()
        if w < 60:
            return
        self.banner.delete("all")
        inicio, fin = (11, 61, 32), (46, 125, 50)
        paso = 4
        for x in range(0, w, paso):
            t = x / w
            color = "#%02x%02x%02x" % tuple(int(inicio[i] + (fin[i] - inicio[i]) * t) for i in range(3))
            self.banner.create_rectangle(x, 0, x + paso, h, fill=color, outline=color)
        rng = random.Random(3)
        for _ in range(26):
            x, y, r = rng.uniform(w * 0.35, w), rng.uniform(0, h), rng.uniform(18, 46)
            self.banner.create_oval(x - r, y - r * 0.6, x + r, y + r * 0.6,
                                    fill="#2F7A3A", outline="", stipple="gray25")
        self.banner.create_text(24, 20, text="Fundación Socioambiental SEMILLA", anchor="w",
                                fill="white", font=("Arial", 11, "bold"))
        self.banner.create_text(24, 48, text="Sistema de Demandas de la", anchor="w",
                                fill="white", font=("Arial", 18, "bold"))
        self.banner.create_text(24, 82, text="Minería Ilegal", anchor="w",
                                fill=COLOR_AMARILLO, font=("Arial", 26, "bold"))
        self.banner.create_text(24, 114, text="en los Yungas – Sector Guanay – Chulumani, La Paz",
                                anchor="w", fill="white", font=("Arial", 10, "bold"))
        self.banner.create_window(w - 16, 10, window=self.caja_objetivos, anchor="ne")

    # ----- Tarjetas de resumen -----
    def crear_tarjetas_resumen(self):
        fila = tk.Frame(self, bg=COLOR_FONDO)
        fila.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        fila.columnconfigure((0, 1, 2, 3), weight=1, uniform="kpi")
        self.valores = {}
        datos = (
            ("demandas", "▤", "#2E9E4F", "#E6F4E6", "Demandas Registradas"),
            ("comunidades", "☻", "#1E88E5", "#E3F0FB", "Comunidades Atendidas"),
            ("alertas", "⚠", "#F59E0B", "#FDF1DC", "Alertas Activas"),
            ("resueltos", "✿", "#2E9E4F", "#E6F4E6", "Casos Resueltos"),
        )
        for col, (clave, icono, color, fondo, etiqueta) in enumerate(datos):
            tarjeta = tk.Frame(fila, bg=fondo, highlightbackground="#C9E4CA", highlightthickness=1)
            tarjeta.grid(row=0, column=col, sticky="nsew", padx=(0 if col == 0 else 8, 0))
            circulo = tk.Canvas(tarjeta, width=46, height=46, bg=fondo, highlightthickness=0)
            circulo.create_oval(2, 2, 44, 44, fill=color, outline="")
            circulo.create_text(23, 23, text=icono, fill="white", font=("Segoe UI Symbol", 16, "bold"))
            circulo.pack(side="left", padx=10, pady=8)
            textos = tk.Frame(tarjeta, bg=fondo)
            textos.pack(side="left", fill="both", expand=True)
            valor = tk.Label(textos, text="0", bg=fondo, fg=COLOR_TEXTO,
                             font=("Arial", 20, "bold"), anchor="w")
            valor.pack(anchor="w", pady=(6, 0))
            tk.Label(textos, text=etiqueta, bg=fondo, fg="#52745B",
                     font=("Arial", 9), anchor="w").pack(anchor="w", pady=(0, 6))
            self.valores[clave] = valor

    # ----- Accesos rápidos -----
    def crear_accesos(self, cuerpo):
        cuerpo.columnconfigure((0, 1, 2), weight=1, uniform="acc")
        cuerpo.rowconfigure((0, 1), weight=1, uniform="accf")
        for i, (destino, icono, texto, fondo, color) in enumerate(self.ACCESOS):
            tile = tk.Frame(cuerpo, bg=fondo, cursor="hand2", highlightbackground="#C9E4CA",
                            highlightthickness=1)
            tile.grid(row=i // 3, column=i % 3, sticky="nsew", padx=3, pady=3)
            ic = tk.Label(tile, text=icono, bg=fondo, fg=color, font=("Segoe UI Symbol", 18))
            ic.pack(pady=(10, 0))
            tx = tk.Label(tile, text=texto, bg=fondo, fg=COLOR_TEXTO, font=("Arial", 9, "bold"))
            tx.pack(pady=(2, 8))
            for widget in (tile, ic, tx):
                widget.bind("<Button-1>", lambda e, d=destino: self.app.navegar(d))

    # ----- Actualización de datos -----
    def refrescar(self):
        total = len(afectaciones)
        con_demandas = {a["comunidad"] for a in afectaciones}
        alertas = sum(1 for a in afectaciones if nivel_estado(a["estado"]) == "critica")
        atendidas = sum(1 for a in afectaciones if a["estado"] == "Atendida")
        porcentaje = round(atendidas * 100 / total) if total else 0
        self.valores["demandas"].config(text=str(total))
        self.valores["comunidades"].config(text=str(len(con_demandas)))
        self.valores["alertas"].config(text=str(alertas))
        self.valores["resueltos"].config(text=f"{porcentaje}%")
        self.mapa.refrescar()
        self.refrescar_tabla()

    def refrescar_tabla(self):
        for widget in self.cuerpo_tabla.winfo_children():
            widget.destroy()
        columnas = ("N°", "Fecha", "Comunidad", "Tipo", "Estado", "Acción")
        for i, titulo in enumerate(columnas):
            self.cuerpo_tabla.columnconfigure(i, weight=1)
            tk.Label(self.cuerpo_tabla, text=titulo, bg="white", fg="#6B8A73",
                     font=("Arial", 9, "bold"), anchor="w").grid(row=0, column=i, sticky="w", padx=6)
        ultimas = sorted(afectaciones, key=lambda a: (a["fecha"], a["id"]), reverse=True)[:3]
        if not ultimas:
            tk.Label(self.cuerpo_tabla, text="Aún no hay demandas registradas.", bg="white",
                     fg="#52745B", font=("Arial", 9)).grid(row=1, column=0, columnspan=6, pady=8)
        for fila, a in enumerate(ultimas, start=1):
            valores = (f"{a['fecha'][:4]}-{a['id']:04d}", fecha_dmy(a["fecha"]),
                       a["comunidad"], a["tipo"])
            for col, texto in enumerate(valores):
                tk.Label(self.cuerpo_tabla, text=texto, bg="white", fg=COLOR_TEXTO,
                         font=("Arial", 9), anchor="w").grid(row=fila, column=col, sticky="w",
                                                              padx=6, pady=3)
            fondo, texto_color = ESTADO_ESTILO.get(a["estado"], ("#EEEEEE", "#333333"))
            tk.Label(self.cuerpo_tabla, text=a["estado"], bg=fondo, fg=texto_color,
                     font=("Arial", 8, "bold"), padx=8).grid(row=fila, column=4, sticky="w", padx=6)
            ver = tk.Label(self.cuerpo_tabla, text="Ver", bg="white", fg="#1F7A3E",
                           font=("Arial", 9, "bold", "underline"), cursor="hand2")
            ver.grid(row=fila, column=5, sticky="w", padx=6)
            ver.bind("<Button-1>", lambda e, a=a: mostrar_detalle_afectacion(a, self.app))


# ---------------- Ventana principal, Login y Registro ----------------
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Alerta Río - Inicio de sesión")
        self.geometry("460x710")
        self.minsize(400, 620)
        self.configure(bg=COLOR_FONDO)

        self.usuario_actual = None
        self.id_usuario = None
        self.rol_actual = None
        self.cuenta = None
        self.cache = tempfile.TemporaryDirectory(prefix="sip_alerta_")
        self.configurar_estilos()
        self.crear_login()

    def recargar_datos(self):
        try:
            c, d, m = db.cargar(self.id_usuario, self.rol_actual)
            comunidades[:], afectaciones[:], marcadores[:] = c, d, m
            return True
        except Exception as exc:
            messagebox.showerror("MySQL", f"No se pudieron consultar los datos.\n{exc}", parent=self)
            return False

    def operacion(self, funcion, *args):
        try:
            funcion(*args)
        except Exception as exc:
            messagebox.showerror("MySQL", f"No se pudo completar la operación.\n{exc}", parent=self)
            return False
        self.recargar_datos()  # La escritura ya fue confirmada; no repetirla si falla la lectura.
        return True

    # ---------- Estilos ----------
    def configurar_estilos(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure(".", font=("Arial", 10))
        style.configure("TFrame", background=COLOR_FONDO)
        style.configure("TLabel", background=COLOR_FONDO, foreground=COLOR_TEXTO)
        style.configure("TLabelframe", background=COLOR_FONDO, bordercolor="#A7D7A9")
        style.configure("TLabelframe.Label", background=COLOR_FONDO,
                        foreground=COLOR_TITULO, font=("Arial", 10, "bold"))
        style.configure("TButton", background="#009F69", foreground="white",
                        padding=9, font=("Arial", 10, "bold"), borderwidth=0)
        style.map("TButton", background=[("active", "#087F57")])
        style.configure("TEntry", fieldbackground="white", padding=8)
        style.configure("Error.TEntry", fieldbackground="#FCE8E8",
                        foreground="#D71920", padding=8)
        style.configure("TCombobox", padding=4, fieldbackground="white")
        style.configure("TNotebook", background=COLOR_FONDO, borderwidth=0)
        style.configure("TNotebook.Tab", padding=(15, 8), background="#BFE3BF",
                        foreground=COLOR_TEXTO)
        style.map("TNotebook.Tab", background=[("selected", "#4A9459")],
                  foreground=[("selected", "white")])
        style.configure("Treeview", background="white", fieldbackground="white",
                        foreground=COLOR_TEXTO, rowheight=26)
        style.configure("Treeview.Heading", background="#7BC67E", foreground="white",
                        font=("Arial", 10, "bold"))
        style.map("Treeview", background=[("selected", "#B7E4B8")],
                  foreground=[("selected", COLOR_TEXTO)])

    # ---------- Logo compartido ----------
    def cargar_logo(self, contenedor, tamano=(115, 115), bg=COLOR_FONDO, pady=(0, 8)):
        ruta_logo = Path(__file__).resolve().parent / "logo_semilla.jpg"
        try:
            with Image.open(ruta_logo) as imagen:
                imagen = ImageOps.contain(
                    imagen.convert("RGB"), tamano,
                    method=Image.Resampling.LANCZOS
                )
                foto = ImageTk.PhotoImage(imagen)
            self.logo_actual = foto
            tk.Label(contenedor, image=self.logo_actual,
                     bg=bg).pack(pady=pady)
        except (OSError, ValueError) as exc:
            tk.Label(contenedor, text="Fundación Socioambiental Semilla",
                     bg=bg, fg=COLOR_TITULO,
                     font=("Arial", 11, "italic")).pack(pady=pady)
            print(f"No se pudo cargar el logo: {exc}")

    def crear_encabezado_acceso(self, contenedor, subtitulo):
        self.cargar_logo(contenedor, (75, 75) if subtitulo == "Crear una cuenta" else (115, 115))
        tk.Label(contenedor, text="Alerta Río", bg=COLOR_FONDO,
                 fg=COLOR_TITULO, font=("Arial", 23, "bold")).pack()
        tk.Label(contenedor, text="Fundación Socioambiental Semilla",
                 bg=COLOR_FONDO, fg="#2F6F44",
                 font=("Arial", 10)).pack(pady=(2, 15))
        tk.Label(contenedor, text=subtitulo, bg=COLOR_FONDO,
                 fg=COLOR_TEXTO, font=("Arial", 15, "bold")).pack(pady=(0, 14))

    # ---------- Pantalla de Login ----------
    def crear_login(self, usuario_inicial=""):
        self.title("Alerta Río - Inicio de sesión")
        self.geometry("460x710")
        self.minsize(400, 620)
        self.configure(bg=COLOR_FONDO)

        self.login_frame = tk.Frame(self, bg=COLOR_FONDO)
        self.login_frame.pack(fill="both", expand=True, padx=30, pady=20)
        self.crear_encabezado_acceso(self.login_frame, "Iniciar sesión")

        tk.Label(self.login_frame, text="Correo electrónico", bg=COLOR_FONDO,
                 fg=COLOR_TEXTO, font=("Arial", 10, "bold")).pack(anchor="w")
        self.entrada_usuario = ttk.Entry(self.login_frame, font=("Arial", 11))
        self.entrada_usuario.pack(fill="x", ipady=3, pady=(5, 12))
        self.entrada_usuario.insert(0, usuario_inicial)
        self.entrada_usuario.bind("<Return>", self.login_enter)
        self.entrada_usuario.bind("<KeyRelease>", self.limpiar_error_login)

        tk.Label(self.login_frame, text="Contraseña", bg=COLOR_FONDO,
                 fg=COLOR_TEXTO, font=("Arial", 10, "bold")).pack(anchor="w")
        self.entrada_contrasena = ttk.Entry(
            self.login_frame, show="*", font=("Arial", 11)
        )
        self.entrada_contrasena.pack(fill="x", ipady=3, pady=(5, 7))
        self.entrada_contrasena.bind("<Return>", self.login_enter)
        self.entrada_contrasena.bind("<KeyRelease>", self.limpiar_error_login)

        self.mensaje_error = tk.Label(
            self.login_frame, text="", bg=COLOR_FONDO, fg="#D71920",
            font=("Arial", 9, "bold"), wraplength=330, justify="center"
        )
        self.mensaje_error.pack(pady=(3, 7))

        ttk.Button(self.login_frame, text="INGRESAR COMO ADMINISTRADOR",
                   command=lambda: self.verificar_login("administrador")).pack(fill="x", pady=(4, 6))
        ttk.Button(self.login_frame, text="INGRESAR COMO USUARIO",
                   command=lambda: self.verificar_login("usuario")).pack(fill="x", pady=(0, 8))
        ttk.Button(self.login_frame, text="INGRESAR COMO TÉCNICO AMBIENTAL",
                   command=lambda: self.verificar_login("tecnico")).pack(fill="x", pady=(0, 8))
        ttk.Label(self.login_frame, text="Enter: ingresar con el rol de tu cuenta.").pack(pady=(0, 5))
        ttk.Button(self.login_frame, text="CREAR UNA CUENTA",
                   command=self.abrir_registro).pack(fill="x", pady=(0, 8))

        tk.Label(self.login_frame,
                 text="Sistema de registro de afectaciones ambientales",
                 bg=COLOR_FONDO, fg="#52745B",
                 font=("Arial", 8)).pack(side="bottom", pady=(10, 0))
        self.entrada_usuario.focus_set()

    def limpiar_error_login(self, evento=None):
        if evento is not None and not (evento.char and evento.char.isprintable() or evento.keysym in ("BackSpace", "Delete")):
            return
        self.entrada_usuario.configure(style="TEntry")
        self.entrada_contrasena.configure(style="TEntry")
        self.mensaje_error.config(text="")

    def login_enter(self, evento=None):
        self.verificar_login()
        return "break"

    def verificar_login(self, rol_solicitado=None):
        usuario = self.entrada_usuario.get().strip()
        contrasena = self.entrada_contrasena.get()
        try:
            db.comprobar_instalacion()
            cuenta = db.autenticar(usuario.casefold(), contrasena, rol_solicitado)
            if cuenta:
                self.usuario_actual = cuenta["email"].casefold()
                self.id_usuario = cuenta["id"]
                self.rol_actual = cuenta["rol"]
                self.cuenta = cuenta
                if not self.recargar_datos():
                    self.usuario_actual = self.id_usuario = self.rol_actual = self.cuenta = None
                    return
                self.login_frame.destroy()
                self.mostrar_aplicacion()
                return
            mensaje = "Correo o contraseña incorrectos. Verifica tus datos."
        except PermissionError as exc:
            mensaje = str(exc)
        except Exception as exc:
            mensaje = "No se pudo conectar a semillasf. Revisa XAMPP y config_mysql.json."
            messagebox.showerror("MySQL", f"{mensaje}\n{exc}", parent=self)
        self.mensaje_error.config(text=mensaje)
        self.entrada_contrasena.delete(0, tk.END)
        self.entrada_usuario.configure(style="Error.TEntry")
        self.entrada_contrasena.configure(style="Error.TEntry")
        self.entrada_contrasena.focus_set()

    # ---------- Pantalla de Registro ----------
    def abrir_registro(self):
        self.login_frame.destroy()
        self.crear_registro()

    def crear_registro(self):
        self.title("Alerta Río - Crear cuenta")
        self.geometry("480x790")
        self.minsize(450, 690)

        self.registro_frame = tk.Frame(self, bg=COLOR_FONDO)
        self.registro_frame.pack(fill="both", expand=True, padx=30, pady=18)
        self.crear_encabezado_acceso(self.registro_frame, "Crear una cuenta")

        fila_nombres = ttk.Frame(self.registro_frame)
        fila_nombres.pack(fill="x", pady=(0, 8))
        for titulo, atributo in (("Nombre", "registro_nombre"), ("Apellido", "registro_apellido")):
            bloque = ttk.Frame(fila_nombres)
            bloque.pack(side="left", fill="x", expand=True, padx=2)
            ttk.Label(bloque, text=titulo).pack(anchor="w")
            entrada = ttk.Entry(bloque, width=15, font=("Arial", 11))
            entrada.pack(fill="x", ipady=3)
            setattr(self, atributo, entrada)
        tk.Label(self.registro_frame, text="Correo electrónico", bg=COLOR_FONDO,
                 fg=COLOR_TEXTO, font=("Arial", 10, "bold")).pack(anchor="w")
        self.registro_usuario = ttk.Entry(self.registro_frame, font=("Arial", 11))
        self.registro_usuario.pack(fill="x", ipady=3, pady=(5, 10))

        tk.Label(self.registro_frame, text="Contraseña", bg=COLOR_FONDO,
                 fg=COLOR_TEXTO, font=("Arial", 10, "bold")).pack(anchor="w")
        self.registro_contrasena = ttk.Entry(
            self.registro_frame, show="*", font=("Arial", 11)
        )
        self.registro_contrasena.pack(fill="x", ipady=3, pady=(5, 10))

        tk.Label(self.registro_frame, text="Confirmar contraseña", bg=COLOR_FONDO,
                 fg=COLOR_TEXTO, font=("Arial", 10, "bold")).pack(anchor="w")
        self.registro_confirmar = ttk.Entry(
            self.registro_frame, show="*", font=("Arial", 11)
        )
        self.registro_confirmar.pack(fill="x", ipady=3, pady=(5, 8))

        self.mensaje_registro = tk.Label(
            self.registro_frame, text="Introduce un correo electrónico válido.\n"
            "La contraseña debe tener al menos 8 caracteres.",
            bg=COLOR_FONDO, fg="#52745B", font=("Arial", 9),
            wraplength=330, justify="center"
        )
        self.mensaje_registro.pack(pady=(5, 10))

        for entrada in (self.registro_nombre, self.registro_apellido, self.registro_usuario, self.registro_contrasena,
                        self.registro_confirmar):
            entrada.bind("<KeyRelease>", self.limpiar_error_registro)
            entrada.bind("<Return>", self.registro_enter)

        ttk.Button(self.registro_frame, text="REGISTRAR COMO ADMINISTRADOR",
                   command=lambda: self.registrar_usuario("administrador")).pack(fill="x", pady=(3, 6))
        ttk.Button(self.registro_frame, text="REGISTRAR COMO USUARIO",
                   command=lambda: self.registrar_usuario("usuario")).pack(fill="x", pady=(0, 6))
        ttk.Button(self.registro_frame, text="REGISTRAR COMO TÉCNICO AMBIENTAL",
                   command=lambda: self.registrar_usuario("tecnico")).pack(fill="x", pady=(0, 6))
        ttk.Label(self.registro_frame, text="Enter: usuario. Técnico y administrador requieren autorización.",
                  wraplength=360, justify="center").pack(pady=(0, 8))
        ttk.Button(self.registro_frame, text="VOLVER AL LOGIN",
                   command=self.volver_al_login).pack(fill="x")
        self.registro_usuario.focus_set()

    def limpiar_error_registro(self, evento=None):
        if evento is not None and not (evento.char and evento.char.isprintable() or evento.keysym in ("BackSpace", "Delete")):
            return
        for entrada in (self.registro_usuario, self.registro_contrasena,
                        self.registro_confirmar):
            entrada.configure(style="TEntry")
        self.mensaje_registro.config(
            text="Introduce un correo electrónico válido.\n"
            "La contraseña debe tener al menos 8 caracteres.",
            fg="#52745B"
        )

    def registro_enter(self, evento=None):
        self.registrar_usuario("usuario")
        return "break"

    def autorizar_nuevo_administrador(self, rol):
        quien = "administrador" if rol == "administrador" else "técnico ambiental o administrador"
        correo = simpledialog.askstring("Autorización", f"Correo del {quien} que autoriza:", parent=self)
        if correo is None:
            return None
        clave = simpledialog.askstring("Autorización", f"Contraseña del {quien}:", show="*", parent=self)
        return (correo.strip().casefold(), clave) if clave is not None else None

    def registrar_usuario(self, rol="usuario"):
        nombre = self.registro_nombre.get().strip()
        apellido = self.registro_apellido.get().strip()
        correo = self.registro_usuario.get().strip().casefold()
        clave = self.registro_contrasena.get()
        if not (nombre and apellido and len(nombre) <= 100 and len(apellido) <= 100):
            self.mostrar_error_registro("Completa nombre y apellido (máximo 100 caracteres).")
            return
        partes = correo.split("@")
        if len(correo) > 150 or len(partes) != 2 or not all(partes) or "." not in partes[1] or any(c.isspace() for c in correo):
            self.mostrar_error_registro("Introduce un correo electrónico válido.")
            return
        if len(clave) < 8:
            self.mostrar_error_registro("La contraseña debe tener al menos 8 caracteres.")
            return
        if clave != self.registro_confirmar.get():
            self.mostrar_error_registro("Las contraseñas no coinciden.")
            return
        autorizacion = self.autorizar_nuevo_administrador(rol) if rol in db.REVISORES else None
        if rol in db.REVISORES and autorizacion is None:
            return
        try:
            db.comprobar_instalacion()
            db.registrar(nombre, apellido, correo, clave, rol, autorizacion)
        except Exception as exc:
            self.mostrar_error_registro(str(exc))
            return
        messagebox.showinfo("Cuenta creada", f"Tu cuenta de {'técnico ambiental' if rol == 'tecnico' else rol} se creó correctamente.", parent=self)
        self.registro_frame.destroy()
        self.crear_login(correo)

    def mostrar_error_registro(self, mensaje):
        self.mensaje_registro.config(text=mensaje, fg="#D71920",
                                     font=("Arial", 9, "bold"))

    def volver_al_login(self):
        self.registro_frame.destroy()
        self.crear_login()

    # ---------- Aplicación principal y cierre de sesión ----------
    MENUS = {
        "usuario": [("registrar", "✎", "Registrar denuncia"), ("lista", "☰", "Mis denuncias"), ("mapa", "⚑", "Mapa"), ("estadisticas", "▦", "Estadísticas")],
        "tecnico": [("registrar", "✎", "Registrar denuncia"), ("lista", "☰", "Validar denuncias"), ("comunidades", "☻", "Comunidades"), ("mapa", "⚑", "Mapa"), ("estadisticas", "▦", "Estadísticas")],
        "administrador": [("lista", "☰", "Validar denuncias"), ("comunidades", "☻", "Comunidades"), ("mapa", "⚑", "Mapa"), ("estadisticas", "▦", "Estadísticas"), ("usuarios", "☻", "Gestionar usuarios"), ("solicitudes", "✎", "Solicitudes de edición"), ("conexion", "⚙", "Conexión a BD")],
    }

    def nombre_visible(self):
        return f"{self.cuenta['nombre']} {self.cuenta['apellido']}" if self.cuenta else ""

    def obtener_ruta_foto_perfil(self):
        try:
            contenido = db.foto(self.id_usuario, self.rol_actual)
            return io.BytesIO(contenido) if contenido else None
        except Exception:
            return None

    def actualizar_avatar(self):
        """Dibuja la foto del usuario en formato circular o el avatar predeterminado."""
        if not hasattr(self, "avatar_canvas") or not self.avatar_canvas.winfo_exists():
            return

        self.avatar_canvas.delete("all")
        ruta = self.obtener_ruta_foto_perfil()
        if ruta:
            try:
                with Image.open(ruta) as original:
                    imagen = ImageOps.fit(
                        original.convert("RGBA"), (46, 46),
                        method=Image.Resampling.LANCZOS
                    )
                mascara = Image.new("L", (46, 46), 0)
                ImageDraw.Draw(mascara).ellipse((0, 0, 45, 45), fill=255)
                imagen.putalpha(mascara)
                self.avatar_actual = ImageTk.PhotoImage(imagen)
                self.avatar_canvas.create_image(23, 23, image=self.avatar_actual)
                self.avatar_canvas.create_oval(
                    1, 1, 45, 45, outline=COLOR_SIDEBAR, width=2
                )
                return
            except (OSError, ValueError):
                # Si la imagen fue eliminada o dañada, se muestra el avatar normal.
                pass

        self.avatar_actual = None
        self.avatar_canvas.create_oval(1, 1, 45, 45, fill="#CFD8DC", outline="")
        self.avatar_canvas.create_oval(16, 8, 30, 22, fill="#78909C", outline="")
        self.avatar_canvas.create_oval(8, 26, 38, 58, fill="#78909C", outline="")
        self.avatar_canvas.create_oval(1, 1, 45, 45, outline=COLOR_SIDEBAR, width=3)

    def cambiar_foto_perfil(self):
        """Permite elegir una imagen, guardarla localmente y asociarla a la cuenta."""
        ruta_origen = filedialog.askopenfilename(
            parent=self,
            title="Seleccionar foto de perfil",
            filetypes=[
                ("Imágenes", "*.jpg *.jpeg *.png *.webp *.bmp *.gif *.tif *.tiff"),
                ("Todos los archivos", "*.*"),
            ],
        )
        if not ruta_origen:
            return

        try:
            with Image.open(ruta_origen) as original:
                imagen = ImageOps.exif_transpose(original).convert("RGBA")
                imagen.thumbnail((900, 900), Image.Resampling.LANCZOS)
                salida = io.BytesIO()
                imagen.save(salida, format="PNG", optimize=True)
            db.guardar_foto(self.id_usuario, self.rol_actual, salida.getvalue())
        except Exception as exc:
            messagebox.showerror("No se pudo guardar la foto", str(exc), parent=self)
            return

        self.actualizar_avatar()
        messagebox.showinfo(
            "Foto actualizada", "Tu foto de perfil se guardó en MySQL.", parent=self
        )

    def mostrar_aplicacion(self):
        self.title("Alerta Río - Fundación Socioambiental Semilla")
        self.geometry("1180x720")
        self.minsize(1000, 660)
        self.configure(bg=COLOR_FONDO)

        self.main_frame = tk.Frame(self, bg=COLOR_FONDO)
        self.main_frame.pack(fill="both", expand=True)

        self.panel_derecho = tk.Frame(self.main_frame, bg=COLOR_FONDO)
        self.panel_derecho.pack(side="left", fill="both", expand=True)
        self.construir_menu_lateral()

        self.construir_barra_superior()
        self.construir_pie()
        self.zona_contenido = tk.Frame(self.panel_derecho, bg=COLOR_FONDO)
        self.zona_contenido.pack(fill="both", expand=True, padx=10, pady=8)
        self.zona_contenido.columnconfigure(0, weight=1)
        self.zona_contenido.rowconfigure(0, weight=1)

        # Se construyen únicamente las vistas que permite el rol autenticado.
        self.vistas = {}
        self.afect_lista = PestanaAfectaciones(self.zona_contenido, self.al_cambiar_afectaciones, self, modo="lista")
        self.vistas["lista"] = self.afect_lista
        inicial = "lista"
        if self.rol_actual in db.DENUNCIANTES:
            self.afect_registro = PestanaAfectaciones(self.zona_contenido, self.al_cambiar_afectaciones, self, modo="registrar")
            self.vistas["registrar"] = self.afect_registro
            if self.rol_actual == "usuario":
                inicial = "registrar"
        if self.rol_actual in db.REVISORES:
            self.vistas["comunidades"] = PestanaComunidades(self.zona_contenido, self.al_cambiar_comunidades, self)
            inicial = "lista"
        self.vistas["mapa"] = VistaMapa(self.zona_contenido, self)
        self.vistas["estadisticas"] = VistaEstadisticas(self.zona_contenido, self)
        if self.rol_actual == "administrador":
            self.vistas["usuarios"] = VistaUsuarios(self.zona_contenido,self)
            self.vistas["solicitudes"] = VistaSolicitudes(self.zona_contenido,self)
            self.vistas["conexion"] = VistaConexion(self.zona_contenido,self)
        for vista in self.vistas.values():
            vista.grid(row=0, column=0, sticky="nsew")
        self.vista_actual = None
        self.navegar(inicial)

    # ----- Menú lateral -----
    def construir_menu_lateral(self):
        self.menu_lateral = tk.Frame(self.main_frame, bg=COLOR_SIDEBAR, width=250)
        self.menu_lateral.pack(side="left", fill="y", before=self.panel_derecho)
        self.menu_lateral.pack_propagate(False)

        # Logo
        bloque_logo = tk.Frame(self.menu_lateral, bg="white")
        bloque_logo.pack(fill="x")
        self.cargar_logo(bloque_logo, (210, 62), bg="white", pady=(8, 0))
        tk.Label(bloque_logo, text="Por un Yungas vivo y sostenible", bg="white",
                 fg="#2F6F44", font=("Arial", 8, "italic")).pack(pady=(0, 8))

        # Tarjeta de usuario: la foto se puede cambiar haciendo clic en el avatar o el enlace.
        usuario = tk.Frame(self.menu_lateral, bg=COLOR_SIDEBAR)
        usuario.pack(fill="x", padx=14, pady=(14, 10))
        self.avatar_canvas = tk.Canvas(
            usuario, width=46, height=46, bg=COLOR_SIDEBAR,
            highlightthickness=0, cursor="hand2"
        )
        self.avatar_canvas.pack(side="left")
        self.actualizar_avatar()
        self.avatar_canvas.bind("<Button-1>", lambda evento: self.cambiar_foto_perfil())

        datos = tk.Frame(usuario, bg=COLOR_SIDEBAR)
        datos.pack(side="left", padx=10)
        tk.Label(datos, text=self.nombre_visible(), bg=COLOR_SIDEBAR, fg="white",
                 font=("Arial", 11, "bold"), anchor="w").pack(anchor="w")
        tk.Label(datos, text="Técnico ambiental" if self.rol_actual == "tecnico" else self.rol_actual.capitalize(), bg=COLOR_SIDEBAR, fg="#BFE3BF",
                 font=("Arial", 9), anchor="w").pack(anchor="w")
        enlace_foto = tk.Label(
            datos, text="Cambiar foto", bg=COLOR_SIDEBAR, fg="#A9E8A0",
            font=("Arial", 8, "underline"), anchor="w", cursor="hand2"
        )
        enlace_foto.pack(anchor="w")
        enlace_foto.bind("<Button-1>", lambda evento: self.cambiar_foto_perfil())

        # Opciones
        self.items_menu = {}
        for clave, icono, texto in self.MENUS[self.rol_actual]:
            self.crear_item_menu(clave, icono, texto, lambda c=clave: self.navegar(c))
        tk.Frame(self.menu_lateral, bg=COLOR_SIDEBAR, height=10).pack()
        self.crear_item_menu("config", "⚙", "Configuración", self.abrir_cambiar_contrasena)
        self.crear_item_menu("ayuda", "?", "Ayuda", self.mostrar_ayuda)
        self.crear_item_menu("salir", "➜", "Cerrar Sesión", self.cerrar_sesion)

        tk.Label(self.menu_lateral, text="Cuidemos los Yungas\ny sus recursos naturales",
                 bg=COLOR_SIDEBAR, fg="#BFE3BF", font=("Arial", 9, "italic"),
                 justify="left").pack(side="bottom", anchor="w", padx=16, pady=14)

    def crear_item_menu(self, clave, icono, texto, comando):
        fila = tk.Frame(self.menu_lateral, bg=COLOR_SIDEBAR, cursor="hand2")
        fila.pack(fill="x", padx=10, pady=1)
        ic = tk.Label(fila, text=icono, bg=COLOR_SIDEBAR, fg="white",
                      font=("Segoe UI Symbol", 12), width=3)
        ic.pack(side="left", pady=4)
        tx = tk.Label(fila, text=texto, bg=COLOR_SIDEBAR, fg="white",
                      font=("Arial", 10, "bold"), anchor="w")
        tx.pack(side="left", fill="x", expand=True)
        self.items_menu[clave] = (fila, ic, tx)
        for widget in (fila, ic, tx):
            widget.bind("<Button-1>", lambda e, c=comando: c())
            widget.bind("<Enter>", lambda e, k=clave: self.pintar_item(k, COLOR_SIDEBAR_HOVER, True))
            widget.bind("<Leave>", lambda e, k=clave: self.pintar_item(k, COLOR_SIDEBAR, False))

    def pintar_item(self, clave, color, es_hover):
        if es_hover and clave == getattr(self, "vista_actual", None):
            return
        if not es_hover and clave == getattr(self, "vista_actual", None):
            color = COLOR_ACTIVO
        for widget in self.items_menu[clave]:
            widget.configure(bg=color)

    # ----- Barra superior y pie -----
    def construir_barra_superior(self):
        barra = tk.Frame(self.panel_derecho, bg="white", height=52,
                         highlightbackground="#B9DDBA", highlightthickness=1)
        barra.pack(fill="x")
        barra.pack_propagate(False)

        boton = tk.Label(barra, text="☰", bg="white", fg=COLOR_TITULO,
                         font=("Segoe UI Symbol", 17), cursor="hand2")
        boton.pack(side="left", padx=(14, 10))
        boton.bind("<Button-1>", lambda e: self.alternar_menu_lateral())
        tk.Frame(barra, bg="#D5E8D6", width=1).pack(side="left", fill="y", pady=10)
        tk.Label(barra, text="Sistema de Demandas de la Minería Ilegal", bg="white",
                 fg=COLOR_TITULO, font=("Arial", 14, "bold")).pack(side="left", padx=14)

        saludo = tk.Label(barra, text=f"Bienvenido, {self.nombre_visible()}  ▾", bg="white",
                          fg=COLOR_TEXTO, font=("Arial", 10), cursor="hand2")
        saludo.pack(side="right", padx=16)
        menu = tk.Menu(self, tearoff=0)
        menu.add_command(label="Cambiar foto de perfil", command=self.cambiar_foto_perfil)
        menu.add_command(label="Cambiar contraseña", command=self.abrir_cambiar_contrasena)
        menu.add_separator()
        menu.add_command(label="Cerrar sesión", command=self.cerrar_sesion)

        def abrir_menu(evento):
            try:
                menu.tk_popup(evento.x_root, evento.y_root)
            finally:
                menu.grab_release()
        saludo.bind("<Button-1>", abrir_menu)

    def alternar_menu_lateral(self):
        if self.menu_lateral.winfo_ismapped():
            self.menu_lateral.pack_forget()
        else:
            self.menu_lateral.pack(side="left", fill="y", before=self.panel_derecho)

    def construir_pie(self):
        pie = tk.Frame(self.panel_derecho, bg=COLOR_SIDEBAR, height=34)
        pie.pack(side="bottom", fill="x")
        pie.pack_propagate(False)
        tk.Label(pie, text="✿", bg=COLOR_SIDEBAR, fg="#7CFC5A",
                 font=("Segoe UI Symbol", 13)).pack(side="left", padx=(14, 6))
        tk.Label(pie, text="Fundación Socioambiental SEMILLA   |   Guanay – Chulumani, La Paz – Bolivia",
                 bg=COLOR_SIDEBAR, fg="white", font=("Arial", 9)).pack(side="left")

    # ----- Navegación -----
    def navegar(self, clave):
        if clave not in self.vistas:
            return
        if clave != "conexion" and not self.recargar_datos() and self.vista_actual is not None:
            return
        vista = self.vistas[clave]
        if clave == "registrar":
            vista.actualizar_comunidades()
        if hasattr(vista, "refrescar"):
            vista.refrescar()
        vista.tkraise()
        anterior = self.vista_actual
        self.vista_actual = clave
        if "mapa" in self.vistas:
            self.vistas["mapa"].activar(clave == "mapa")
        if anterior in self.items_menu:
            self.pintar_item(anterior, COLOR_SIDEBAR, False)
        if clave in self.items_menu:
            for widget in self.items_menu[clave]:
                widget.configure(bg=COLOR_ACTIVO)

    def al_cambiar_afectaciones(self):
        self.afect_lista.refrescar()

    def mostrar_ayuda(self):
        if self.rol_actual == "administrador":
            texto = "Valida denuncias, registra comunidades, clasifica zonas, administra cuentas, solicitudes y comprueba la conexión."
        elif self.rol_actual == "tecnico":
            texto = "Registra denuncias y evidencias, valida denuncias de otras cuentas, registra comunidades y consulta el mapa y las estadísticas. Otro revisor debe validar tus denuncias. Solo el administrador clasifica las zonas."
        else:
            texto = "Registra denuncias con evidencias opcionales. Puedes editar cada denuncia una vez, solicitar más ediciones y marcar su ubicación. Las estadísticas son de consulta."
        messagebox.showinfo("Ayuda", texto + "\n\nNo registres datos personales sensibles.")

    def abrir_cambiar_contrasena(self):
        ventana = tk.Toplevel(self)
        ventana.title("Cambiar contraseña")
        ventana.geometry("340x320")
        ventana.resizable(False, False)
        ventana.configure(bg=COLOR_FONDO)
        ventana.transient(self)
        ventana.grab_set()

        entradas = []
        for texto in ("Contraseña actual", "Nueva contraseña", "Confirmar nueva contraseña"):
            tk.Label(ventana, text=texto, bg=COLOR_FONDO, fg=COLOR_TEXTO,
                     font=("Arial", 10, "bold")).pack(anchor="w", padx=25, pady=(14, 0))
            entrada = ttk.Entry(ventana, show="*", font=("Arial", 11))
            entrada.pack(fill="x", padx=25, ipady=2)
            entradas.append(entrada)

        def guardar():
            actual, nueva, confirmar = (e.get() for e in entradas)
            if len(nueva) < 8:
                messagebox.showwarning("Aviso", "La nueva contraseña debe tener al menos 8 caracteres.", parent=ventana)
                return
            if nueva != confirmar:
                messagebox.showwarning("Aviso", "Las contraseñas no coinciden.", parent=ventana)
                return
            try:
                db.cambiar_clave(self.id_usuario, self.rol_actual, actual, nueva)
            except Exception as exc:
                messagebox.showerror("MySQL", str(exc), parent=ventana)
                return
            messagebox.showinfo("Listo", "Tu contraseña se actualizó correctamente.", parent=ventana)
            ventana.destroy()

        ttk.Button(ventana, text="GUARDAR", command=guardar).pack(fill="x", padx=25, pady=(20, 0))

    def cerrar_sesion(self):
        confirmar = messagebox.askyesno(
            "Cerrar sesión", "¿Estás seguro de que quieres cerrar sesión?"
        )
        if confirmar:
            self.usuario_actual = self.id_usuario = self.rol_actual = self.cuenta = None
            comunidades.clear(); afectaciones.clear(); marcadores.clear()
            self.cache.cleanup()
            self.cache = tempfile.TemporaryDirectory(prefix="sip_alerta_")
            self.main_frame.destroy()
            self.crear_login()

    def al_cambiar_comunidades(self):
        self.afect_lista.refrescar()


if __name__ == "__main__":
    App().mainloop()

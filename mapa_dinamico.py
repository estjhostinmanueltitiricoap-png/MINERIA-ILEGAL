"""Mapa Tkinter de teselas OpenStreetMap. No envía denuncias ni marcadores al proveedor."""
from concurrent.futures import ThreadPoolExecutor
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError
import io
import json
import math
import os
import sqlite3
import time
import tkinter as tk
from tkinter import ttk, messagebox
import webbrowser
from PIL import Image, ImageTk
import base_datos as db

CENTROS = {'Guanay': (-15.49775, -67.87976, 14),
           'Chulumani': (-16.4099, -67.5256, 14),
           'Vista general': (-15.954, -67.703, 9)}
NIVELES = {'Zona con avistamientos': '#FACC15', 'Zona medianamente afectada': '#F97316',
           'Zona completamente afectada': '#DC2626'}
GEOGRAFICO = 'Geografico'  # x = longitud; y = latitud; nunca confundir con capturas antiguas.
LIM_LAT = 85.05112878
TILE = 256
BASE = Path(__file__).resolve().parent


def proyectar(lat, lon, zoom):
    n = TILE * 2**zoom
    lat = math.radians(max(-LIM_LAT, min(LIM_LAT, lat)))
    return (lon + 180) / 360 * n, (1 - math.asinh(math.tan(lat)) / math.pi) / 2 * n


def desproyectar(x, y, zoom):
    n = TILE * 2**zoom
    return math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * max(0, min(n, y)) / n)))), (x % n) / n * 360 - 180


def caducidad(headers):
    ahora = time.time()
    cc = headers.get('Cache-Control', '')
    for item in cc.split(','):
        k, _, v = item.strip().partition('=')
        if k.lower() == 'max-age':
            try:
                return ahora + max(0, int(v.strip('"')) - int(headers.get('Age', '0')))
            except ValueError:
                pass
    try:
        return parsedate_to_datetime(headers['Expires']).timestamp()
    except (KeyError, TypeError, ValueError, OverflowError):
        return ahora + 7 * 86400


class Teselas:
    def __init__(self):
        config = json.loads((BASE / 'config_mapa.json').read_text(encoding='utf-8'))
        self.url = config['url_teselas']
        self.agente = config['user_agent']
        self.atribucion = config['atribucion']
        self.licencia = config['url_atribucion']
        carpeta = Path(os.getenv('LOCALAPPDATA') or Path.home() / '.cache') / 'SIP_Alerta_Rio'
        carpeta.mkdir(parents=True, exist_ok=True)
        self.archivo = carpeta / 'teselas.sqlite3'
        con = self.conectar()
        try:
            con.execute('CREATE TABLE IF NOT EXISTS tiles (url TEXT PRIMARY KEY, data BLOB, expires REAL, etag TEXT, modified TEXT, accessed REAL)')
            # Limita el tamaño de la caché, sin descargar teselas por adelantado.
            con.execute('DELETE FROM tiles WHERE url IN (SELECT url FROM tiles ORDER BY accessed DESC LIMIT -1 OFFSET 5000)')
            con.commit()
        finally:
            con.close()

    def conectar(self):
        # sqlite3.Connection como context manager no cierra por sí solo; cierre explícito abajo.
        return sqlite3.connect(self.archivo, timeout=10)

    def cargar(self, clave):
        z, x, y = clave
        url = self.url.format(z=z, x=x, y=y)
        con = self.conectar()
        try:
            row = con.execute('SELECT data,expires,etag,modified FROM tiles WHERE url=?', (url,)).fetchone()
            if row and row[1] > time.time():
                con.execute('UPDATE tiles SET accessed=? WHERE url=?', (time.time(), url)); con.commit()
                datos = row[0]
            else:
                headers = {'User-Agent': self.agente, 'Accept': 'image/png,image/*'}
                if row:
                    if row[2]: headers['If-None-Match'] = row[2]
                    if row[3]: headers['If-Modified-Since'] = row[3]
                try:
                    with urlopen(Request(url, headers=headers), timeout=7) as resp:
                        datos = resp.read(2 * 1024 * 1024 + 1)
                        if len(datos) > 2 * 1024 * 1024:
                            raise ValueError('Tesela demasiado grande')
                        with Image.open(io.BytesIO(datos)) as img:
                            if img.size != (TILE, TILE): raise ValueError('Tamaño de tesela inesperado')
                            img.verify()
                        h = resp.headers
                        if 'no-store' not in h.get('Cache-Control', '').lower():
                            con.execute('INSERT OR REPLACE INTO tiles VALUES (?,?,?,?,?,?)', (url, datos, caducidad(h), h.get('ETag'), h.get('Last-Modified'), time.time())); con.commit()
                except HTTPError as exc:
                    if exc.code != 304 or not row: raise
                    datos = row[0]
                    con.execute('UPDATE tiles SET expires=?,accessed=? WHERE url=?', (caducidad(exc.headers), time.time(), url)); con.commit()
            with Image.open(io.BytesIO(datos)) as img:
                return img.convert('RGB')
        finally:
            con.close()


class MapaCanvas(tk.Canvas):
    def __init__(self, padre, al_clic, marcas, seleccion, estado, teselas):
        super().__init__(padre, bg='#DCE5E0', highlightthickness=0, height=300, cursor='hand2')
        self.al_clic, self.marcas, self.seleccion, self.estado = al_clic, marcas, seleccion, estado
        self.teselas = teselas
        self.pool = ThreadPoolExecutor(max_workers=3, thread_name_prefix='mapa')
        self.pendientes, self.fotos, self.fallos = {}, {}, {}
        self.activo = False
        self.tarea = self.poll = None
        self.zoom = 9
        self.cx, self.cy = proyectar(*CENTROS['Vista general'][:2], self.zoom)
        self.inicio = None
        self.bind('<Configure>', lambda e: self.programar())
        self.bind('<ButtonPress-1>', self.pulsar)
        self.bind('<B1-Motion>', self.arrastrar)
        self.bind('<ButtonRelease-1>', self.soltar)
        self.bind('<MouseWheel>', lambda e: self.acercar(1 if e.delta > 0 else -1, e.x, e.y) if e.delta else None)
        self.bind('<Button-4>', lambda e: self.acercar(1, e.x, e.y))
        self.bind('<Button-5>', lambda e: self.acercar(-1, e.x, e.y))
        self.bind('<Destroy>', self.cerrar, add='+')

    def cerrar(self, e):
        if e.widget is self:
            self.activar(False)
            self.pool.shutdown(wait=False, cancel_futures=True)

    def activar(self, valor):
        self.activo = valor
        if valor:
            self.programar()
        else:
            for tarea in (self.tarea, self.poll):
                if tarea is not None: self.after_cancel(tarea)
            self.tarea = self.poll = None
            for k, f in list(self.pendientes.items()):
                if f.cancel(): self.pendientes.pop(k)

    def centrar(self, lat, lon, zoom):
        self.zoom = zoom
        self.cx, self.cy = proyectar(lat, lon, zoom)
        self.programar()

    def origen(self):
        return self.cx - self.winfo_width()/2, self.cy - self.winfo_height()/2

    def limitar(self):
        n = TILE * 2**self.zoom
        self.cx %= n
        self.cy = max(0, min(n, self.cy))

    def acercar(self, paso, x=None, y=None):
        nuevo = max(5, min(19, self.zoom + paso))
        if nuevo == self.zoom: return
        dx = 0 if x is None else x - self.winfo_width()/2
        dy = 0 if y is None else y - self.winfo_height()/2
        factor = 2**(nuevo-self.zoom)
        self.cx = (self.cx+dx)*factor-dx
        self.cy = (self.cy+dy)*factor-dy
        self.zoom = nuevo
        self.limitar(); self.programar()

    def pulsar(self, e):
        self.inicio = (e.x, e.y, self.cx, self.cy)
        self.movido = False

    def arrastrar(self, e):
        if self.inicio is None: return
        x, y, cx, cy = self.inicio
        if self.movido or math.hypot(e.x-x, e.y-y) > 5:
            self.movido = True
            self.cx, self.cy = cx+x-e.x, cy+y-e.y
            self.limitar(); self.programar()

    def soltar(self, e):
        if self.inicio is not None and not self.movido:
            self.al_clic(e.x, e.y)
        self.inicio = None

    def pantalla(self, lat, lon):
        x, y = proyectar(lat, lon, self.zoom)
        n = TILE * 2**self.zoom
        dx = (x-self.cx+n/2) % n-n/2
        return dx+self.winfo_width()/2, y-self.cy+self.winfo_height()/2

    def coordenadas(self, x, y):
        ox, oy = self.origen()
        return desproyectar(ox+x, oy+y, self.zoom)

    def programar(self):
        if not self.activo: return
        if self.tarea is None:
            self.tarea = self.after(50, self.dibujar)

    def reintentar(self):
        self.fallos.clear(); self.programar()

    def dibujar(self):
        self.tarea = None
        if not self.activo: return
        w,h = self.winfo_width(), self.winfo_height()
        if w < 10 or h < 10: return
        self.delete('all')
        ox,oy = self.origen(); n = 2**self.zoom
        visibles = {}
        for iy in range(max(0, math.floor(oy/TILE)), min(n-1, math.floor((oy+h-1)/TILE))+1):
            for ix in range(math.floor(ox/TILE), math.floor((ox+w-1)/TILE)+1):
                clave = (self.zoom, ix%n, iy)
                visibles.setdefault(clave, []).append((ix*TILE-ox, iy*TILE-oy))
        for k,f in list(self.pendientes.items()):
            if k not in visibles and f.cancel(): self.pendientes.pop(k)
        for k,f in list(self.pendientes.items()):
            if f.done():
                self.pendientes.pop(k)
                try:
                    img = f.result()
                    if k in visibles: self.fotos[k] = ImageTk.PhotoImage(img, master=self)
                except Exception:
                    self.fallos[k] = time.monotonic()
        # Las imágenes Tk solo existen en el hilo de la interfaz.
        for k in list(self.fotos):
            if k not in visibles: self.fotos.pop(k)
        for k in list(self.fallos):
            if time.monotonic()-self.fallos[k] > 30: self.fallos.pop(k)
        cargando = False
        for k, posiciones in visibles.items():
            foto = self.fotos.get(k)
            if foto is None and k not in self.fallos:
                cargando = True
                if k not in self.pendientes:
                    self.pendientes[k] = self.pool.submit(self.teselas.cargar, k)
            for x,y in posiciones:
                if foto is not None: self.create_image(round(x), round(y), anchor='nw', image=foto)
                else: self.create_rectangle(x,y,x+TILE,y+TILE, outline='#B8C8BE', fill='#E4EAE6')
        mid, posicion = self.seleccion()
        for m in self.marcas():
            x,y = self.pantalla(m['y'],m['x'])
            if -12 <= x <= w+12 and -12 <= y <= h+12:
                self.create_rectangle(x-7,y-7,x+7,y+7,fill=NIVELES.get(m['nivel'],'#777777'),outline='white',width=2)
                if mid == m['id']: self.create_rectangle(x-11,y-11,x+11,y+11,outline='#183B2B',width=2)
        if posicion is not None and mid is None:
            x,y = self.pantalla(*posicion)
            self.create_rectangle(x-10,y-10,x+10,y+10,outline='#183B2B',width=3,dash=(3,2))
        if any(k in self.fallos for k in visibles):
            self.estado.set('No se pudieron cargar algunas teselas. Comprueba Internet y pulsa Reintentar.')
        elif cargando: self.estado.set('Cargando mapa…')
        else: self.estado.set(f'Mapa disponible · Zoom {self.zoom}')
        if self.poll is not None: self.after_cancel(self.poll)
        self.poll = self.after(120, self.revisar) if self.pendientes else None

    def revisar(self):
        self.poll = None
        if self.tarea is None:
            self.dibujar()


class VistaGeografica(ttk.Frame):
    def __init__(self, padre, app, marcas, denuncias=lambda: []):
        super().__init__(padre, padding=7)
        self.app, self.origen_marcas = app, marcas
        self.denuncias = denuncias
        self.d_id = None
        self.id_marca = self.posicion = None
        barra = ttk.Frame(self); barra.pack(fill='x', pady=3)
        self.lugar = tk.StringVar(value='Vista general')
        ttk.Label(barra, text='Ir a:').pack(side='left')
        combo = ttk.Combobox(barra, textvariable=self.lugar, values=list(CENTROS), state='readonly', width=16)
        combo.pack(side='left', padx=4); combo.bind('<<ComboboxSelected>>', lambda e: self.centrar())
        self.estado = tk.StringVar(value='')
        self.aviso = tk.StringVar(value='Arrastra para mover el mapa. Haz clic para seleccionar una zona.')
        self.teselas = Teselas()
        for label, fn in [('+', lambda: self.canvas.acercar(1)), ('−', lambda: self.canvas.acercar(-1)), ('Centrar', self.centrar), ('Reintentar', lambda: self.canvas.reintentar())]:
            ttk.Button(barra,text=label,command=fn).pack(side='left',padx=2)
        leyenda = ttk.Frame(self); leyenda.pack(fill='x')
        for label,color in NIVELES.items():
            tk.Label(leyenda,text='■',fg=color,bg='#DDF3DD',font=('Arial',13,'bold')).pack(side='left')
            ttk.Label(leyenda,text=label,font=('Arial',9)).pack(side='left',padx=(1,7))
        if app.rol_actual == 'usuario':
            ttk.Label(leyenda,text='  ■ Ubicación sin clasificar',foreground='#666666').pack(side='left')
        # Empaquetar controles antes del mapa asegura que siempre quedan visibles.
        pie = ttk.Frame(self); pie.pack(side='bottom',fill='x')
        ttk.Label(pie,textvariable=self.aviso,wraplength=700).pack(anchor='w')
        info = ttk.Frame(pie); info.pack(fill='x')
        ttk.Label(pie,textvariable=self.estado,font=('Arial',9),wraplength=650).pack(anchor='w',before=info)
        enlace = ttk.Label(info,text=self.teselas.atribucion,cursor='hand2',foreground='#1B5E20',font=('Arial',9,'underline'))
        enlace.pack(side='right'); enlace.bind('<Button-1>',lambda e: webbrowser.open(self.teselas.licencia))
        ttk.Label(info,text='  ').pack(side='right')
        reportar = ttk.Label(info,text='Informar error del mapa',cursor='hand2',font=('Arial',9,'underline'))
        reportar.pack(side='right'); reportar.bind('<Button-1>',lambda e:webbrowser.open('https://www.openstreetmap.org/fixthemap'))
        fila = ttk.Frame(pie); fila.pack(fill='x',pady=4)
        self.nivel = tk.StringVar(value=next(iter(NIVELES)))
        self.coord = tk.StringVar(value='Sin punto seleccionado')
        self.area = tk.StringVar(value='')
        if app.rol_actual == 'administrador':
            ttk.Label(fila,text='Nivel:').pack(side='left')
            ttk.Combobox(fila,textvariable=self.nivel,values=list(NIVELES),state='readonly',width=29).pack(side='left',padx=4)
            ttk.Label(fila,text='Área ha:').pack(side='left')
            ttk.Entry(fila,textvariable=self.area,width=8).pack(side='left',padx=3)
        elif app.rol_actual == 'usuario':
            ttk.Label(fila,text='Denuncia:').pack(side='left')
            self.elegir = ttk.Combobox(fila,state='readonly',width=35)
            self.elegir.pack(side='left',padx=4)
            self.elegir.bind('<<ComboboxSelected>>',lambda _:self.seleccionar_denuncia(int(self.elegir.get().split(' | ')[0])))
        else:
            ttk.Label(fila,text='Técnico: consulta cartográfica; solo el administrador asigna estados.').pack(side='left')
        ttk.Label(pie,textvariable=self.coord,font=('Arial',9)).pack(anchor='w')
        fila2 = ttk.Frame(pie); fila2.pack(fill='x',pady=3)
        self.descripcion = ttk.Entry(fila2)
        if app.rol_actual == 'administrador':
            ttk.Label(fila2,text='Descripción:').pack(side='left')
            self.descripcion.pack(side='left',fill='x',expand=True,padx=4)
            botones=[('Guardar',self.guardar),('Eliminar',self.eliminar),('Cancelar',self.cancelar)]
        elif app.rol_actual == 'usuario':
            botones=[('Guardar ubicación',self.guardar),('Cancelar',self.cancelar)]
        else:
            ttk.Label(fila2,text='Observación técnica:').pack(side='left')
            self.descripcion.pack(side='left',fill='x',expand=True,padx=4)
            botones=[('Guardar observación',self.guardar_nota),('Quitar selección',self.cancelar)]
        for label,fn in botones:
            ttk.Button(fila2,text=label,command=fn).pack(side='left',padx=2)
        self.canvas = MapaCanvas(self,self.clic,self.marcas,lambda:(self.id_marca,self.posicion),self.estado,self.teselas)
        self.canvas.pack(fill='both',expand=True,pady=4)

    def marcas(self):
        return [m for m in self.origen_marcas() if m['mapa'] == GEOGRAFICO]

    def activar(self, activo):
        if activo: self.refrescar()
        self.canvas.activar(activo)

    def refrescar(self):
        if hasattr(self,'elegir'):
            valores=[f"{d['id']} | {d['comunidad']} | {d['tipo']}" for d in self.denuncias()]
            self.elegir['values']=valores
            actual=next((v for v in valores if v.split(' | ')[0]==str(self.d_id)),'')
            self.elegir.set(actual)
            if not actual:self.d_id=None
        self.canvas.programar()

    def seleccionar_denuncia(self,did):
        if self.app.rol_actual!='usuario':return
        d=next((d for d in self.denuncias() if d['id']==did),None)
        if not d:return
        self.d_id=did;self.id_marca=None;self.posicion=None
        if d.get('latitud') is not None:
            self.posicion=(d['latitud'],d['longitud']);self.id_marca='d:'+str(did)
            self.canvas.centrar(*self.posicion,16)
        elif d.get('municipio') in CENTROS:
            self.lugar.set(d['municipio']);self.canvas.centrar(*CENTROS[d['municipio']])
        self.aviso.set(f'Denuncia #{did}: pulsa el lugar exacto en el mapa y guarda la ubicación.')
        self.actualizar_coord();self.refrescar()

    def centrar(self):
        self.cancelar(); self.canvas.centrar(*CENTROS[self.lugar.get()])
    def actualizar_coord(self):
        self.coord.set(f'Lat {self.posicion[0]:.6f} | Lon {self.posicion[1]:.6f}' if self.posicion else 'Sin punto seleccionado')
    def cancelar(self):
        self.id_marca = self.posicion = None
        self.descripcion.delete(0,tk.END); self.area.set('');self.actualizar_coord()
        self.aviso.set('Arrastra para mover el mapa. Haz clic para seleccionar una zona.')
        self.refrescar()
    def clic(self,x,y):
        self.id_marca = None; self.descripcion.delete(0,tk.END);self.area.set('')
        rol=self.app.rol_actual
        for m in reversed(self.marcas()):
            px,py = self.canvas.pantalla(m['y'],m['x'])
            if abs(px-x)<=11 and abs(py-y)<=11:
                if rol=='usuario' and m.get('denuncia_id')!=self.d_id:continue
                self.id_marca=m['id']; self.posicion=(m['y'],m['x'])
                self.nivel.set(m['nivel'] if m['nivel'] in NIVELES else next(iter(NIVELES)))
                self.descripcion.insert(0,m.get('descripcion') or '')
                if m.get('denuncia_id') is not None:
                    d=next((d for d in self.denuncias() if d['id']==m['denuncia_id']),None)
                    if d and d.get('area_ha') is not None:self.area.set(str(d['area_ha']))
                    if d and rol=='tecnico':
                        self.descripcion.delete(0,tk.END);self.descripcion.insert(0,d.get('nota_tecnica') or '')
                    if d and d.get('nota_tecnica') and rol!='tecnico':
                        self.aviso.set('Observación técnica: '+d['nota_tecnica'])
                self.aviso.set(f"{m.get('descripcion') or 'Marcador'} · {m['nivel']}")
                break
        else:
            ox,oy = self.canvas.origen();n=2**self.canvas.zoom
            clave=(self.canvas.zoom, math.floor((ox+x)/TILE)%n,math.floor((oy+y)/TILE))
            if clave not in self.canvas.fotos:
                self.posicion=None;self.aviso.set('Carga el mapa antes de marcar una zona nueva.')
            else:
                self.posicion=self.canvas.coordenadas(x,y)
                self.aviso.set('Selecciona una denuncia y guarda su ubicación.' if rol=='usuario' else ('Punto seleccionado para consulta.' if rol=='tecnico' else 'Zona seleccionada. Elige un nivel y pulsa Guardar.'))
        self.actualizar_coord();self.refrescar()
    def guardar(self):
        if self.posicion is None:
            messagebox.showinfo('Mapa','Selecciona un punto del mapa primero.',parent=self);return
        lat,lon=self.posicion
        rol=self.app.rol_actual
        if rol=='usuario':
            if self.d_id is None:messagebox.showinfo('Mapa','Selecciona una de tus denuncias.',parent=self);return
            if not messagebox.askyesno('Ubicación','¿Guardar esta ubicación? Si ya estaba ubicada o revisada, el cambio consume una edición.',parent=self):return
            ok=self.app.operacion(db.ubicar_denuncia,self.app.id_usuario,self.d_id,lat,lon)
        elif rol=='administrador':
            if isinstance(self.id_marca,str) and self.id_marca.startswith('d:'):
                area=self.area.get().strip().replace(',','.') or None
                ok=self.app.operacion(db.clasificar_zona,self.app.id_usuario,int(self.id_marca[2:]),self.nivel.get(),area)
            else:
                if self.area.get().strip():messagebox.showinfo('Área','El área se registra únicamente sobre una denuncia ubicada.',parent=self);return
                ok=self.app.operacion(db.guardar_marcador,self.app.id_usuario,self.id_marca,GEOGRAFICO,lon,lat,self.nivel.get(),self.descripcion.get().strip())
        else:return
        if ok:self.cancelar();self.aviso.set('Ubicación o clasificación guardada en MySQL.')
    def guardar_nota(self):
        if self.app.rol_actual!='tecnico' or not isinstance(self.id_marca,str) or not self.id_marca.startswith('d:'):
            messagebox.showinfo('Mapa','Selecciona el marcador de una denuncia ubicada.',parent=self);return
        if self.app.operacion(db.guardar_nota_tecnica,self.app.id_usuario,int(self.id_marca[2:]),self.descripcion.get()):
            self.cancelar();self.aviso.set('Observación técnica guardada. El nivel de zona no se modificó.')
    def eliminar(self):
        if self.app.rol_actual != 'administrador' or self.id_marca is None:
            messagebox.showinfo('Mapa','Selecciona un marcador existente.',parent=self);return
        if isinstance(self.id_marca,str):
            messagebox.showinfo('Mapa','La ubicación de una denuncia se conserva como parte de su historial. Puedes cambiar su clasificación.',parent=self);return
        if messagebox.askyesno('Mapa','¿Eliminar el marcador oficial seleccionado?',parent=self) and self.app.operacion(db.borrar_marcador,self.app.id_usuario,self.id_marca):
            self.cancelar();self.aviso.set('Marcador eliminado.')

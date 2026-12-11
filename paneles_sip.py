"""Paneles SIP 2: estadística descriptiva, gestión y edición de denuncias."""
from pathlib import Path
from collections import defaultdict
import json
import statistics
import tkinter as tk
from tkinter import ttk, messagebox
import base_datos as db

ROL_NOMBRES={1:'Administrador',2:'Usuario',3:'Técnico ambiental'}


def tabla(parent, columnas, anchos=None, height=10):
    cont=ttk.Frame(parent); cont.pack(fill='both',expand=True,pady=5)
    t=ttk.Treeview(cont,columns=columnas,show='headings',height=height)
    for i,col in enumerate(columnas):
        t.heading(col,text=col); t.column(col,width=(anchos[i] if anchos else 120),minwidth=65,stretch=True)
    sy=ttk.Scrollbar(cont,orient='vertical',command=t.yview)
    sx=ttk.Scrollbar(cont,orient='horizontal',command=t.xview)
    t.configure(yscrollcommand=sy.set,xscrollcommand=sx.set)
    t.grid(row=0,column=0,sticky='nsew'); sy.grid(row=0,column=1,sticky='ns'); sx.grid(row=1,column=0,sticky='ew')
    cont.rowconfigure(0,weight=1); cont.columnconfigure(0,weight=1)
    return t


def llenar(t, filas):
    t.delete(*t.get_children())
    for f in filas: t.insert('', 'end', values=f)


def titulo(parent, texto, subtitulo):
    ttk.Label(parent,text=texto,font=('Arial',18,'bold')).pack(anchor='w',pady=(0,3))
    ttk.Label(parent,text=subtitulo,wraplength=750).pack(anchor='w',pady=(0,8))


def seleccionado(t):
    sel=t.selection()
    return int(t.item(sel[0],'values')[0]) if sel else None


class VistaUsuarios(ttk.Frame):
    def __init__(self,parent,app):
        super().__init__(parent,padding=10); self.app=app; self.filas=[]
        titulo(self,'Gestión de usuarios','Editar datos y roles, desactivar cuentas o restaurarlas. Las denuncias históricas se conservan.')
        f=ttk.Frame(self); f.pack(fill='x'); self.busqueda=tk.StringVar()
        ttk.Label(f,text='Buscar:').pack(side='left'); ttk.Entry(f,textvariable=self.busqueda).pack(side='left',fill='x',expand=True,padx=4)
        self.busqueda.trace_add('write',lambda *_:self.filtrar())
        ttk.Button(f,text='Actualizar',command=self.refrescar).pack(side='right')
        self.t=tabla(self,('ID','Nombre','Apellido','Correo','Rol','Estado'),[45,110,110,190,125,85])
        botones=ttk.Frame(self); botones.pack(fill='x')
        for label,fn in [('Modificar usuario',self.modificar),('Eliminar / desactivar',lambda:self.cambiar(False)),('Reactivar',lambda:self.cambiar(True))]:
            ttk.Button(botones,text=label,command=fn).pack(side='left',padx=3)
    def refrescar(self):
        try:self.filas=db.listar_usuarios(self.app.id_usuario); self.filtrar()
        except Exception as e:messagebox.showerror('Usuarios',str(e),parent=self)
    def filtrar(self):
        texto=self.busqueda.get().casefold()
        llenar(self.t,[(r['id'],r['nombre'],r['apellido'],r['email'],ROL_NOMBRES.get(r['id_rol'],'Otro'),'Activa' if r['activo'] else 'Desactivada') for r in self.filas if texto in ' '.join(str(v) for v in r.values()).casefold()])
    def modificar(self):
        uid=seleccionado(self.t); r=next((r for r in self.filas if r['id']==uid),None)
        if not r:messagebox.showinfo('Usuarios','Selecciona una cuenta.',parent=self);return
        w=tk.Toplevel(self); w.title('Modificar usuario'); w.transient(self); w.grab_set(); w.resizable(False,False)
        f=ttk.Frame(w,padding=15);f.pack(fill='both',expand=True); campos=[]
        for k,label in [('nombre','Nombre'),('apellido','Apellido'),('email','Correo electrónico')]:
            ttk.Label(f,text=label).pack(anchor='w'); e=ttk.Entry(f,width=43);e.insert(0,r[k]);e.pack(fill='x',pady=(0,6));campos.append(e)
        ttk.Label(f,text='Rol').pack(anchor='w'); rol=ttk.Combobox(f,values=list(ROL_NOMBRES.values()),state='readonly');rol.set(ROL_NOMBRES[r['id_rol']]);rol.pack(fill='x')
        def guardar():
            rid=next(k for k,v in ROL_NOMBRES.items() if v==rol.get())
            if rid!=r['id_rol'] and not messagebox.askyesno('Cambiar rol','¿Confirmar el cambio de permisos?',parent=w):return
            if self.app.operacion(db.modificar_usuario,self.app.id_usuario,uid,*(e.get().strip() for e in campos),rid):
                w.destroy(); self.refrescar()
        ttk.Button(f,text='Guardar cambios',command=guardar).pack(pady=10)
    def cambiar(self,activo):
        uid=seleccionado(self.t)
        if uid is None:messagebox.showinfo('Usuarios','Selecciona una cuenta.',parent=self);return
        if messagebox.askyesno('Confirmar',('Reactivar' if activo else 'Desactivar')+f' la cuenta #{uid}? Se conservarán sus registros.',parent=self):
            if self.app.operacion(db.estado_usuario,self.app.id_usuario,uid,activo):self.refrescar()


class VistaSolicitudes(ttk.Frame):
    def __init__(self,parent,app):
        super().__init__(parent,padding=10);self.app=app;self.filas=[]
        titulo(self,'Solicitudes de edición','Cada aprobación permite una edición adicional. El permiso se consume al guardar.')
        self.t=tabla(self,('ID','Denuncia','Usuario','Motivo','Estado','Fecha'),[45,75,150,240,95,135])
        f=ttk.Frame(self);f.pack(fill='x')
        for label,fn in [('Aprobar',lambda:self.resolver('Aprobada')),('Rechazar',lambda:self.resolver('Rechazada')),('Ver motivo',self.detalle),('Actualizar',self.refrescar)]:
            ttk.Button(f,text=label,command=fn).pack(side='left',padx=3)
    def refrescar(self):
        try:
            self.filas=db.solicitudes(self.app.id_usuario)
            llenar(self.t,[(r['id'],r['id_denuncia'],r['email'],r['motivo'],r['estado'],str(r['fecha'])) for r in self.filas])
        except Exception as e:messagebox.showerror('Solicitudes',str(e),parent=self)
    def detalle(self):
        sid=seleccionado(self.t);r=next((r for r in self.filas if r['id']==sid),None)
        if r:messagebox.showinfo('Motivo de edición',r['motivo'],parent=self)
    def resolver(self,estado):
        sid=seleccionado(self.t)
        if sid is None:messagebox.showinfo('Solicitudes','Selecciona una solicitud.',parent=self);return
        if messagebox.askyesno('Confirmar',f'¿Marcar solicitud #{sid} como {estado.lower()}?',parent=self):
            if self.app.operacion(db.resolver_solicitud,self.app.id_usuario,sid,estado):self.refrescar()


class VistaConexion(ttk.Frame):
    def __init__(self,parent,app):
        super().__init__(parent,padding=15);self.app=app
        titulo(self,'Comprobar conexión a base de datos','Diagnóstico integrado de Python, MySQL/MariaDB, esquema y dependencias.')
        self.salida=tk.Text(self,height=14,wrap='word',bg='white',fg='#1F3D2B',font=('Consolas',11),padx=10,pady=10);self.salida.pack(fill='both',expand=True)
        ttk.Button(self,text='Comprobar conexión',command=self.comprobar).pack(anchor='w',pady=8)
        self.mostrar('Pulsa el botón para comprobar la conexión con semillasf.')
    def mostrar(self,texto):
        self.salida.configure(state='normal');self.salida.delete('1.0','end');self.salida.insert('1.0',texto);self.salida.configure(state='disabled')
    def comprobar(self):
        import sys,bcrypt
        try:
            info=db.diagnostico(self.app.id_usuario)
            self.mostrar(f'CONEXIÓN CORRECTA\n\nPython: {sys.version.split()[0]}\nbcrypt: {bcrypt.__version__}\nBase: {info["base"]}\nServidor: {info["version"]}\nTablas, columnas y 3 roles: verificados.\n')
        except Exception as e:self.mostrar(f'NO SE PUDO COMPROBAR\n\n{e}\n\nRevisa MySQL en XAMPP, config_mysql.json y actualizar_sip_v2.sql.')


def editar_dialogo(parent,app,d,comunidades,tipos,al_guardar):
    w=tk.Toplevel(parent);w.title(f'Editar denuncia #{d["id"]}');w.transient(parent.winfo_toplevel());w.grab_set();w.resizable(False,False)
    f=ttk.Frame(w,padding=14);f.pack(fill='both',expand=True)
    ttk.Label(f,text='Al guardar se consume una edición y la denuncia vuelve a Pendiente.',wraplength=430).pack(anchor='w',pady=(0,8))
    ttk.Label(f,text='Fecha (AAAA-MM-DD)').pack(anchor='w');fecha=ttk.Entry(f);fecha.insert(0,d['fecha']);fecha.pack(fill='x')
    ttk.Label(f,text='Municipio').pack(anchor='w');mun=ttk.Combobox(f,values=['Guanay','Chulumani'],state='readonly');mun.set(d.get('municipio') or 'Guanay');mun.pack(fill='x')
    ttk.Label(f,text='Comunidad').pack(anchor='w');co=ttk.Combobox(f,state='readonly');co.pack(fill='x')
    def actualizar(*_):
        co['values']=[c['nombre'] for c in comunidades if c['municipio']==mun.get()]
        if co.get() not in co['values']:co.set('')
    actualizar();co.set(d['comunidad'] if d['comunidad'] in co['values'] else '');mun.bind('<<ComboboxSelected>>',actualizar)
    ttk.Label(f,text='Tipo de daño').pack(anchor='w');tipo=ttk.Combobox(f,values=tipos,state='readonly');tipo.set(d['tipo'] if d['tipo'] in tipos else tipos[0]);tipo.pack(fill='x')
    ttk.Label(f,text='Descripción').pack(anchor='w');desc=tk.Text(f,width=53,height=6,wrap='word');desc.insert('1.0',d['descripcion']);desc.pack(fill='x')
    ttk.Label(f,text='Las evidencias originales se mantienen. Si cambia la comunidad, vuelve a ubicar la denuncia.',wraplength=430).pack(anchor='w',pady=6)
    def guardar():
        if app.operacion(db.editar_denuncia,app.id_usuario,d['id'],fecha.get().strip(),co.get(),mun.get(),tipo.get(),desc.get('1.0','end-1c').strip()):
            w.destroy();al_guardar()
    ttk.Button(f,text='Guardar edición',command=guardar).pack(pady=6)


def matriz(filas,dimension='tipo'):
    municipios=['Chulumani','Guanay','Sin municipio']
    m=defaultdict(lambda:defaultdict(int))
    for r in filas:m[r[dimension]][r['municipio']]+=r['cantidad']
    otros=sorted({r['municipio'] for r in filas}-set(municipios));municipios+=otros
    return municipios,[(k,*[m[k][x] for x in municipios],sum(m[k].values())) for k in sorted(m)]


def serie(filas):
    meses=defaultdict(lambda:[0,0,0.0]);
    for r in filas:
        d=meses[r['mes']];d[0]+=r['cantidad'];d[1]+=r['con_area'];d[2]+=float(r['area'] or 0)
    return [(k,*meses[k]) for k in sorted(meses)]


class VistaEstadisticas(ttk.Frame):
    def __init__(self,parent,app):
        super().__init__(parent,padding=8);self.app=app;self.filas=[];self.barras=[]
        titulo(self,'Estadísticas matemáticas','Matrices de frecuencia, porcentajes y series temporales. Datos agregados de MySQL; solo consulta.')
        f=ttk.Frame(self);f.pack(fill='x');self.mun=tk.StringVar(value='Todos');self.anio=tk.StringVar(value='Todos');self.prueba=tk.BooleanVar(value=False)
        ttk.Label(f,text='Municipio').pack(side='left');m=ttk.Combobox(f,textvariable=self.mun,values=['Todos','Chulumani','Guanay','Sin municipio'],state='readonly',width=13);m.pack(side='left',padx=4);m.bind('<<ComboboxSelected>>',lambda _:self.render())
        ttk.Label(f,text='Año').pack(side='left');self.anos=ttk.Combobox(f,textvariable=self.anio,values=['Todos'],state='readonly',width=7);self.anos.pack(side='left',padx=4);self.anos.bind('<<ComboboxSelected>>',lambda _:self.render())
        ttk.Checkbutton(f,text='Incluir datos de prueba',variable=self.prueba,command=self.refrescar).pack(side='left',padx=4)
        ttk.Button(f,text='Actualizar',command=self.refrescar).pack(side='right')
        self.kpi=tk.StringVar(value='');ttk.Label(self,textvariable=self.kpi,font=('Arial',10,'bold'),wraplength=770).pack(anchor='w',pady=6)
        tabs=ttk.Notebook(self);tabs.pack(fill='both',expand=True)
        a=ttk.Frame(tabs,padding=5);b=ttk.Frame(tabs,padding=5);c=ttk.Frame(tabs,padding=5);d=ttk.Frame(tabs,padding=5);e=ttk.Frame(tabs,padding=5)
        for x,t in [(a,'Matriz de impacto'),(b,'Por comunidad'),(c,'Serie mensual'),(d,'Gráficos'),(e,'Referencia Excel')]:tabs.add(x,text=t)
        self.tm=tabla(a,('Impacto','Chulumani','Guanay','Sin municipio','Total','%'),[230,90,90,100,70,70]);ttk.Label(a,text='M[i,j] = número de denuncias del impacto i en el municipio j. Porcentaje = frecuencia / total × 100.',wraplength=730).pack(anchor='w')
        self.tc=tabla(b,('Municipio','Comunidad','Pendiente','En proceso','Validada','Resuelta','Rechazada','Total'),[100,180,80,80,80,80,80,65]);
        self.ts=tabla(c,('Mes','Denuncias','Con área','Área (ha)','Frecuencia relativa'),[110,100,100,120,130]);self.resumen=tk.StringVar();ttk.Label(c,textvariable=self.resumen,wraplength=730).pack(anchor='w')
        self.canvas=tk.Canvas(d,bg='white',highlightthickness=0);self.canvas.pack(fill='both',expand=True);self.canvas.bind('<Configure>',lambda _:self.grafico());self.grafico_tipo=tk.StringVar(value='Impactos');
        opts=ttk.Combobox(d,textvariable=self.grafico_tipo,values=['Impactos','Denuncias mensuales','Área mensual (ha)'],state='readonly');opts.pack(anchor='w');opts.bind('<<ComboboxSelected>>',lambda _:self.grafico())
        self.dibujar_ref(e)
    def dibujar_ref(self,parent):
        ttk.Label(parent,text='Fuente: tarea .xlsx, Hoja1 y Hoja2. Datos aportados por el grupo, no verificados ni mezclados con MySQL.',wraplength=740).pack(anchor='w')
        try:
            r=json.loads((Path(__file__).parent/'referencia_estadistica.json').read_text(encoding='utf-8'))
        except (OSError,ValueError):return
        nt=ttk.Notebook(parent);nt.pack(fill='both',expand=True);a=ttk.Frame(nt);b=ttk.Frame(nt);c=ttk.Frame(nt);nt.add(a,text='Impacto por municipio');nt.add(b,text='Año / hectáreas');nt.add(c,text='2022–2026 mensual')
        llenar(tabla(a,('Impacto','Chulumani','Guanay'),[330,115,115]),r['impacto']);llenar(tabla(b,('Año','Denuncias Yungas','Áreas afectadas (ha)'),[110,180,190]),r['anual']);llenar(tabla(c,('Mes','Denuncias registradas','Área afectada'),[110,190,190]),r['mensual'])
    def refrescar(self):
        try:self.filas=db.datos_estadisticos(self.app.id_usuario,self.prueba.get())
        except Exception as e:messagebox.showerror('Estadísticas',str(e),parent=self);return
        anos=['Todos']+sorted({r['mes'][:4] for r in self.filas if r['mes']});self.anos['values']=anos
        if self.anio.get() not in anos:self.anio.set('Todos')
        self.render()
    def render(self):
        f=[r for r in self.filas if (self.mun.get()=='Todos' or r['municipio']==self.mun.get()) and (self.anio.get()=='Todos' or r['mes'].startswith(self.anio.get()))]
        total=sum(r['cantidad'] for r in f);narea=sum(r['con_area'] for r in f);area=sum(float(r['area'] or 0) for r in f);sim=sum(r['cantidad'] for r in f if r['es_simulada'])
        area_txt=f'{area:.2f} ha ({narea} con estimación)' if narea else 'Sin mediciones'
        self.kpi.set(f'Total: {total}   |   Validadas: {sum(r["cantidad"] for r in f if r["estado"]=="Validada")}   |   Prueba: {sim}   |   Área estimada: {area_txt}')
        _,m=matriz(f);llenar(self.tm,[(x[0],*x[1:4],x[-1],f'{100*x[-1]/total:.1f}%' if total else '0%') for x in m]+[('TOTAL',*[sum(x[i] for x in m) for i in (1,2,3)],total,'100%' if total else '0%')]);
        g=defaultdict(lambda:defaultdict(int));estados=['Pendiente','En proceso','Validada','Resuelta','Rechazada']
        for r in f:g[(r['municipio'],r['comunidad'])][r['estado']]+=r['cantidad']
        llenar(self.tc,[(mun,co,*[v[e] for e in estados],sum(v.values())) for (mun,co),v in sorted(g.items())])
        ser=serie(f);llenar(self.ts,[(k,n,a,f'{h:.2f}' if a else 'Sin dato',f'{100*n/total:.1f}%' if total else '0%') for k,n,a,h in ser]);
        nums=[x[1] for x in ser];modas=statistics.multimode(nums) if nums else []
        self.resumen.set((f'Meses con registros: {len(nums)} | Media: {statistics.mean(nums):.2f} | Mediana: {statistics.median(nums):.2f} | Moda(s): {", ".join(map(str,modas))} | Desv. poblacional: {statistics.pstdev(nums):.2f}' if nums else 'Sin datos para calcular medidas.')+'\nLa suma de hectáreas es estimada por denuncia; no equivale a superficie única sin solapamientos.')
        self.barras=m;self.series=ser;self.grafico()
    def grafico(self):
        c=self.canvas;c.delete('all');w=c.winfo_width();h=c.winfo_height()
        if w<80 or h<80:return
        modo=self.grafico_tipo.get()
        if modo=='Impactos':
            datos=[(r[0],r[-1]) for r in sorted(self.barras,key=lambda r:r[-1],reverse=True)[:8]]
            subt='8 impactos más frecuentes (número de denuncias)'
        else:
            datos=[(r[0],r[1] if modo=='Denuncias mensuales' else (r[3] if r[2] else None)) for r in getattr(self,'series',[])];datos=datos[-12:];subt='Últimos 12 meses con registros · '+modo
        c.create_text(12,12,text=subt,anchor='nw',font=('Arial',11,'bold'),fill='#1F3D2B')
        if not datos or not any(v is not None for _,v in datos):c.create_text(w/2,h/2,text='Sin datos para graficar',fill='#64748b');return
        if modo!='Impactos':
            # Gráfico de líneas como en el Excel; los valores de área desconocidos no se convierten en cero.
            x0,y0,x1,y1=58,45,w-22,h-45
            if x1<=x0 or y1<=y0:return
            mx=max(v for _,v in datos if v is not None) or 1
            for i in range(5):
                y=y1-(y1-y0)*i/4
                c.create_line(x0,y,x1,y,fill='#dce7df');c.create_text(x0-7,y,text=f'{mx*i/4:.1f}',anchor='e',fill='#526b5c',font=('Arial',9))
            anterior=None
            for i,(mes,v) in enumerate(datos):
                x=(x0+x1)/2 if len(datos)==1 else x0+(x1-x0)*i/(len(datos)-1)
                if i%max(1,(len(datos)+5)//6)==0 or i==len(datos)-1:
                    c.create_text(x,y1+14,text=mes,font=('Arial',8),fill='#526b5c')
                if v is None:anterior=None;continue
                y=y1-(y1-y0)*v/mx
                if anterior:c.create_line(*anterior,x,y,fill='#27936a',width=3)
                c.create_oval(x-4,y-4,x+4,y+4,fill='#27936a',outline='white');anterior=(x,y)
            return
        mx=max(v for _,v in datos) or 1;iz=min(235,int(w*.40));dy=max(15,(h-44)/len(datos));bw=max(10,w-iz-65)
        for i,(nombre,v) in enumerate(datos):
            y=35+i*dy;c.create_text(8,y+dy*.35,text=nombre[:32],anchor='w',font=('Arial',9),fill='#1F3D2B')
            c.create_rectangle(iz,y,iz+bw*v/mx,y+dy*.7,fill='#27936a',outline='');c.create_text(iz+bw*v/mx+5,y+dy*.35,text=f'{v:.2f}' if isinstance(v,float) else str(v),anchor='w',fill='#1F3D2B')

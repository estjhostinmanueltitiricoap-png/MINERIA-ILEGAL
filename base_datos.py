"""Acceso a las tablas originales de semillasf y a las ampliaciones SIP."""
from contextlib import contextmanager
from pathlib import Path
import json
import hashlib
import hmac
import secrets
import bcrypt
from datetime import date

BASE = Path(__file__).resolve().parent
MAX_ARCHIVO = 8 * 1024 * 1024
ROLES = {1: 'administrador', 2: 'usuario', 3: 'tecnico'}
REVISORES = ('administrador', 'tecnico')
DENUNCIANTES = ('usuario', 'tecnico')
NIVELES_ZONA = ('Zona con avistamientos','Zona medianamente afectada','Zona completamente afectada')


PREFIJOS_BCRYPT = ('$2a$', '$2b$', '$2y$')


def hash_clave(clave):
    datos = clave.encode('utf-8')
    if len(datos) > 72:
        raise ValueError('La contraseña no puede superar 72 bytes en UTF-8.')
    return bcrypt.hashpw(datos, bcrypt.gensalt(rounds=12)).decode('ascii')


def _hash_pbkdf2_legado(clave):
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac('sha256', clave.encode('utf-8'), salt, 600000)
    return f'pbkdf2_sha256$600000${salt.hex()}${digest.hex()}'


def verificar_clave(clave, almacenada):
    if not isinstance(almacenada, str):
        return False
    if almacenada.startswith(PREFIJOS_BCRYPT):
        try:
            datos = clave.encode('utf-8')
            if len(datos) > 72:
                return False
            return bcrypt.checkpw(datos, almacenada.encode('ascii'))
        except (ValueError, TypeError):
            return False
    if almacenada.startswith('pbkdf2_sha256$'):
        try:
            _, n, salt, digest = almacenada.split('$')
            n = int(n)
            if not 1 <= n <= 2000000:
                return False
            calculado = hashlib.pbkdf2_hmac('sha256', clave.encode('utf-8'), bytes.fromhex(salt), n)
            return hmac.compare_digest(calculado, bytes.fromhex(digest))
        except (ValueError, TypeError):
            return False
    # Solo compatibilidad con las claves en texto plano del SQL original.
    return hmac.compare_digest(clave.encode('utf-8'), almacenada.encode('utf-8'))


@contextmanager
def sesion():
    import mysql.connector
    config = json.loads((BASE / 'config_mysql.json').read_text(encoding='utf-8'))
    con = mysql.connector.connect(**config, connection_timeout=5, charset='utf8mb4')
    cur = None
    try:
        cur = con.cursor(dictionary=True, buffered=True)
        yield cur
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        if cur is not None:
            cur.close()
        con.close()


def comprobar_instalacion():
    with sesion() as c:
        for consulta in (
            'SELECT id, foto_perfil, activo FROM semillasf_usuarios LIMIT 0',
            'SELECT id_comunidad, tipo_dano, validacion, revisada_por, fecha_revision, ediciones, latitud, longitud, nivel_zona, area_ha, nota_tecnica, es_simulada FROM semillasf_denuncias LIMIT 0',
            'SELECT id, nombre, municipio, tipo FROM semillasf_comunidades LIMIT 0',
            'SELECT id, mapa, x, y, nivel, id_usuario FROM semillasf_marcadores LIMIT 0',
            'SELECT id, nombre_original, contenido FROM semillasf_evidencia LIMIT 0',
            'SELECT id_evidencia, id_denuncia FROM semillasf_evi_den LIMIT 0',
            'SELECT id,estado FROM semillasf_solicitudes_edicion LIMIT 0',
            'SELECT id,datos_anteriores FROM semillasf_historial_edicion LIMIT 0',
        ):
            c.execute(consulta)
        c.execute('SELECT id, nombre FROM semillasf_roles WHERE id IN (1,2,3)')
        roles = {r['id']: r['nombre'].casefold() for r in c.fetchall()}
        if roles != {1: 'administrador', 2: 'denunciante', 3: 'técnico ambiental'}:
            raise ValueError('Los tres roles originales no coinciden.')


def autenticar(email, clave, rol=None):
    with sesion() as c:
        c.execute('SELECT id, id_rol, nombre, apellido, email, PASSWORD AS clave FROM semillasf_usuarios WHERE email=%s AND activo=TRUE FOR UPDATE', (email,))
        r = c.fetchone()
        if not r or not verificar_clave(clave, r['clave']):
            return None
        actual = ROLES.get(r['id_rol'])
        if actual is None or (rol and rol != actual):
            raise PermissionError('Esta cuenta no tiene permiso para ingresar con ese rol.')
        if not r['clave'].startswith(PREFIJOS_BCRYPT):
            # Las claves antiguas largas conservan PBKDF2 hasta que se cambien.
            if len(clave.encode('utf-8')) <= 72:
                nuevo_hash = hash_clave(clave)
            elif not r['clave'].startswith('pbkdf2_sha256$'):
                nuevo_hash = _hash_pbkdf2_legado(clave)
            else:
                nuevo_hash = None
            if nuevo_hash is not None:
                c.execute('UPDATE semillasf_usuarios SET PASSWORD=%s WHERE id=%s', (nuevo_hash, r['id']))
        del r['clave']
        r['rol'] = actual
        return r


def exigir_rol(c, uid, rol):
    c.execute('SELECT id_rol FROM semillasf_usuarios WHERE id=%s AND activo=TRUE FOR UPDATE', (uid,))
    r = c.fetchone()
    permitidos = (rol,) if isinstance(rol, str) else rol
    if not r or ROLES.get(r['id_rol']) not in permitidos:
        raise PermissionError('La cuenta no tiene permiso para esta operación.')


def registrar(nombre, apellido, email, clave, rol, autorizacion=None):
    if rol not in ROLES.values():
        raise ValueError('Rol inválido.')
    with sesion() as c:
        if rol in REVISORES:
            if not autorizacion:
                raise PermissionError('Se requiere autorización de una cuenta habilitada para ese rol.')
            correo, password = autorizacion
            c.execute('SELECT id_rol, PASSWORD AS clave FROM semillasf_usuarios WHERE email=%s AND activo=TRUE FOR UPDATE', (correo,))
            r = c.fetchone()
            if not r or r['id_rol'] not in ((1,) if rol == 'administrador' else (1,3)) or not verificar_clave(password, r['clave']):
                raise PermissionError('Autorización incorrecta o sin permisos para ese rol.')
        c.execute('SELECT id FROM semillasf_usuarios WHERE email=%s', (email,))
        if c.fetchone():
            raise ValueError('Ese correo ya está registrado.')
        c.execute('INSERT INTO semillasf_usuarios (id_rol,nombre,apellido,email,PASSWORD) VALUES (%s,%s,%s,%s,%s)', (next(k for k,v in ROLES.items() if v == rol), nombre, apellido, email, hash_clave(clave)))
        return c.lastrowid


def cargar(uid, rol):
    with sesion() as c:
        exigir_rol(c, uid, rol)
        c.execute('SELECT id,nombre,municipio,tipo FROM semillasf_comunidades ORDER BY nombre')
        comunidades = c.fetchall()
        consulta = '''SELECT d.id,d.fecha,COALESCE(co.nombre,'Sin comunidad') AS comunidad,
           COALESCE(d.tipo_dano,'Sin especificar') AS tipo,d.descripcion,
           COALESCE(d.validacion,d.estado,'Pendiente') AS estado,u.email AS usuario,
           d.ediciones,d.latitud,d.longitud,d.nivel_zona,d.area_ha,d.nota_tecnica,d.es_simulada,co.municipio,
           (SELECT s.estado FROM semillasf_solicitudes_edicion s WHERE s.id_denuncia=d.id ORDER BY s.id DESC LIMIT 1) AS solicitud
           FROM semillasf_denuncias d JOIN semillasf_usuarios u ON u.id=d.id_usuario
           LEFT JOIN semillasf_comunidades co ON co.id=d.id_comunidad'''
        filtro = '' if rol in REVISORES else ' WHERE d.id_usuario=%s'
        params = () if rol in REVISORES else (uid,)
        c.execute(consulta + filtro + ' ORDER BY d.id', params)
        denuncias = c.fetchall()
        por_id = {d['id']: d for d in denuncias}
        for d in denuncias:
            d['fecha'] = d['fecha'].isoformat()
            d['usuario'] = d['usuario'].casefold()
            d['evidencias'] = []
        c.execute('''SELECT ed.id_denuncia,e.id,e.archivo,COALESCE(e.nombre_original,e.archivo) AS nombre,
                     e.tipo_archivo AS tipo,ed.descripcion FROM semillasf_evi_den ed
                     JOIN semillasf_evidencia e ON e.id=ed.id_evidencia
                     JOIN semillasf_denuncias d ON d.id=ed.id_denuncia''' + filtro, params)
        for e in c.fetchall():
            if e['id_denuncia'] in por_id:
                por_id[e['id_denuncia']]['evidencias'].append(e)
        c.execute('SELECT id,mapa,x,y,nivel,descripcion,fecha FROM semillasf_marcadores ORDER BY id')
        marcas = c.fetchall()
        # Los usuarios ven sus ubicaciones exactas y las marcas oficiales, no las de otros denunciantes.
        for d in denuncias:
            if d['latitud'] is not None and d['longitud'] is not None:
                marcas.append(dict(id='d:'+str(d['id']), mapa='Geografico', x=d['longitud'], y=d['latitud'], nivel=d['nivel_zona'] or 'Ubicación sin clasificar', descripcion=f"Denuncia #{d['id']} | {d['comunidad']} | {d['tipo']}" + (' (dato de prueba)' if d['es_simulada'] else ''), fecha=d['fecha'], denuncia_id=d['id']))
        return comunidades, denuncias, marcas


def nueva_comunidad(uid,nombre,municipio,tipo):
    with sesion() as c:
        exigir_rol(c,uid,REVISORES)
        c.execute('INSERT INTO semillasf_comunidades (nombre,municipio,tipo) VALUES (%s,%s,%s)', (nombre,municipio,tipo))
        return c.lastrowid


def nueva_denuncia(uid,fecha,comunidad,municipio,tipo,descripcion,evidencias):
    with sesion() as c:
        exigir_rol(c,uid,DENUNCIANTES)
        c.execute('SELECT id FROM semillasf_comunidades WHERE nombre=%s AND municipio=%s', (comunidad,municipio))
        co = c.fetchone()
        if not co:
            raise ValueError('La comunidad ya no está disponible.')
        c.execute('INSERT INTO semillasf_denuncias (id_usuario,fecha,descripcion,estado,id_comunidad,tipo_dano) VALUES (%s,%s,%s,%s,%s,%s)', (uid,fecha,descripcion,'Pendiente',co['id'],tipo))
        did = c.lastrowid
        for e in evidencias:
            p = Path(e['origen'])
            if p.stat().st_size > MAX_ARCHIVO:
                raise ValueError(f'{p.name} supera el límite de 8 MB por archivo.')
            with p.open('rb') as f:
                contenido = f.read(MAX_ARCHIVO+1)
            if len(contenido) > MAX_ARCHIVO:
                raise ValueError(f'{p.name} supera el límite de 8 MB por archivo.')
            nombre = p.name[:255]
            c.execute('INSERT INTO semillasf_evidencia (archivo,tipo_archivo,nombre_original,contenido) VALUES (%s,%s,%s,%s)', (nombre,e['tipo'],nombre,contenido))
            eid = c.lastrowid
            c.execute('INSERT INTO semillasf_evi_den (id_evidencia,id_denuncia,descripcion) VALUES (%s,%s,%s)', (eid,did,e['descripcion']))
        return did


def revisar(uid,did,estado):
    if estado not in ('Validada','Rechazada'):
        raise ValueError('Validación inválida.')
    with sesion() as c:
        exigir_rol(c,uid,REVISORES)
        c.execute('''UPDATE semillasf_denuncias SET validacion=%s,estado=%s,revisada_por=%s,fecha_revision=NOW()
                     WHERE id=%s AND id_usuario<>%s AND validacion IS NULL AND estado IN ('Pendiente','En proceso')''', (estado,'En proceso' if estado=='Validada' else 'Rechazada',uid,did,uid))
        if c.rowcount != 1:
            raise ValueError('No puedes revisar tu propia denuncia, o la denuncia ya fue revisada o no está disponible.')


def guardar_marcador(uid,mid,mapa,x,y,nivel,descripcion):
    if mapa == 'Geografico':
        valido = -180 <= x <= 180 and -85.05112878 <= y <= 85.05112878
    else:
        valido = mapa in ('Guanay','Chulumani','Vista general') and 0 <= x <= 1 and 0 <= y <= 1
    if not valido:
        raise ValueError('Posición inválida.')
    if nivel not in ('Zona con avistamientos','Zona medianamente afectada','Zona completamente afectada'):
        raise ValueError('Nivel inválido.')
    with sesion() as c:
        exigir_rol(c,uid,'administrador')
        params = (mapa,x,y,nivel,descripcion,uid,date.today())
        if mid is None:
            c.execute('INSERT INTO semillasf_marcadores (mapa,x,y,nivel,descripcion,id_usuario,fecha) VALUES (%s,%s,%s,%s,%s,%s,%s)',params)
            return c.lastrowid
        c.execute('SELECT id,mapa FROM semillasf_marcadores WHERE id=%s FOR UPDATE',(mid,))
        anterior = c.fetchone()
        if not anterior or anterior['mapa'] != mapa:
            raise ValueError('El marcador ya no existe.')
        c.execute('UPDATE semillasf_marcadores SET mapa=%s,x=%s,y=%s,nivel=%s,descripcion=%s,id_usuario=%s,fecha=%s WHERE id=%s',params+(mid,))
        return mid


def borrar_marcador(uid,mid):
    with sesion() as c:
        exigir_rol(c,uid,'administrador')
        c.execute('DELETE FROM semillasf_marcadores WHERE id=%s',(mid,))


def leer_evidencia(uid,rol,eid,did):
    with sesion() as c:
        exigir_rol(c,uid,rol)
        sql = '''SELECT e.contenido FROM semillasf_evidencia e JOIN semillasf_evi_den ed ON ed.id_evidencia=e.id
                 JOIN semillasf_denuncias d ON d.id=ed.id_denuncia WHERE e.id=%s AND d.id=%s'''
        params = (eid,did)
        if rol not in REVISORES:
            sql += ' AND d.id_usuario=%s'
            params += (uid,)
        c.execute(sql,params)
        r = c.fetchone()
        return r['contenido'] if r else None


def foto(uid,rol):
    with sesion() as c:
        exigir_rol(c,uid,rol)
        c.execute('SELECT foto_perfil FROM semillasf_usuarios WHERE id=%s',(uid,))
        return c.fetchone()['foto_perfil']


def guardar_foto(uid,rol,contenido):
    with sesion() as c:
        exigir_rol(c,uid,rol)
        c.execute('UPDATE semillasf_usuarios SET foto_perfil=%s WHERE id=%s',(contenido,uid))


def cambiar_clave(uid,rol,actual,nueva):
    with sesion() as c:
        exigir_rol(c,uid,rol)
        c.execute('SELECT PASSWORD AS clave FROM semillasf_usuarios WHERE id=%s FOR UPDATE',(uid,))
        if not verificar_clave(actual,c.fetchone()['clave']):
            raise ValueError('La contraseña actual no es correcta.')
        c.execute('UPDATE semillasf_usuarios SET PASSWORD=%s WHERE id=%s',(hash_clave(nueva),uid))

# SIP 2 — autorización y edición transaccional.
def _denuncia_bloqueada(c, did, uid=None):
    c.execute('SELECT * FROM semillasf_denuncias WHERE id=%s FOR UPDATE', (did,))
    d = c.fetchone()
    if not d or (uid is not None and d['id_usuario'] != uid):
        raise PermissionError('La denuncia no existe o no pertenece a tu cuenta.')
    return d


def _consumir_edicion(c, d, uid):
    if d['ediciones'] >= 1:
        c.execute("SELECT id FROM semillasf_solicitudes_edicion WHERE id_denuncia=%s AND id_usuario=%s AND estado='Aprobada' ORDER BY id LIMIT 1 FOR UPDATE", (d['id'],uid))
        permiso = c.fetchone()
        if not permiso:
            raise PermissionError('Ya utilizaste tu edición libre. Solicita autorización al administrador.')
        c.execute("UPDATE semillasf_solicitudes_edicion SET estado='Utilizada' WHERE id=%s", (permiso['id'],))
    campos = ('fecha','descripcion','id_comunidad','tipo_dano','estado','validacion','revisada_por','fecha_revision','latitud','longitud','nivel_zona','area_ha','nota_tecnica','ediciones')
    anterior = json.dumps({k:d[k] for k in campos},ensure_ascii=False,default=str)
    c.execute('INSERT INTO semillasf_historial_edicion (id_denuncia,id_usuario,datos_anteriores) VALUES (%s,%s,%s)', (d['id'],uid,anterior))
    c.execute("UPDATE semillasf_denuncias SET ediciones=ediciones+1,estado='Pendiente',validacion=NULL,revisada_por=NULL,fecha_revision=NULL,nivel_zona=NULL,area_ha=NULL,nota_tecnica=NULL WHERE id=%s", (d['id'],))


def editar_denuncia(uid,did,fecha,comunidad,municipio,tipo,descripcion):
    if date.fromisoformat(fecha)>date.today() or not descripcion.strip() or not tipo.strip():
        raise ValueError('Comprueba la fecha, el tipo y la descripción.')
    with sesion() as c:
        exigir_rol(c,uid,'usuario')
        d=_denuncia_bloqueada(c,did,uid)
        c.execute('SELECT id FROM semillasf_comunidades WHERE nombre=%s AND municipio=%s',(comunidad,municipio))
        co=c.fetchone()
        if not co: raise ValueError('Selecciona una comunidad válida.')
        if (str(d['fecha']),d['id_comunidad'],d['tipo_dano'],d['descripcion']) == (fecha,co['id'],tipo,descripcion):
            raise ValueError('No hay cambios que guardar.')
        _consumir_edicion(c,d,uid)
        # Un cambio de comunidad invalida la ubicación anterior.
        if d['id_comunidad'] != co['id']:
            c.execute('UPDATE semillasf_denuncias SET latitud=NULL,longitud=NULL WHERE id=%s',(did,))
        c.execute('UPDATE semillasf_denuncias SET fecha=%s,id_comunidad=%s,tipo_dano=%s,descripcion=%s WHERE id=%s',(fecha,co['id'],tipo,descripcion,did))


def ubicar_denuncia(uid,did,lat,lon):
    if not (-85.05112878 <= lat <= 85.05112878 and -180 <= lon <= 180):
        raise ValueError('Coordenadas inválidas.')
    with sesion() as c:
        exigir_rol(c,uid,'usuario')
        d=_denuncia_bloqueada(c,did,uid)
        if d['latitud']==lat and d['longitud']==lon: return
        if d['latitud'] is not None or d['validacion'] is not None or d['nivel_zona'] is not None:
            _consumir_edicion(c,d,uid)
        c.execute('UPDATE semillasf_denuncias SET latitud=%s,longitud=%s WHERE id=%s',(lat,lon,did))


def clasificar_zona(uid,did,nivel,area):
    from decimal import Decimal
    if nivel not in NIVELES_ZONA: raise ValueError('Nivel inválido.')
    if area is not None:
        area=Decimal(str(area))
        if not area.is_finite() or area<0 or area>=100000000: raise ValueError('Área inválida.')
    with sesion() as c:
        exigir_rol(c,uid,'administrador')
        d=_denuncia_bloqueada(c,did)
        if d['latitud'] is None: raise ValueError('La denuncia no tiene ubicación.')
        c.execute('UPDATE semillasf_denuncias SET nivel_zona=%s,area_ha=%s WHERE id=%s',(nivel,area,did))


def solicitar_edicion(uid,did,motivo):
    if not motivo.strip(): raise ValueError('Indica el motivo de la solicitud.')
    with sesion() as c:
        exigir_rol(c,uid,'usuario')
        d=_denuncia_bloqueada(c,did,uid)
        if not d['ediciones']: raise ValueError('Todavía dispones de una edición libre.')
        c.execute("SELECT id FROM semillasf_solicitudes_edicion WHERE id_denuncia=%s AND estado IN ('Pendiente','Aprobada') LIMIT 1 FOR UPDATE",(did,))
        if c.fetchone(): raise ValueError('Ya existe una solicitud pendiente o un permiso disponible.')
        c.execute('INSERT INTO semillasf_solicitudes_edicion (id_denuncia,id_usuario,motivo) VALUES (%s,%s,%s)',(did,uid,motivo))


def solicitudes(uid):
    with sesion() as c:
        exigir_rol(c,uid,'administrador')
        c.execute('''SELECT s.id,s.id_denuncia,u.email,s.motivo,s.estado,s.fecha FROM semillasf_solicitudes_edicion s JOIN semillasf_usuarios u ON u.id=s.id_usuario ORDER BY s.id DESC''')
        return c.fetchall()


def resolver_solicitud(uid,sid,estado):
    if estado not in ('Aprobada','Rechazada'): raise ValueError('Estado inválido.')
    with sesion() as c:
        exigir_rol(c,uid,'administrador')
        c.execute('SELECT id_denuncia FROM semillasf_solicitudes_edicion WHERE id=%s',(sid,))
        s=c.fetchone()
        if not s: raise ValueError('Solicitud inexistente.')
        _denuncia_bloqueada(c,s['id_denuncia'])
        c.execute("UPDATE semillasf_solicitudes_edicion SET estado=%s,revisada_por=%s,fecha_revision=NOW() WHERE id=%s AND estado='Pendiente'",(estado,uid,sid))
        if c.rowcount!=1: raise ValueError('La solicitud ya fue revisada.')


def listar_usuarios(uid):
    with sesion() as c:
        exigir_rol(c,uid,'administrador')
        c.execute('SELECT id,nombre,apellido,email,id_rol,activo FROM semillasf_usuarios ORDER BY id')
        return c.fetchall()


def modificar_usuario(uid,objetivo,nombre,apellido,email,rol):
    if rol not in ROLES or not nombre.strip() or not apellido.strip() or '@' not in email or any(ch.isspace() for ch in email) or len(email)>150 or len(nombre)>100 or len(apellido)>100:
        raise ValueError('Datos de cuenta inválidos.')
    if uid==objetivo and rol!=1: raise PermissionError('No puedes quitar tu propio rol administrativo.')
    with sesion() as c:
        exigir_rol(c,uid,'administrador')
        c.execute('UPDATE semillasf_usuarios SET nombre=%s,apellido=%s,email=%s,id_rol=%s WHERE id=%s',(nombre,apellido,email.casefold(),rol,objetivo))


def estado_usuario(uid,objetivo,activo):
    if uid==objetivo: raise PermissionError('No puedes eliminar o desactivar tu propia cuenta.')
    with sesion() as c:
        exigir_rol(c,uid,'administrador')
        c.execute('UPDATE semillasf_usuarios SET activo=%s WHERE id=%s',(bool(activo),objetivo))


def diagnostico(uid):
    with sesion() as c:
        exigir_rol(c,uid,'administrador')
        c.execute('SELECT VERSION() AS version,DATABASE() AS base')
        info=c.fetchone()
    comprobar_instalacion()
    return info


def datos_estadisticos(uid,incluir_simuladas=False):
    # Solo agregados, sin nombres ni descripciones. La interfaz no altera los datos.
    with sesion() as c:
        exigir_rol(c,uid,tuple(ROLES.values()))
        c.execute('''SELECT COALESCE(co.municipio,'Sin municipio') AS municipio,
          COALESCE(co.nombre,'Sin comunidad') AS comunidad,
          COALESCE(d.tipo_dano,'Sin especificar') AS tipo,
          COALESCE(d.validacion,d.estado,'Pendiente') AS estado,
          DATE_FORMAT(d.fecha,'%Y-%m') AS mes, d.es_simulada,
          COUNT(*) AS cantidad, COUNT(d.area_ha) AS con_area, SUM(d.area_ha) AS area
          FROM semillasf_denuncias d LEFT JOIN semillasf_comunidades co ON co.id=d.id_comunidad
          WHERE (%s OR COALESCE(d.es_simulada,FALSE)=FALSE)
          GROUP BY municipio,comunidad,tipo,estado,mes,d.es_simulada''',(bool(incluir_simuladas),))
        return c.fetchall()


def guardar_nota_tecnica(uid,did,nota):
    if not nota.strip() or len(nota)>4000: raise ValueError('Escribe una observación de hasta 4.000 caracteres.')
    with sesion() as c:
        exigir_rol(c,uid,REVISORES)
        d=_denuncia_bloqueada(c,did)
        if d['latitud'] is None: raise ValueError('La denuncia no tiene ubicación.')
        c.execute('UPDATE semillasf_denuncias SET nota_tecnica=%s WHERE id=%s',(nota.strip(),did))

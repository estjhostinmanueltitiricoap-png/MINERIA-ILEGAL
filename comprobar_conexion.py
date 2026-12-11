import base_datos as db

if __name__ == '__main__':
    try:
        db.comprobar_instalacion()
        with db.sesion() as c:
            c.execute('SELECT VERSION() AS version, DATABASE() AS base')
            info = c.fetchone()
            print('Conexión correcta:', info['base'], '| Servidor:', info['version'])
        print('Tablas y roles verificados. Ya puedes abrir Alerta Río.')
    except Exception as exc:
        print('ERROR:', exc)
        print('Comprueba que MySQL de XAMPP está iniciado, que existe semillasf y que importaste actualizar_semillasf.sql.')
        raise SystemExit(1)

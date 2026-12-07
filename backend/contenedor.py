"""Armado de la aplicación: crea los DAO y los inyecta en los servicios.

Es el único lugar que conoce las clases concretas; los servicios reciben
sus dependencias por constructor.
"""
import dao
from services.auth import AuthService
from services.catalogo import CatalogoService
from services.devoluciones import DevolucionService
from services.ejemplares import EjemplarService
from services.multas import MultaService
from services.notificaciones import NotificacionService
from services.prestamos import PrestamoService
from services.remitos import RemitoService
from services.reportes import ReporteService
from services.reservas import ReservaService
from services.sedes import SedeService
from services.socios import SocioService
from services.usuarios import UsuarioService
from services.vencimientos import VencimientoService


class Contenedor:
    def __init__(self, db_path):
        self.db_path = db_path
        d = {nombre: getattr(dao, nombre)(db_path) for nombre in dao.__all__}
        self.daos = d

        self.notificaciones = NotificacionService(d['NotificacionDAO'])
        self.auth = AuthService(d['UsuarioDAO'])
        self.usuarios = UsuarioService(db_path, d['EmpleadoDAO'], d['UsuarioDAO'], d['SedeDAO'])
        self.sedes = SedeService(db_path, d['SedeDAO'], d['HorarioSedeDAO'], d['PrestamoDAO'], d['RemitoDAO'],
                                 d['EjemplarDAO'], d['ReservaDAO'])
        self.socios = SocioService(db_path, d['SocioDAO'], d['InhabilitacionSocioDAO'], d['SedeDAO'],
                                   d['PrestamoDAO'])
        self.catalogo = CatalogoService(db_path, d['EditorialDAO'], d['CategoriaDAO'], d['AutorDAO'],
                                        d['LibroDAO'])
        self.ejemplares = EjemplarService(db_path, d['EjemplarDAO'], d['HistorialEstadoEjemplarDAO'],
                                          d['LibroDAO'], d['SedeDAO'])
        self.reservas = ReservaService(db_path, d['ReservaDAO'], d['SocioDAO'], d['InhabilitacionSocioDAO'],
                                       d['SedeDAO'], d['LibroDAO'], d['EjemplarDAO'], self.ejemplares,
                                       self.notificaciones)
        # Dependencia circular resuelta después de crear ambos servicios.
        self.ejemplares.reservas = self.reservas
        self.prestamos = PrestamoService(db_path, d['PrestamoDAO'], d['EjemplarDAO'], d['ReservaDAO'],
                                         d['SocioDAO'], d['InhabilitacionSocioDAO'], d['SedeDAO'],
                                         d['DevolucionDAO'], d['MultaDAO'], self.ejemplares, self.notificaciones)
        self.remitos = RemitoService(db_path, d['RemitoDAO'], d['DetalleRemitoDAO'],
                                     d['HistorialEstadoRemitoDAO'], d['PrestamoDAO'], d['EjemplarDAO'],
                                     d['SedeDAO'], self.ejemplares, self.notificaciones)
        self.devoluciones = DevolucionService(db_path, d['PrestamoDAO'], d['DevolucionDAO'], d['MultaDAO'],
                                              d['EjemplarDAO'], d['SedeDAO'], self.socios, self.ejemplares,
                                              self.notificaciones)
        self.multas = MultaService(d['MultaDAO'])
        self.vencimientos = VencimientoService(db_path, d['PrestamoDAO'], d['NotificacionDAO'], d['SocioDAO'],
                                               self.reservas, self.notificaciones, self.prestamos)
        self.reportes = ReporteService(d['PrestamoDAO'], d['MultaDAO'], d['RemitoDAO'], d['DetalleRemitoDAO'])

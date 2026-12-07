"""Capa de acceso a datos: un DAO por tabla (DAO_parte_2 §13.10)."""
from dao.catalogo import AutorDAO, CategoriaDAO, EditorialDAO, LibroDAO
from dao.devoluciones import DevolucionDAO, MultaDAO
from dao.ejemplares import EjemplarDAO, HistorialEstadoEjemplarDAO
from dao.notificaciones import NotificacionDAO
from dao.personal import EmpleadoDAO, UsuarioDAO
from dao.prestamos import PrestamoDAO
from dao.remitos import DetalleRemitoDAO, HistorialEstadoRemitoDAO, RemitoDAO
from dao.reservas import ReservaDAO
from dao.sedes import HorarioSedeDAO, SedeDAO
from dao.socios import InhabilitacionSocioDAO, SocioDAO

__all__ = [
    'AutorDAO', 'CategoriaDAO', 'DetalleRemitoDAO', 'DevolucionDAO', 'EditorialDAO', 'EjemplarDAO',
    'EmpleadoDAO', 'HistorialEstadoEjemplarDAO', 'HistorialEstadoRemitoDAO', 'HorarioSedeDAO',
    'InhabilitacionSocioDAO', 'LibroDAO', 'MultaDAO', 'NotificacionDAO', 'PrestamoDAO', 'RemitoDAO',
    'ReservaDAO', 'SedeDAO', 'SocioDAO', 'UsuarioDAO',
]

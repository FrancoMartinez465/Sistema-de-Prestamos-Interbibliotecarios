"""Entidades del dominio con comportamiento propio.

Las entidades sin comportamiento (sedes, socios, libros...) viajan como
diccionarios, igual que las filas que devuelve el DAO del material
(DAO_parte_2 §13.10, sqlite3.Row). Se modelan como clases solo las que
participan de un patrón: Remito (State), Prestamo y Reserva (Observer).
"""

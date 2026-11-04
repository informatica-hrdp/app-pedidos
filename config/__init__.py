"""Compatibilidad de PyMySQL con el backend MySQL de Django."""

import pymysql

pymysql.install_as_MySQLdb()

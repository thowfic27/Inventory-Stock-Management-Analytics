"""
Database settings for the project.

Change the values below to match your own MySQL installation.
The values filled in here work with the MySQL server on this computer.
"""

from mysql.connector import connect

DB_HOST = "localhost"
DB_PORT = 3306          # this server uses 3307; a default MySQL uses 3306
DB_USER = "root"
DB_PASSWORD = ""
DB_NAME = "inventory_analytics_db"


def get_connection(database=True):
    """Open and return a new MySQL connection."""
    settings = {
        "host": DB_HOST,
        "port": DB_PORT,
        "user": DB_USER,
        "password": DB_PASSWORD,
    }
    if database:
        settings["database"] = DB_NAME
    return connect(**settings)

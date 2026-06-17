"""
main.py
Punto de entrada del Sistema de Punto de Venta.
Ejecutar con:  python main.py
"""

import database as db
import login_flow

if __name__ == "__main__":
    db.init_db()
    login_flow.start()

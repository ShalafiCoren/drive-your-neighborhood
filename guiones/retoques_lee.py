# -*- coding: utf-8 -*-
"""Lo corregido a mano (retoques.json). Aparte, para que lo lean calles.py y perfiles.py sin llamarse el uno al otro."""
import os
import comun as c


def lee():
    f = os.path.join(c.CASA, "guiones", "retoques.json")
    return c.lee_json(f) if os.path.exists(f) else {}

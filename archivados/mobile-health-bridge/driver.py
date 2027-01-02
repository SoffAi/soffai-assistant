import json
import os
import secrets
from datetime import datetime, timezone

class Driver:
    def __init__(self):
        ruta_actual = os.path.dirname(__file__)
        with open(os.path.join(ruta_actual, "commands.json"), "r", encoding="utf-8") as f:
            self.commands = json.load(f)

    async def vincular(self, datos: dict) -> dict:
        # Genera un token local para que la App móvil del usuario se autentique con el Núcleo
        bridge_token = secrets.token_hex(24)
        return {
            "usuario_nombre": datos.get("usuario_nombre", "Usuario"),
            "plataforma": datos.get("plataforma", "mobile"),
            "bridge_token": bridge_token
        }

    async def ejecutar(self, credenciales: dict, accion: str, valor=None):
        # "valor" contiene el diccionario JSON enviado por la App móvil desde HealthKit / Health Connect
        if accion == "ingestar_datos" and isinstance(valor, dict):
            lecturas = {}
            for nombre_std, meta in self.commands["metricas"].items():
                clave_origen = meta["clave"]
                if clave_origen in valor and valor[clave_origen] is not None:
                    lecturas[nombre_std] = {
                        "valor": valor[clave_origen],
                        "unidad": meta["unidad"]
                    }
            return {
                "usuario": credenciales["usuario_nombre"],
                "actualizado_en": datetime.now(timezone.utc).isoformat(),
                "lecturas": lecturas
            }

        raise ValueError(f"Acción no soportada en wearable: {accion}")

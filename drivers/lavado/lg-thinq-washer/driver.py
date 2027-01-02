import json
import os


def _comandos() -> dict:
    with open(os.path.join(os.path.dirname(__file__), "commands.json"), "r", encoding="utf-8") as f:
        return json.load(f)
import uuid

import aiohttp
from thinqconnect import ThinQApi

TIPOS = ("DEVICE_WASHER", "DEVICE_WASHCOMBO_MAIN", "DEVICE_WASHCOMBO_MINI", "DEVICE_WASHTOWER_WASHER")


class Driver:
    def __init__(self):
        self.commands = _comandos()

    def _api(self, session, cred: dict) -> ThinQApi:
        return ThinQApi(session, cred["access_token"], cred.get("pais", "CL"), cred["client_id"])

    def _sesion(self):
        return aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=15))

    async def vincular(self, datos: dict) -> dict:
        cred = {"access_token": datos["access_token"].strip(), "pais": datos.get("pais", "CL"),
                "client_id": f"soffai-{uuid.uuid4()}"}
        async with self._sesion() as s:
            lista = await self._api(s, cred).async_get_device_list() or []
        equipos = [e for e in lista if e.get("deviceInfo", {}).get("deviceType") in TIPOS]
        elegido = datos.get("device_id")
        if not elegido and len(equipos) == 1:
            elegido = equipos[0]["deviceId"]
        if elegido not in [e["deviceId"] for e in equipos]:
            for e in equipos:
                print(f"{e['deviceInfo'].get('alias')}: {e['deviceId']}")
            raise ValueError("Hay varios equipos LG de este tipo o ninguno. Mira la terminal.")
        cred["device_id"] = elegido
        return cred

    async def ejecutar(self, credenciales: dict, accion: str, valor=None):
        async with self._sesion() as s:
            api = self._api(s, credenciales)
            estado = await api.async_get_device_status(credenciales["device_id"])
            lista = estado if isinstance(estado, list) else [estado]
            if accion == "consultar_estado":
                timer = lista[0].get("timer", {})
                return {"estado": lista[0].get("runState", {}).get("currentState"),
                        "horas_restantes": timer.get("remainHour"),
                        "minutos_restantes": timer.get("remainMinute")}
            orden = {"operation": {"washerOperationMode": self.commands["acciones"][accion]}}
            if "location" in lista[0]:
                orden["location"] = lista[0]["location"]
            await api.async_post_device_control(credenciales["device_id"], orden)

import asyncio
import time
import json
import os


def _comandos() -> dict:
    with open(os.path.join(os.path.dirname(__file__), "commands.json"), "r", encoding="utf-8") as f:
        return json.load(f)

import aiohttp

CAPACIDAD = "airConditionerMode"


API = "https://api.smartthings.com/v1"
TOKEN = "https://api.smartthings.com/oauth/token"


class Driver:
    def __init__(self):
        self.commands = _comandos()
        self.turno = asyncio.Lock()
        self.tokens = {}  # client_id -> tokens más nuevos

    async def _renovar(self, session, cred: dict):
        """Los tokens duran 24 h y cada refresh_token sirve una sola vez.
        Se actualiza `cred` para que SoffAi guarde los nuevos."""
        async with self.turno:
            nuevo = self.tokens.get(cred["client_id"])
            if nuevo and nuevo["expira"] > cred.get("expira", 0):
                cred.update(nuevo)
            if cred.get("access_token") and cred.get("expira", 0) > time.time() + 60:
                return
            datos = {"grant_type": "refresh_token", "client_id": cred["client_id"],
                     "refresh_token": cred["refresh_token"]}
            auth = aiohttp.BasicAuth(cred["client_id"], cred["client_secret"])
            async with session.post(TOKEN, data=datos, auth=auth) as r:
                if r.status != 200:
                    raise ConnectionError(f"SmartThings no renovó el token ({r.status}). "
                                          "Vuelve a autorizar y añade el equipo otra vez.")
                t = await r.json(content_type=None)
            nuevo = {"access_token": t["access_token"], "refresh_token": t["refresh_token"],
                     "expira": time.time() + int(t.get("expires_in", 86399))}
            cred.update(nuevo)
            self.tokens[cred["client_id"]] = nuevo

    async def _pedir(self, session, cred: dict, metodo: str, ruta: str, **datos):
        await self._renovar(session, cred)
        cabeceras = {"Authorization": f"Bearer {cred['access_token']}"}
        async with session.request(metodo, API + ruta, headers=cabeceras, **datos) as r:
            if r.status >= 300:
                raise ConnectionError(f"SmartThings {r.status}: {(await r.text())[:200]}")
            return await r.json(content_type=None)

    def _sesion(self):
        return aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=15))

    async def vincular(self, datos: dict) -> dict:
        cred = {k: datos[k].strip() for k in ("client_id", "client_secret", "refresh_token")}
        async with self._sesion() as s:
            lista = await self._pedir(s, cred, "GET", "/devices", params={"capability": CAPACIDAD})
        equipos = lista.get("items", [])
        elegido = datos.get("device_id")
        if not elegido and len(equipos) == 1:
            elegido = equipos[0]["deviceId"]
        if elegido not in [e["deviceId"] for e in equipos]:
            for e in equipos:
                print(f"{e.get('label') or e.get('name')}: {e['deviceId']}")
            print("Nuevo refresh_token (el anterior ya no sirve):", cred["refresh_token"])
            raise ValueError("Hay varios equipos o ninguno. Mira la lista en la terminal.")
        cred["device_id"] = elegido
        return cred

    async def _estado(self, s, cred: dict) -> dict:
        r = await self._pedir(s, cred, "GET", f"/devices/{cred['device_id']}/status")
        return r.get("components", {}).get("main", {})

    async def estado(self, credenciales: dict) -> bool | None:
        async with self._sesion() as s:
            valor = (await self._estado(s, credenciales)).get("switch", {}).get("switch", {}).get("value")
        return None if valor is None else valor == "on"

    async def _enviar(self, s, cred: dict, capacidad: str, comando: str, argumentos: list):
        orden = {"component": "main", "capability": capacidad, "command": comando, "arguments": argumentos}
        await self._pedir(s, cred, "POST", f"/devices/{cred['device_id']}/commands",
                          json={"commands": [orden]})

    async def ejecutar(self, credenciales: dict, accion: str, valor=None):
        rango = self.commands["rango_temperatura"]
        async with self._sesion() as s:
            if accion in ("fijar_temperatura", "subir_temperatura", "bajar_temperatura"):
                if accion == "fijar_temperatura":
                    temp = int(valor)
                else:
                    main = await self._estado(s, credenciales)
                    actual = int(main["thermostatCoolingSetpoint"]["coolingSetpoint"]["value"])
                    temp = actual + (rango["paso"] if accion == "subir_temperatura" else -rango["paso"])
                temp = max(rango["min"], min(rango["max"], temp))
                await self._enviar(s, credenciales, "thermostatCoolingSetpoint", "setCoolingSetpoint", [temp])
            else:
                c = self.commands["acciones"][accion]
                await self._enviar(s, credenciales, c["capability"], c["command"], c["arguments"])

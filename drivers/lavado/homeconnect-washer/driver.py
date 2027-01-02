import asyncio
import time
import json
import os


def _comandos() -> dict:
    with open(os.path.join(os.path.dirname(__file__), "commands.json"), "r", encoding="utf-8") as f:
        return json.load(f)

import aiohttp

API = "https://api.home-connect.com/api/homeappliances"
TOKEN = "https://api.home-connect.com/security/oauth/token"
MEDIA = "application/vnd.bsh.sdk.v1+json"


class Driver:
    def __init__(self):
        self.commands = _comandos()
        self.turno = asyncio.Lock()
        self.tokens = {}

    async def _renovar(self, session, cred: dict):
        async with self.turno:
            nuevo = self.tokens.get(cred["client_secret"])
            if nuevo and nuevo["expira"] > cred.get("expira", 0):
                cred.update(nuevo)
            if cred.get("access_token") and cred.get("expira", 0) > time.time() + 60:
                return
            datos = {"grant_type": "refresh_token", "refresh_token": cred["refresh_token"],
                     "client_secret": cred["client_secret"]}
            async with session.post(TOKEN, data=datos) as r:
                if r.status != 200:
                    raise ConnectionError(f"Home Connect no renovó el token ({r.status})")
                t = await r.json(content_type=None)
            nuevo = {"access_token": t["access_token"],
                     "refresh_token": t.get("refresh_token", cred["refresh_token"]),
                     "expira": time.time() + int(t.get("expires_in", 86400))}
            cred.update(nuevo)
            self.tokens[cred["client_secret"]] = nuevo

    async def _pedir(self, s, cred: dict, metodo: str, ruta: str = "", datos: dict | None = None):
        await self._renovar(s, cred)
        cabeceras = {"Authorization": f"Bearer {cred['access_token']}", "Accept": MEDIA}
        cuerpo = None
        if datos is not None:
            cabeceras["Content-Type"] = MEDIA
            cuerpo = json.dumps({"data": datos})
        async with s.request(metodo, API + ruta, headers=cabeceras, data=cuerpo) as r:
            if r.status >= 300:
                raise ConnectionError(f"Home Connect {r.status}: {(await r.text())[:200]}")
            if r.status == 204:
                return {}
            return (await r.json(content_type=None) or {}).get("data", {})

    def _sesion(self):
        return aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=15))

    async def vincular(self, datos: dict) -> dict:
        cred = {k: datos[k].strip() for k in ("client_secret", "refresh_token")}
        async with self._sesion() as s:
            lista = (await self._pedir(s, cred, "GET")).get("homeappliances", [])
        equipos = [e for e in lista if e.get("type") in ("Washer", "WasherDryer")]
        elegido = datos.get("ha_id")
        if not elegido and len(equipos) == 1:
            elegido = equipos[0]["haId"]
        if elegido not in [e["haId"] for e in equipos]:
            for e in equipos:
                print(f"{e.get('name')}: {e['haId']}")
            print("refresh_token vigente:", cred["refresh_token"])
            raise ValueError("Hay varias lavadoras o ninguna. Mira la terminal.")
        cred["ha_id"] = elegido
        return cred

    async def ejecutar(self, credenciales: dict, accion: str, valor=None):
        base = f"/{credenciales['ha_id']}"
        async with self._sesion() as s:
            async def pedir(metodo, ruta, datos=None):
                return await self._pedir(s, credenciales, metodo, base + ruta, datos)

            if accion == "consultar_estado":
                estados = (await pedir("GET", "/status")).get("status", [])
                return {e["key"].split(".")[-1]: str(e["value"]).split(".")[-1] for e in estados}
            if accion in ("encender", "apagar"):
                clave = "BSH.Common.Setting.PowerState"
                estado = "On" if accion == "encender" else "Off"
                await pedir("PUT", f"/settings/{clave}",
                            {"key": clave, "value": f"BSH.Common.EnumType.PowerState.{estado}"})
            elif accion == "iniciar":
                programa = await pedir("GET", "/programs/selected")
                await pedir("PUT", "/programs/active",
                            {"key": programa["key"], "options": programa.get("options", [])})
            elif accion == "detener":
                await pedir("DELETE", "/programs/active")
            elif accion == "pausar":
                clave = "BSH.Common.Command.PauseProgram"
                await pedir("PUT", f"/commands/{clave}", {"key": clave, "value": True})
            else:  # ciclos: se elige entre los que ofrece tu lavadora
                buscado = self.commands["programas"][accion]
                lista = (await pedir("GET", "/programs/available")).get("programs", [])
                clave = next((p["key"] for n in buscado for p in lista
                              if p["key"].split(".Program.")[-1].startswith(n)), None)
                if not clave:
                    raise ValueError("Tu lavadora no ofrece ese ciclo")
                await pedir("PUT", "/programs/selected", {"key": clave})

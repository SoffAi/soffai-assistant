import json
import os


def _comandos() -> dict:
    with open(os.path.join(os.path.dirname(__file__), "commands.json"), "r", encoding="utf-8") as f:
        return json.load(f)
import uuid

import aiohttp
from thinqconnect import ThinQApi
from thinqconnect.devices.air_conditioner import AirConditionerDevice
from thinqconnect.devices.const import Property

TIPOS = ("DEVICE_AIR_CONDITIONER",)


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

    async def _aire(self, s, cred: dict) -> AirConditionerDevice:
        api = self._api(s, cred)
        equipo = cred["device_id"]
        perfil = await api.async_get_device_profile(equipo)
        aire = AirConditionerDevice(api, equipo, "DEVICE_AIR_CONDITIONER", "", "", True, profile=perfil)
        aire.set_status(await api.async_get_device_status(equipo))
        return aire

    async def estado(self, credenciales: dict) -> bool | None:
        async with self._sesion() as s:
            valor = (await self._aire(s, credenciales)).get_status("air_con_operation_mode")
        return None if valor is None else valor != "POWER_OFF"

    async def ejecutar(self, credenciales: dict, accion: str, valor=None):
        rango = self.commands["rango_temperatura"]
        async with self._sesion() as s:
            aire = await self._aire(s, credenciales)
            if accion in ("fijar_temperatura", "subir_temperatura", "bajar_temperatura"):
                if accion == "fijar_temperatura":
                    temp = int(valor)
                else:
                    actual = int(aire.get_status("target_temperature_c"))
                    temp = actual + (rango["paso"] if accion == "subir_temperatura" else -rango["paso"])
                temp = max(rango["min"], min(rango["max"], temp))
                await aire.do_multi_attribute_command(
                    {Property.TARGET_TEMPERATURE_C: temp, Property.TEMPERATURE_UNIT: "C"})
                return
            c = self.commands["acciones"][accion]
            await getattr(aire, c["metodo"])(c["valor"])

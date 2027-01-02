"""Obtiene el refresh_token de Home Connect. Uso: uv run token_homeconnect.py"""
import json
import time
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

URL = "https://api.home-connect.com/security/oauth/"


def pedir(ruta: str, datos: dict) -> dict:
    with urlopen(Request(URL + ruta, urlencode(datos).encode()), timeout=20) as r:
        return json.load(r)


def main():
    client_id = input("Client ID: ").strip()
    secreto = input("Client secret: ").strip()
    codigo = pedir("device_authorization", {"client_id": client_id, "scope": "IdentifyAppliance Washer"})
    print("\nAbre:", codigo.get("verification_uri_complete") or codigo["verification_uri"])
    print("Código:", codigo["user_code"], "\nEsperando que autorices...")
    limite = time.time() + int(codigo.get("expires_in", 300))
    while time.time() < limite:
        time.sleep(int(codigo.get("interval", 5)))
        try:
            t = pedir("token", {"grant_type": "device_code", "device_code": codigo["device_code"],
                                "client_id": client_id, "client_secret": secreto})
        except HTTPError as error:
            if error.code == 400:  # todavía sin autorizar
                continue
            raise
        print("\nclient_secret:", secreto, "\nrefresh_token:", t["refresh_token"])
        return
    print("Se acabó el tiempo. Vuelve a ejecutar.")


if __name__ == "__main__":
    main()

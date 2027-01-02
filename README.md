# Drivers de SoffAi

Cada driver está en `drivers/<categoría>/<nombre>/` y aparece en `registry.json`.
Para conectar equipos de la nube, mira `herramientas/README.md`.

## No disponibles (carpeta `archivados/`)
- `fitbit-cloud`: Google apagó la Fitbit Web API en 2026. Habría que usar Google Health API.
- `hon-washer` y `whirlpool-washer`: no hay API oficial para terceros y las direcciones
  que usaban no eran de una API documentada.
- `mobile-health-bridge`: SoffAi todavía no tiene cómo recibir esos datos desde el teléfono.

## Aviso
Los drivers se probaron contra las librerías y con equipos simulados, no con equipos reales.

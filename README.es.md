# Dino NEAT — Laboratorio de neuroevolución

[English README](README.md)

Proyecto experimental de inteligencia artificial para entrenar redes neuronales
mediante NEAT. Evoluciona tanto los pesos como la topología de cada red para
aprender a superar obstáculos. No se programan reglas de cuándo saltar o agacharse.

## Versiones

- **V1:** 20 agentes, 7 entradas, 2 acciones, evaluación secuencial en el juego externo.
- **V2:** 20 agentes, 4 procesos por defecto, reloj virtual experimental y reanudación.
- **V3:** 100 agentes simultáneos en una pista propia, 3 acciones, panel en vivo, migración de genomas y gráficos.

## Instalación rápida

Desde la raíz del repositorio (Linux/WSL):

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cd dino-neat-v3
python -m unittest discover -s tests -v
python train.py --check
python train.py --generations 20 --episodes 3 --max-steps 4800 --speed 5
```

Abre [http://localhost:8765](http://localhost:8765). No necesitas npm,
Playwright ni el juego externo para entrenar V3.

### Reanudar y reproducir

```bash
python train.py --resume latest --generations 20 --speed 0
python play.py --max-steps 12000 --speed 10 --seed 99
```

Al finalizar, presiona Ctrl+C para cerrar el servidor del panel antes de
iniciar la reproducción. Usa `--headless` para entrenar sin panel.

## Resultado observado

Se completaron 125 generaciones acumuladas en las versiones 1 y 2.
Después de migrar sus genomas a la V3, se completaron 20 generaciones en el
nuevo entorno: récord promedio de **4.373,7 puntos**, 5 supervivientes en
la última partida al llegar al límite de 4.800 pasos y 10 especies genéticas.
Son resultados de una ejecución de desarrollo, no garantías de rendimiento.
Las puntuaciones de la V3 no son directamente comparables con las del juego de Chrome.
La transferencia al juego original debe validarse por separado.

Consulta la [guía detallada de V3](dino-neat-v3/README.md) y la
[integración opcional con Chromium](docs/chromium-integration.md).

Los modelos entrenados no se incluyen. Los archivos pickle solo deben cargarse
si provienen de una fuente de confianza. El panel está diseñado para uso local.

Autor: [Juan Pablo Pernía](https://github.com/juanpablopernia).

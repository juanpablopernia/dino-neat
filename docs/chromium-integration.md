# Integración opcional con el juego externo

V1 y V2 usan un juego compatible con el dinosaurio de Chromium ya instalado
por el usuario. El proyecto no contiene el código, los sprites ni los sonidos
del juego externo. Respeta sus licencias y condiciones por separado.

## Dependencias

Desde la raíz del repositorio, con el entorno virtual activo:

```bash
python -m pip install -r requirements-chrome.txt
python -m playwright install chromium
```

## Preparar el juego existente

La integración se probó durante el desarrollo con una instalación independiente
del repositorio [lonr/chrome-dino-game](https://github.com/lonr/chrome-dino-game).
Para esa versión, el servidor de desarrollo se inició con Node 16.20.2 y
`npm run dev` en el puerto 1234. Sigue las instrucciones del repositorio externo
para tu versión local. La compatibilidad de otros forks no está garantizada.

En el archivo `src/offline.js` de tu instalación local, expón la instancia
del corredor inmediatamente después de `Runner.instance_ = this;`:

```js
window.__dinoRunner = this;
```

Esta línea permite que el adaptador Python lea sensores del juego local. No se
debe distribuir una copia modificada del juego dentro de este repositorio.
El adaptador espera las propiedades de distancia, velocidad, horizonte, obstáculos
y T-Rex de esa instalación.

### Prueba V1

```bash
cd dino-neat-v1
python train.py --check --visible
python train.py --generations 3 --visible
```

### Prueba V2

Desde la raíz:

```bash
cd dino-neat-v2
python train.py --check
python train.py --workers 4 --generations 3 --episodes 2
```

El modo `--fast` es experimental; prueba primero `python train.py --check --fast`.
Puedes desactivarlo conservando el entrenamiento paralelo.

### Transferencia V3

Desde la raíz, después de entrenar un campeón V3:

```bash
cd dino-neat-v3
python play_chrome.py --max-steps 12000
```

Se utiliza la política de tres acciones del modelo V3 con el adaptador existente
de V2. La geometría, el tiempo y los obstáculos son distintos; no se promete el
mismo rendimiento que en el simulador. `--url` permite elegir otro servidor local.

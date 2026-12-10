# Dino NEAT V3 — laboratorio de población

Evolución con NEAT-Python de 100 agentes en una pista original compartida. Es un entorno de
entrenamiento independiente del motor y los activos del juego de Chrome. La V1, la V2 y sus
checkpoints no se modifican. Para probar transferencia, se incluye un adaptador que reutiliza
el juego que ya tienes instalado.

## Instalación en WSL

Desde la raíz del repositorio, por ejemplo:

```bash
python -m venv .venv
source .venv/bin/activate
cd dino-neat-v3
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
```

Solo se requiere `neat-python==2.0.0`, la versión de tu V2; no se requiere Node, Playwright,
GPU, Pygame ni servidor de juego para el entrenamiento V3. El panel usa HTTP local y Canvas.
No expongas su puerto en Internet: no implementa autenticación.

## Migrar un checkpoint V2

```bash
python train.py \
  --resume ../dino-neat-v2/runs/FECHA/checkpoint-N \
  --check
```

El comando verifica los sensores, la reproducción, la serialización y la conservación de las
dos salidas anteriores (con tres vectores de prueba); no guarda nuevos checkpoints.
La migración lee exclusivamente archivos pickle propios y confiables. Usa los 20 genomas
del checkpoint más el campeón de la sesión si existe en ese directorio; puede seleccionarse
otro archivo propio con `--champion ruta/best_genome.pkl`.

```bash
python train.py \
  --resume ../dino-neat-v2/runs/FECHA/checkpoint-N \
  --generations 20 --episodes 3 --max-steps 4800 --speed 5
```

Abre **http://localhost:8765** en el navegador de Windows. Puedes usar pausa/reanudar y
1×/2×/5×/10×/20×/máxima. El panel muestra cada uno de los 100 individuos en la cuadrícula,
las siluetas superpuestas (no colisionan entre sí), los obstáculos compartidos, la red del líder
y el gráfico de fitness expresado en puntos. A máxima velocidad puedes saltarte visualmente
fotogramas, pero el entrenamiento sigue evaluando todos los pasos.

La V3 empieza con generación 1 y conserva el número de generaciones previas como linaje. No cuenta esas generaciones como evaluaciones en el nuevo entorno. Los primeros 21 individuos conservan
las dos salidas originales (20 del checkpoint + campeón, cuando existe); otros 49 son
variantes exploratorias y 30 son aleatorios. Los nodos ocultos se remapean para reservar el
ID 2 para agacharse. Las variantes experimentan con la tercera salida; las dos anteriores
se preservan en los individuos base. Se crea una nueva población y se reinicia la especiación
y el histórico de fitness. Los resultados frente a Chrome pueden variar, porque el motor,
la geometría de colisión y los tiempos de obstáculos no son idénticos.

## Continuar

```bash
python train.py --resume latest --generations 50 --speed 0
```

Si prefieres velocidad máxima sin panel, añade `--headless`. `--resume latest` prioriza
checkpoints V3; usa ruta explícita para elegir una rama. Los episodios, semillas y límites se
mantienen al reanudar para conservar la comparabilidad de las métricas. Para cambiar estos
parámetros empieza un nuevo experimento. Ctrl+C conserva el último checkpoint completo.
Al terminar con panel activo, Ctrl+C lo cierra.

## Jugar con el campeón

```bash
python play.py --max-steps 12000
```

Por defecto usa el último modelo V3 y una semilla de evaluación diferente. Puedes usar
`--model runs/.../best_genome.pkl`, `--seed 99`, `--speed 1` o `--headless`.

Para verificar transferencia al juego original que tienes instalado, mantén activo su
servidor npm y usa el adaptador de V2 (requiere Playwright):

```bash
python play_chrome.py --max-steps 4800
```

La prueba usa la acción de agacharse a través de ArrowDown, sin programar cuándo se activa.
No garantiza igual rendimiento; para optimizar específicamente el juego original se necesita
evaluar y evolucionar allí con su propia física.

## Cómo aprende

- 7 sensores normalizados compatibles con V2; 3 salidas (correr, saltar y agacharse).
- Decisión cada 50 ms simulados; física a 60 Hz; sin reglas de salto o agachado en la política.
- Todos los agentes de una partida ven la misma secuencia de obstáculos y velocidad.
- Fitness = media de distancia en 3 partidas con semillas fijas y comunes (configurable).
- Puntos del simulador = distancia × 0.025; no equivalen exactamente a puntos Chrome.
- Límite por defecto = 4800 decisiones = 240 segundos simulados.
- Se reportan muertes por suelo, vuelo y supervivencias hasta el límite por separado.
- NEAT protege élites, reduce mutaciones destructivas, permite especiación y avisa después
  de 20 generaciones sin nuevo récord. No garantiza múltiples especies ni elimina la
  última especie protegida automáticamente.
- Las semillas fijas ayudan a comparar generaciones, pero pueden producir sobreajuste.
  Prueba con semillas independientes mediante play.py.
- Checkpoint V3 atómico después de cada generación, modelo campeón independiente,
  CSV por agente, y settings.json. El récord se conserva al reanudar.
- Los checkpoints V3 pertenecen al formato propio V3, no se cargan con train.py de V2.

## Validación

`python -m unittest discover -s tests -v` verifica física, colisiones, semillas y migración
sintética con la dependencia instalada. Para un checkpoint real de tu equipo, usa
`--check` allí antes de lanzar el entrenamiento.

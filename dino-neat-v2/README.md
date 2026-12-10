# Dino NEAT V2 — evaluación paralela

Optimización del entrenador para el juego que ya instalaste. No incluye ni
modifica el juego. Conserva las 7 entradas, las 2 salidas y el cálculo de
fitness de V1. Las redes y checkpoints propios de V1 son compatibles con
el mismo neat-python 2.0.0. No cambia el tamaño de la población restaurada.

## Instalar
Desde la raíz del repositorio, sigue docs/chromium-integration.md.
Mantener V1 intacta y el servidor local activo en localhost:1234.
Usar el mismo entorno virtual de V1:

    source .venv/bin/activate
    cd dino-neat-v2

## Comprobar y medir
Si V1 está entrenando, detenerla con Ctrl+C después de guardar un checkpoint.
Primero comprobar el juego:

    python train.py --check --resume latest

Medir una generación con 4 procesos y sin cambiar la evaluación:

    python train.py --resume latest --workers 4 --generations 1 --episodes 2 --max-steps 1200

Cada proceso tiene su propio Chromium en modo headless; reutiliza el navegador
para sus partidas. Solo el proceso principal modifica NEAT y guarda archivos.
El orden de finalización de los agentes puede variar.
Si hay poca memoria o sobrecarga, usar --workers 2. Para depuración visible,
usar --workers 1 --visible. Comparar el tiempo por generación con V1 y observar
también la cantidad de partidas/s; más puntos implican partidas más largas.

## Reloj virtual (experimental)

    python train.py --check --resume latest --fast

Comprueba dos reinicios consecutivos y 20 decisiones por partida. Si funciona:

    python train.py --resume latest --workers 4 --fast --generations 1 --episodes 2 --max-steps 1200

El reloj simulado avanza en intervalos de 50 ms, sin esperar deliberadamente
50 ms reales por cada paso. No se usa fast_forward porque puede omitir
callbacks. La velocidad alcanzada y la equivalencia de la física del juego
real deben verificarse en tu equipo. Si falla o se comporta de manera
anómala, omitir --fast; el paralelismo funciona de forma independiente.

## Continuar
    python train.py --resume latest --workers 4 --generations 20 --episodes 2 --max-steps 1200

Agrega --fast solo después de verificarlo. latest busca el checkpoint completo
más reciente según fecha de modificación en V1 y V2. También acepta una ruta:
    python train.py --resume ../dino-neat-v1/runs/FECHA/checkpoint-N --workers 4

No iniciar otra sesión de entrenamiento mientras se escribe un checkpoint.
Se crea un directorio nuevo en runs/ por ejecución. Ctrl+C detiene el
entrenamiento; se conserva la última generación completa y el mejor modelo
ya escrito en esa ejecución. No se mezclan resultados entre sesiones.
Las partidas permanecen aleatorias; para comparaciones rigurosas en el
futuro, agregar obstáculos con semillas reproducibles.

## Ver un agente
    python play.py
    python play.py --model ../dino-neat-v1/runs/FECHA/best_genome.pkl

play.py selecciona el último modelo de V2 y usa el juego real en modo visible.
Un modelo puede jugar distinto a su sesión de entrenamiento debido al azar.
No confundir el modelo del último entrenamiento con el mejor de todos.

Solo cargar archivos pickle/checkpoints propios o de confianza.

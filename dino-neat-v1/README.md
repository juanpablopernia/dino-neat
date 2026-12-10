# Dino NEAT — primera fase

Adaptador Python para el juego que ya está instalado. No incluye ni modifica su código/recursos.
Requiere Python 3.14, neat-python 2.0.0, playwright 1.65.3 (instalados previamente).
También debe estar instalada la distribución Chromium de Playwright.

## Preparación
1. Verifica que src/offline.js tenga, debajo de Runner.instance_ = this;:
   window.__dinoRunner = this;
2. Mantén el servidor local iniciado: cd ~/dev/dino/chrome-dino-game; nvm use; npm run dev
3. Desde la raíz del repositorio instala las dependencias opcionales de Chromium.
4. Activa el entorno virtual y entra en `dino-neat-v1`.

## Comandos
- python train.py --check --visible : prueba la configuración, sensores y una red aleatoria.
- python train.py --visible --generations 3 : entrena 20 agentes de forma secuencial.
- python train.py --generations 10 --episodes 2 : entrenamiento sin ventana.
- python play.py : utiliza el último modelo guardado.
- python play.py --model runs/FECHA/best_genome.pkl : elige un entrenamiento concreto.

Si el juego está en otro puerto, agrega --url http://localhost:PUERTO a los comandos.

## Resultados
Cada sesión genera una carpeta runs/ con config-neat.txt, settings.json, history.csv,
checkpoint-*, best_genome.pkl. El mejor modelo se selecciona durante la sesión según la distancia media
recorrida: no necesariamente mejora la puntuación en una partida nueva.
Los checkpoints guardan el estado de NEAT. Para continuar: `python train.py --resume runs/FECHA/checkpoint-N`.
La red recibe siete sensores normalizados y toma dos decisiones (correr y saltar).
No conoce reglas sobre cuándo saltar. El límite de 400 pasos equivale a aproximadamente
20 segundos de espera más la sobrecarga de comunicación por partida.
El navegador corre en tiempo real; no se acelera el juego entrenando sin ventana.
El azar del juego no se fija en esta versión, por lo que se sugiere evaluar más de una
partida por individuo una vez comprobada la integración. Se pospone la acción agacharse.
No cargues archivos .pkl de terceros por motivos de seguridad.

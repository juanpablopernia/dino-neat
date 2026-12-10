"""Normalización de sensores y política de la red; sin reglas de salto."""
from pathlib import Path
import math

FEATURES = (
    "distancia_obstaculo", "velocidad", "ancho_obstaculo",
    "altura_obstaculo", "posicion_obstaculo", "posicion_dino",
    "velocidad_vertical",
)

def clip(value, scale, low=0.0, high=1.0):
    result = float(value) / scale
    if not math.isfinite(result):
        raise ValueError("Sensor no finito")
    return max(low, min(high, result))

def inputs(state):
    distance = state["obstacle_distance"]
    return [
        clip(600 if distance is None else distance, 600, -1),
        clip(state["speed"], 20),
        clip(state["obstacle_width"], 120),
        clip(state["obstacle_height"], 120),
        clip(state["obstacle_y"], 200),
        clip(state["dino_y"], 200),
        clip(state["vertical_speed"], 20, -1),
    ]

def action(network, state):
    outputs = network.activate(inputs(state))
    return max(range(len(outputs)), key=outputs.__getitem__)

def load_config(path=None):
    import neat
    return neat.Config(
        neat.DefaultGenome, neat.DefaultReproduction,
        neat.DefaultSpeciesSet, neat.DefaultStagnation,
        str(path or Path(__file__).with_name("config-neat.txt")),
    )

"""Reproduce el mejor genoma de una sesión propia de entrenamiento."""
import argparse
import pickle
from pathlib import Path
import neat
from brain import action, load_config
from neat_bridge import DinoEnvironment

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", type=Path)
    parser.add_argument("--url", default="http://localhost:1234")
    parser.add_argument("--max-steps", type=int, default=2400)
    args = parser.parse_args()
    if args.max_steps < 1:
        parser.error("max-steps debe ser positivo")
    model = args.model
    if model is None:
        paths = sorted(Path(__file__).resolve().parent.glob("runs/*/best_genome.pkl"))
        if not paths:
            parser.error("No hay un modelo. Ejecuta train.py primero.")
        model = paths[-1]
    # Pickle puede ejecutar código: cargar exclusivamente modelos propios/confiables.
    with model.open("rb") as f:
        genome = pickle.load(f)
    config = load_config(model.parent / "config-neat.txt")
    net = neat.nn.FeedForwardNetwork.create(genome, config)
    print(f"Modelo: {model} | fitness de entrenamiento: {genome.fitness:.1f}")
    with DinoEnvironment(args.url, visible=True) as env:
        state = env.reset()
        for _ in range(args.max_steps):
            if state["crashed"]:
                break
            state = env.step(action(net, state))
        print(f"Puntos: {state['score']} | Colisión: {state['crashed']}")
        input("ENTER para cerrar...")

if __name__ == "__main__":
    main()

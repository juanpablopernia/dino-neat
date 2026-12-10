"""Evolución NEAT, evaluación real en el navegador y registro de métricas."""
import argparse
import csv
import json
import pickle
import shutil
from datetime import datetime
from pathlib import Path
from statistics import mean
import neat
from brain import action, inputs, load_config
from neat_bridge import DinoEnvironment

HERE = Path(__file__).resolve().parent

def episode(env, net, max_steps):
    state = env.reset()
    still = 0
    for _ in range(max_steps):
        if state["crashed"]:
            break
        previous = state["distance"]
        state = env.step(action(net, state))
        still = still + 1 if state["distance"] <= previous else 0
        if still >= 40 and not state["crashed"]:
            raise RuntimeError("El juego no avanza. Revisa la página y el servidor.")
    return float(state["distance"]), float(state["score"])

def save_best(path, genome):
    tmp = path.with_suffix(".tmp")
    with tmp.open("wb") as f:
        pickle.dump(genome, f)
    tmp.replace(path)

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--url", default="http://localhost:1234")
    p.add_argument("--visible", action="store_true")
    p.add_argument("--generations", type=int, default=5)
    p.add_argument("--episodes", type=int, default=1)
    p.add_argument("--max-steps", type=int, default=400)
    p.add_argument("--check", action="store_true")
    p.add_argument("--resume", type=Path, default=None)
    args = p.parse_args()
    if min(args.generations, args.episodes, args.max_steps) < 1:
        p.error("Las cantidades deben ser positivas")
    if args.resume:
        population = neat.Checkpointer.restore_checkpoint(str(args.resume))
        config = population.config
    else:
        config = load_config()
        population = neat.Population(config)
    if args.check:
        genome = next(iter(population.population.values()))
        net = neat.nn.FeedForwardNetwork.create(genome, config)
        with DinoEnvironment(args.url, args.visible) as env:
            state = env.reset()
            print("Sensores:", json.dumps(state, indent=2))
            print("Entradas:", inputs(state))
            print("Salidas de red inicial:", net.activate(inputs(state)))
            print("Estado tras una acción:", env.step(action(net, state)))
        print("Prueba de conexión y red OK.")
        return

    run = HERE / "runs" / datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    run.mkdir(parents=True)
    shutil.copy2((args.resume.parent if args.resume else HERE) / "config-neat.txt", run / "config-neat.txt")
    (run / "settings.json").write_text(json.dumps(vars(args), indent=2, default=str))
    best = float("-inf")
    generation = population.generation
    population.add_reporter(neat.StdOutReporter(True))
    population.add_reporter(neat.Checkpointer(
        generation_interval=1, time_interval_seconds=None,
        filename_prefix=str(run / "checkpoint-")
    ))
    print(f"Resultados: {run}", flush=True)
    with DinoEnvironment(args.url, args.visible) as env:
        with (run / "history.csv").open("w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["generation", "genome", "fitness", "avg_score",
                             "nodes", "enabled_connections"])
            def evaluate(genomes, cfg):
                nonlocal best, generation
                generation += 1
                for index, (gid, genome) in enumerate(genomes, 1):
                    net = neat.nn.FeedForwardNetwork.create(genome, cfg)
                    results = [episode(env, net, args.max_steps)
                               for _ in range(args.episodes)]
                    genome.fitness = mean(x[0] for x in results)
                    score = mean(x[1] for x in results)
                    if genome.fitness > best:
                        best = genome.fitness
                        save_best(run / "best_genome.pkl", genome)
                    writer.writerow([generation, gid, genome.fitness, score,
                                     len(genome.nodes),
                                     sum(c.enabled for c in genome.connections.values())])
                    f.flush()
                    print(f"Gen {generation} | Agente {index}/{len(genomes)} | "
                          f"puntos={score:.1f} fitness={genome.fitness:.1f} "
                          f"mejor={best:.1f}", flush=True)
            try:
                population.run(evaluate, args.generations)
            except KeyboardInterrupt:
                print("\nEntrenamiento detenido. Se conservan los resultados completados.")
    print(f"Modelo y datos: {run}")

if __name__ == "__main__":
    main()

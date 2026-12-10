"""Entrenamiento NEAT paralelo; conserva la política y sensores de V1."""
import argparse
import csv
import gzip
import json
import multiprocessing as mp
import pickle
import shutil
from multiprocessing.util import Finalize
from pathlib import Path
from datetime import datetime
from statistics import mean
from time import perf_counter

import neat
from brain import action, inputs, load_config
from neat_bridge import DinoEnvironment

HERE = Path(__file__).resolve().parent
WORKER_ENV = None
WORKER_OPTIONS = None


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
            raise RuntimeError("El juego no avanza. Revisa el servidor o desactiva --fast.")
    return float(state["distance"]), float(state["score"])


def evaluate_genome(env, genome, config, episodes, max_steps):
    net = neat.nn.FeedForwardNetwork.create(genome, config)
    results = [episode(env, net, max_steps) for _ in range(episodes)]
    return mean(x[0] for x in results), mean(x[1] for x in results)


def worker_init(url, fast, episodes, max_steps):
    # Inicializar Playwright dentro de cada proceso, nunca en el padre.
    import signal
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    global WORKER_OPTIONS
    WORKER_OPTIONS = url, fast, episodes, max_steps


def worker_eval(task):
    global WORKER_ENV
    gid, genome, config = task
    url, fast, episodes, max_steps = WORKER_OPTIONS
    if WORKER_ENV is None:
        env = DinoEnvironment(url, visible=False, fast=fast)
        WORKER_ENV = env
        Finalize(None, env.__exit__, args=(None, None, None), exitpriority=10)
    fitness, score = evaluate_genome(WORKER_ENV, genome, config, episodes, max_steps)
    return gid, fitness, score


def save_best(path, genome):
    tmp = path.with_suffix(".tmp")
    with tmp.open("wb") as f:
        pickle.dump(genome, f)
    tmp.replace(path)


def latest_checkpoint():
    paths = [
        p for root in (HERE, HERE.parent / "dino-neat-v1")
        for p in root.glob("runs/*/checkpoint-*")
        if p.is_file() and p.name.removeprefix("checkpoint-").isdigit()
    ]
    for path in sorted(paths, key=lambda p: p.stat().st_mtime_ns, reverse=True):
        try:
            # Comprueba el gzip completo, sin ejecutar el pickle.
            with gzip.open(path, "rb") as f:
                while f.read(1024 * 1024):
                    pass
            return path
        except (OSError, EOFError):
            print(f"Checkpoint incompleto, omitido: {path}", flush=True)
    raise FileNotFoundError("No se encontró un checkpoint completo en V1 o V2.")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--url", default="http://localhost:1234")
    p.add_argument("--visible", action="store_true")
    p.add_argument("--generations", type=int, default=5)
    p.add_argument("--episodes", type=int, default=2)
    p.add_argument("--max-steps", type=int, default=1200)
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--fast", action="store_true", help="Reloj virtual experimental")
    p.add_argument("--check", action="store_true")
    p.add_argument("--resume", help="Ruta a checkpoint propio o latest")
    args = p.parse_args()
    if min(args.generations, args.episodes, args.max_steps, args.workers) < 1:
        p.error("Las cantidades deben ser positivas")
    if args.visible and args.workers != 1 and not args.check:
        p.error("Para entrenamiento visible usa --workers 1")
    if args.visible and args.fast:
        p.error("El modo visible usa tiempo real; omite --fast.")
    if args.resume:
        checkpoint = latest_checkpoint() if args.resume == "latest" else Path(args.resume).resolve()
        print(f"Restaurando: {checkpoint}", flush=True)
        # Solo cargar checkpoints propios: contienen pickle.
        population = neat.Checkpointer.restore_checkpoint(str(checkpoint))
        config = population.config
    else:
        config = load_config()
        population = neat.Population(config)

    if args.check:
        genome = next(iter(population.population.values()))
        net = neat.nn.FeedForwardNetwork.create(genome, config)
        with DinoEnvironment(args.url, args.visible, fast=args.fast) as env:
            for test in range(2):
                state = env.reset()
                print("Sensores:", json.dumps(state, indent=2))
                print("Entradas:", inputs(state))
                print("Salidas:", net.activate(inputs(state)))
                start = perf_counter()
                initial_distance = state["distance"]
                for _ in range(20):
                    if state["crashed"]:
                        break
                    state = env.step(action(net, state))
                if state["distance"] <= initial_distance and not state["crashed"]:
                    raise RuntimeError("La prueba no avanzó; verifica el modo de reloj.")
                print(f"Prueba {test + 1}: distancia={state['distance']:.1f}, "
                      f"tiempo={perf_counter()-start:.2f}s", flush=True)
        print("Prueba de conexión y reinicio OK.")
        return

    workers = min(args.workers, len(population.population))
    run = HERE / "runs" / datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    run.mkdir(parents=True)
    config_source = checkpoint.parent / "config-neat.txt" if args.resume else HERE / "config-neat.txt"
    shutil.copy2(config_source, run / "config-neat.txt")
    settings = vars(args).copy()
    settings["workers_effective"] = workers
    if args.resume:
        settings["checkpoint"] = str(checkpoint)
    (run / "settings.json").write_text(json.dumps(settings, indent=2), encoding="utf-8")
    best = float("-inf")
    population.add_reporter(neat.StdOutReporter(True))
    population.add_reporter(neat.Checkpointer(
        generation_interval=1, time_interval_seconds=None,
        filename_prefix=str(run / "checkpoint-")
    ))
    print(f"Resultados: {run}\nProcesos: {workers} | Reloj virtual: {args.fast}", flush=True)
    pool = None
    env = None
    finished = False
    try:
        if workers == 1:
            env = DinoEnvironment(args.url, args.visible, fast=args.fast)
        else:
            pool = mp.get_context("spawn").Pool(
                workers, worker_init, (args.url, args.fast, args.episodes, args.max_steps)
            )
        with (run / "history.csv").open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["generation", "genome", "fitness", "avg_score",
                             "nodes", "enabled_connections"])
            def evaluate(genomes, cfg):
                nonlocal best
                generation = population.generation + 1
                start = perf_counter()
                by_id = dict(genomes)
                if pool:
                    results = pool.imap_unordered(worker_eval,
                        ((gid, genome, cfg) for gid, genome in genomes), chunksize=1)
                else:
                    results = ((gid, *evaluate_genome(env, genome, cfg,
                                    args.episodes, args.max_steps))
                               for gid, genome in genomes)
                for index, (gid, fitness, score) in enumerate(results, 1):
                    genome = by_id[gid]
                    genome.fitness = fitness
                    if fitness > best:
                        best = fitness
                        save_best(run / "best_genome.pkl", genome)
                    writer.writerow([generation, gid, fitness, score, len(genome.nodes),
                                     sum(c.enabled for c in genome.connections.values())])
                    f.flush()
                    print(f"Gen {generation} | Evaluados {index}/{len(genomes)} | ID={gid} | "
                          f"puntos={score:.1f} fitness={fitness:.1f} mejor={best:.1f}", flush=True)
                elapsed = perf_counter() - start
                print(f"Evaluación: {elapsed:.2f}s | "
                      f"{len(genomes)*args.episodes/elapsed:.2f} partidas/s", flush=True)
            population.run(evaluate, args.generations)
        finished = True
    except KeyboardInterrupt:
        print("\nEntrenamiento detenido. Se conservan los checkpoints completos.")
    finally:
        if pool:
            if finished:
                pool.close()
            else:
                pool.terminate()
            pool.join()
        if env:
            env.__exit__(None, None, None)
    print(f"Modelo y datos: {run}")


if __name__ == "__main__":
    mp.freeze_support()
    main()

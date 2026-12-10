# Dino NEAT — Neuroevolution Playground

![Python](https://img.shields.io/badge/Python-3.12%20%7C%203.14-3776AB?logo=python&logoColor=white)
![NEAT](https://img.shields.io/badge/NEAT--Python-2.0.0-16a34a)
![Interface](https://img.shields.io/badge/Interface-HTML%20Canvas-0ea5e9)
![Status](https://img.shields.io/badge/Status-Research%20prototype-f59e0b)

An experimental neuroevolution platform that learns to navigate a side-scrolling
obstacle course using **NEAT (NeuroEvolution of Augmenting Topologies)**.
The agents evolve their neural-network weights and topology without programmed
rules for when to jump or duck.

**[Documentación en español](README.es.md)** · [V3 technical guide](dino-neat-v3/README.md)

## Features

- 100 independent agents evaluated together in a shared, deterministic arena.
- Seven normalized sensor inputs and three available actions: run, jump and duck.
- Live browser dashboard with network topology, survival, score and fitness history.
- Configurable simulation speed, pause and resume, and headless execution.
- Evolutionary checkpoints, champion replay and migration from earlier two-output genomes.
- Optional integration with an independently installed Chromium-compatible dinosaur game;
  the game and its graphical/audio assets are not distributed with this project.

## Project evolution

| Version | Environment | Population | Actions | Main improvement |
|---|---|---:|---:|---|
| V1 | External browser game | 20 | 2 | NEAT training, metrics and checkpoints |
| V2 | External browser game | 20 | 2 | Parallel browser workers and experimental virtual clock |
| V3 | Original shared Python arena | 100 | 3 | Simultaneous agents, ducking, dashboard and genome migration |

### Observed experimental result

In the development run, V1/V2 completed 125 cumulative generations. After
migration, V3 completed 20 generations and reached a best mean score of **4,373.7**
in its own arena. Five agents survived through the 4,800-step limit in the final
episode, and the dashboard reported ten genetic species.

These are observations from one local experiment, not benchmark guarantees.
V3 uses its own collision geometry and score calculation; its score is **not
directly comparable** to scores from the external browser game. Generalization
to new seeds and transfer to the external game are separate experiments.
The development checkpoints are intentionally not included.

## Quick start (V3)

Requires Python 3.12 or 3.14 (development run: 3.14). On Linux or WSL:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt

cd dino-neat-v3
python -m unittest discover -s tests -v
python train.py --check
python train.py --generations 20 --episodes 3 --max-steps 4800 --speed 5
```

Open [http://localhost:8765](http://localhost:8765) to watch the population.
No Node.js or browser automation is required to train V3.

In PowerShell, activate the environment with ` .venv\Scripts\Activate.ps1 `
instead of the Linux activation command.

### Resume training

```bash
python train.py --resume latest --generations 20 --speed 0
```

Use `--headless` for maximum-speed training without the dashboard.
Existing checkpoints retain their evaluation settings so scores remain comparable.
Use Ctrl+C to stop a running session or to close the dashboard after training.

### Replay a champion

```bash
python play.py --max-steps 12000 --speed 10 --seed 99
```

The replay uses the trained policy without evolving it further. A new seed
provides an independent obstacle sequence.

### Migrate a V2 checkpoint (optional)

From `dino-neat-v3/`, use your own previously generated checkpoint:

```bash
python train.py --resume ../dino-neat-v2/runs/SESSION/checkpoint-N --check
python train.py --resume ../dino-neat-v2/runs/SESSION/checkpoint-N --generations 20
```

Migration creates a new 100-agent population, remaps hidden-node identifiers
to reserve the third output and retains the original two output values in the
base migrants. It preserves the ancestral generation count separately from the
new training history. It also adds exploratory variants and randomly initialized
agents.

## Architecture

```mermaid
flowchart TD
    A["Shared, seeded arena"] --> B["7 normalized sensors"]
    B --> C["Independent NEAT networks"]
    C --> D["Run / jump / duck"]
    D --> A
    A --> E["Fitness: mean distance"]
    E --> F["Selection, mutation and crossover"]
    F --> C
    A --> G["Local live dashboard"]
    E --> H["CSV, checkpoints and champion"]
```

## External browser integration (optional)

See [external game integration](docs/chromium-integration.md). V1/V2 train in
the existing game through Playwright; V3 can replay its champion against it.
No game source code, artwork or audio is supplied.

## Repository layout

```text
dino-neat-v1/     Sequential browser experiment
dino-neat-v2/     Parallel browser experiment
dino-neat-v3/     Shared Python arena, training, migration and dashboard
  web/            Local HTML/CSS/JavaScript Canvas interface
  tests/          Physics, migration and checkpoint tests
docs/             External integration instructions
.github/          Automated Python test workflow
```

## Security and reproducibility

- Load only locally generated or fully trusted pickle files; unpickling can
  execute arbitrary code.
- Generated models, run logs, environments and secrets are excluded via
  `.gitignore`. Keep your original run directories outside version control.
- The dashboard binds to localhost and has no authentication. Do not expose
  it publicly.
- Evaluation uses fixed seeds for comparisons; replay with independent seeds
  to assess generalization.
- The GitHub Actions workflow tests physics, network migration and checkpoint
  round-trips without the external game.
- This is a research prototype, not a production or official Chromium project.

## Author

Juan Pablo Pernía · [GitHub](https://github.com/juanpablopernia)

License: not yet selected by the project owner. Third-party projects and
dependencies retain their own licenses.

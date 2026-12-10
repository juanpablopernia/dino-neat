"""Import trusted v2 genomes into a NEW three-output NEAT population."""
import copy
import itertools
import pickle
import random
from pathlib import Path
import neat

def migrate(config, checkpoint, champion=None):
    source = neat.Checkpointer.restore_checkpoint(str(checkpoint))
    old_cfg = source.config.genome_config
    if list(old_cfg.input_keys) != [-1,-2,-3,-4,-5,-6,-7] or list(old_cfg.output_keys) != [0,1]:
        raise ValueError("Se requiere checkpoint V1/V2 de 7 entradas y 2 salidas.")
    originals = list(source.population.values())
    if champion:
        with Path(champion).open("rb") as f:
            originals.insert(0, pickle.load(f))
    if not originals:
        raise ValueError("Checkpoint sin individuos")
    # Restore_checkpoint changes RNG; config and reproduction are created fresh.
    pop = neat.Population(config)
    gc = config.genome_config
    tracker = pop.reproduction.innovation_tracker
    gc.innovation_tracker = tracker
    shift = lambda i: i+1 if i >= 2 else i
    slots = list(pop.population.values())
    count = min(len(originals), max(1, config.pop_size//2))
    inherited = min(config.pop_size, max(count, round(config.pop_size*.70)))
    def convert(old, slot, explore):
        genome = neat.DefaultGenome(slot.key)
        genome.nodes = {}
        genome.connections = {}
        for key, node in old.nodes.items():
            node = copy.deepcopy(node)
            node.key = shift(key)
            genome.nodes[node.key] = node
        duck = copy.deepcopy(slot.nodes[2])
        duck.bias = random.uniform(-2, 0) if explore else -12.
        genome.nodes[2] = duck
        for (a,b), link in old.connections.items():
            key = shift(a), shift(b)
            link = copy.deepcopy(link)
            link.key = key
            link.innovation = tracker.get_innovation_number(*key, "initial_connection")
            genome.connections[key] = link
        if explore:
            for key, link in slot.connections.items():
                if key[1] == 2:
                    genome.connections[key] = copy.deepcopy(link)
            for link in genome.connections.values():
                if link.key[1] != 2 and random.random() < .25:
                    link.weight = max(-15, min(15, link.weight + random.gauss(0,.25)))
        return genome
    for i in range(inherited):
        old = originals[i] if i < count else random.choice(originals[:count])
        pop.population[slots[i].key] = convert(old, slots[i], i >= count)
    for old, slot in zip(originals[:count], slots[:count]):
        prior = neat.nn.FeedForwardNetwork.create(old, source.config)
        after = neat.nn.FeedForwardNetwork.create(pop.population[slot.key], config)
        for probe in ([0.]*7, [.2,.5,.3,.4,.7,.46,-.1], [1.]*7):
            a,b = prior.activate(probe), after.activate(probe)
            if any(abs(x-y)>1e-11 for x,y in zip(a,b[:2])):
                raise RuntimeError("La migración alteró las salidas originales.")
    # Global hidden-node ID namespace must be above ALL remapped genes.
    gc.node_indexer = itertools.count(1+max(k for g in pop.population.values() for k in g.nodes))
    pop.species = config.species_set_type(config.species_set_config, pop.reporters)
    pop.species.speciate(config, pop.population, 0)
    return pop, {"source":str(checkpoint), "source_generation":int(source.generation),
                 "exact_two_outputs":count, "exploratory":inherited-count,
                 "new_random":config.pop_size-inherited}

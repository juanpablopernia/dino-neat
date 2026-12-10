"""Integration test for the real pinned NEAT dependency, on a synthetic V2 checkpoint."""
import importlib.util
import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch

@unittest.skipUnless(importlib.util.find_spec("neat"),"neat-python 2.0.0 no instalado")
class Migration(unittest.TestCase):
    def test_migrate_and_evolve(self):
        import neat
        from brain import load_config
        from migrate import migrate
        from train import atomic_pickle
        import pickle
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"v2.txt"
            new_cfg=load_config()
            path.write_text(Path("config-neat.txt").read_text().replace("num_outputs = 3","num_outputs = 2").replace("pop_size = 100","pop_size = 20"))
            old_cfg=load_config(path)
            old=neat.Population(old_cfg)
            # Include a hidden node with ID 2, the conflict this migration must resolve.
            original=next(iter(old.population.values()))
            original.mutate_add_node(old_cfg.genome_config)
            with patch.object(neat.Checkpointer,"restore_checkpoint",return_value=old):
                pop,info=migrate(new_cfg,"synthetic")
            self.assertEqual(len(pop.population),100)
            self.assertEqual(info["exact_two_outputs"],20)
            first=next(iter(pop.population.values()))
            self.assertIn(3,first.nodes)
            before=neat.nn.FeedForwardNetwork.create(original,old_cfg)
            after=neat.nn.FeedForwardNetwork.create(first,new_cfg)
            for x in ([0.]*7,[.1,.3,.4,.7,.2,.5,.1],[1.]*7):
                a,b=before.activate(x),after.activate(x)
                for i in range(2): self.assertAlmostEqual(a[i],b[i],places=12)
            def evaluate(genomes,cfg):
                for gid,g in genomes:
                    net=neat.nn.FeedForwardNetwork.create(g,cfg)
                    g.fitness=sum(net.activate([.2]*7))
            pop.run(evaluate,1)
            f=Path(d)/"checkpoint.pkl"; atomic_pickle(f,pop)
            resumed=pickle.loads(f.read_bytes())
            resumed.run(evaluate,1)
            self.assertEqual(len(resumed.population),100)

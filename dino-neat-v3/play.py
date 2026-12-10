"""Reproducir campeones V3 con la misma física del entrenamiento."""
import argparse
from pathlib import Path
import sys
from train import main
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--model",type=Path)
    p.add_argument("--seed",type=int)
    p.add_argument("--max-steps",type=int,default=12000)
    p.add_argument("--speed",type=int,default=1)
    p.add_argument("--headless",action="store_true")
    a=p.parse_args()
    paths=sorted(Path(__file__).resolve().parent.glob("runs/*/best_genome.pkl"))
    model=a.model or (paths[-1] if paths else None)
    if model is None: p.error("No hay modelos V3")
    sys.argv=[sys.argv[0],"--play",str(model),"--max-steps",str(a.max_steps),"--speed",str(a.speed)]
    if a.seed is not None: sys.argv.extend(["--seed",str(a.seed)])
    if a.headless: sys.argv.append("--headless")
    main()

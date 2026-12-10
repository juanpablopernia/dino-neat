"""Optional transfer test against the user's existing installed game (V2 bridge)."""
import argparse
import pickle
import sys
from pathlib import Path
import neat
from brain import action

HERE=Path(__file__).resolve().parent
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--model",type=Path)
    p.add_argument("--url",default="http://localhost:1234")
    p.add_argument("--max-steps",type=int,default=4800)
    a=p.parse_args()
    if a.max_steps<1: p.error("max-steps debe ser positivo")
    paths=sorted(HERE.glob("runs/*/best_genome.pkl"))
    model=a.model or (paths[-1] if paths else None)
    if model is None: p.error("No hay modelos V3")
    bridge=HERE.parent/"dino-neat-v2"
    if not (bridge/"neat_bridge.py").is_file(): p.error("No se encontró el adaptador V2")
    sys.path.append(str(bridge))
    from neat_bridge import DinoEnvironment
    data=pickle.loads(model.read_bytes()) # Trusted local model only.
    if data.get("format")!="arena-v3-model": p.error("Se requiere modelo V3")
    net=neat.nn.FeedForwardNetwork.create(data["genome"],data["config"])
    print("Prueba de transferencia al juego instalado; física y puntuación diferentes.")
    with DinoEnvironment(a.url,visible=True) as env:
        s=env.reset(); held=False
        for _ in range(a.max_steps):
            if s["crashed"]: break
            act=action(net,s)
            if act==2 and not held:
                env.page.keyboard.down("ArrowDown"); held=True
            elif act!=2 and held:
                env.page.keyboard.up("ArrowDown"); held=False
            s=env.step(int(act==1))
        if held: env.page.keyboard.up("ArrowDown")
        print(f"Puntos Chrome: {s['score']} | Colisión: {s['crashed']} | Obstáculo: {s['obstacle_type']}")
        input("ENTER para cerrar...")
if __name__=="__main__": main()

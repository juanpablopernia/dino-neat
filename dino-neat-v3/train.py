"""V3: aprendizaje NEAT de 100 agentes en un entorno compartido."""
import argparse
import copy
import csv
import json
import pickle
import random
import statistics
import time
from datetime import datetime
from pathlib import Path
import neat
from arena import Arena, DT
from brain import action, load_config
from dashboard import Dashboard
from migrate import migrate
from checkpoint_compat import register_count_pickle

register_count_pickle()

HERE=Path(__file__).resolve().parent

def atomic_pickle(path, obj):
    tmp=path.with_suffix(".tmp")
    with tmp.open("wb") as f:
        pickle.dump(obj,f,pickle.HIGHEST_PROTOCOL)
    tmp.replace(path)

def latest(folder, pattern):
    paths=list(folder.glob(pattern))
    if not paths: return None
    return max(paths,key=lambda p:p.stat().st_mtime_ns)

def graph(g):
    return {"nodes":[{"id":i,"bias":n.bias} for i,n in g.nodes.items()],
            "links":[{"from":a,"to":b,"weight":c.weight}
                     for (a,b),c in g.connections.items() if c.enabled]}

def simulate(genomes,cfg,seed,max_steps,ui,meta):
    arena=Arena([gid for gid,_ in genomes],seed)
    nets={gid:neat.nn.FeedForwardNetwork.create(g,cfg) for gid,g in genomes}
    diagrams={gid:graph(g) for gid,g in genomes}
    for step in range(max_steps):
        t=time.monotonic()
        decisions={gid:action(nets[gid],arena.state(a)) for gid,a in arena.agents.items() if a.alive}
        arena.step(decisions)
        if ui:
            if t-ui.last>=.075 or not arena.alive() or step==max_steps-1:
                leader=max(arena.agents.values(),key=lambda a:(a.alive,a.distance,-a.gid))
                ui.publish({**meta,**arena.snapshot(),"step":step+1,"max_steps":max_steps,
                            "leader":leader.gid,"network":diagrams[leader.gid],
                            "status":"Evaluando"},force=True)
            ui.pace(t,DT)
        if not arena.alive(): break
    return {gid:(a.distance,a.cause or "límite") for gid,a in arena.agents.items()}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--resume",help="Checkpoint V2, V3 (.pkl) o latest")
    p.add_argument("--champion",type=Path,help="best_genome.pkl V2 opcional")
    p.add_argument("--generations",type=int,default=20)
    p.add_argument("--episodes",type=int)
    p.add_argument("--max-steps",type=int)
    p.add_argument("--seed",type=int)
    p.add_argument("--headless",action="store_true")
    p.add_argument("--check",action="store_true",help="Verificar migración, simulación y checkpoint en memoria")
    p.add_argument("--speed",type=int,choices=[0,1,2,5,10,20],default=5)
    p.add_argument("--port",type=int,default=8765)
    p.add_argument("--play",type=Path,help="Reproducir un best_genome.pkl de V3")
    args=p.parse_args()
    for n in (args.generations,args.episodes,args.max_steps):
        if n is not None and n<1: p.error("Los límites deben ser positivos")
    if args.play and args.resume: p.error("Usa --play o --resume, no ambos")
    settings={"episodes":args.episodes or 3,"max_steps":args.max_steps or 4800,
              "seed":42 if args.seed is None else args.seed}
    archive=None; record=-1.; history=[]; base=0; migration=None
    random.seed(settings["seed"])
    cfg=load_config()
    if args.play:
        model=pickle.loads(args.play.read_bytes()) # Only locally generated trusted files.
        if model.get("format")!="arena-v3-model": p.error("Modelo no perteneciente a V3")
        cfg=model["config"]
        ui=None if args.headless else Dashboard(args.speed)
        if ui: ui.start(args.port)
        try:
            seed=args.seed if args.seed is not None else model["settings"]["seed"]+10000
            out=simulate([(model["genome"].key,model["genome"])],cfg,seed,
                         settings["max_steps"],ui,{"generation":model["generation"],"episode":1,
                         "episodes":1,"record":model["fitness"]*.025,"history":[]})
            print(f"Puntos: {next(iter(out.values()))[0]*.025:.1f} | Fin: {next(iter(out.values()))[1]}")
            if ui:
                ui.publish({**ui.data,"status":"Reproducción terminada"},force=True)
                input("ENTER para cerrar el panel...")
        finally:
            if ui: ui.close()
        return
    if args.resume:
        if args.resume=="latest":
            source=latest(HERE,"runs/*/checkpoint-*.pkl") or latest(HERE.parent/"dino-neat-v2","runs/*/checkpoint-*")
            if not source: p.error("No se encontró checkpoint")
        else: source=Path(args.resume)
        if source.suffix==".pkl":
            saved=pickle.loads(source.read_bytes())
            if saved.get("format")!="arena-v3-checkpoint": p.error("Checkpoint V3 inválido")
            for k in settings:
                explicit={"episodes":args.episodes,"max_steps":args.max_steps,"seed":args.seed}[k]
                if explicit is not None and explicit!=saved["settings"][k]:
                    p.error(f"No cambies {k} al reanudar: altera la comparabilidad del récord.")
            settings=saved["settings"]
            pop=saved["population"]; cfg=pop.config
            archive=saved["archive"]; record=saved["record"]; history=saved["history"]
            base=saved["base"]; migration=saved["migration"]
            random.setstate(saved["random"])
            print(f"Restaurando V3: {source}")
        else:
            if args.champion and not args.champion.is_file(): p.error("No se encontró el campeón solicitado")
            champion=args.champion or source.parent/"best_genome.pkl"
            pop,migration=migrate(cfg,source,champion if champion.is_file() else None)
            base=migration["source_generation"]
            # Display ancestral generation separately from V3's new evolutionary history.
            print("Migración:",json.dumps(migration,ensure_ascii=False))
    else:
        pop=neat.Population(cfg)
    if args.champion and (not args.resume or source.suffix==".pkl"):
        p.error("--champion solo se usa durante la migración V2")
    if args.check:
        def check_eval(genomes, config):
            out=simulate(genomes,config,settings["seed"],100,None,{})
            for gid,g in genomes: g.fitness=out[gid][0]
        pop.run(check_eval,1)
        loaded=pickle.loads(pickle.dumps(pop,pickle.HIGHEST_PROTOCOL))
        loaded.run(check_eval,1)
        print(f"Prueba OK: {len(loaded.population)} agentes, tres salidas, reproducción y serialización. No se escribieron checkpoints.")
        return
    run=HERE/"runs"/datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    run.mkdir(parents=True)
    (run/"settings.json").write_text(json.dumps({**settings,"migration":migration},indent=2),encoding="utf-8")
    print(f"Resultados: {run} | Población: {len(pop.population)} | Semillas fijas: {settings['episodes']}",flush=True)
    ui=None if args.headless else Dashboard(args.speed)
    if ui: ui.start(args.port)
    try:
        with (run/"history.csv").open("w",newline="",encoding="utf-8") as f:
            writer=csv.writer(f); writer.writerow(["generation_v3","genome","fitness","points","collisions_rock","collisions_flyer","step_limit"])
            def evaluate(genomes,config):
                nonlocal archive,record
                generation=pop.generation+1
                totals={gid:[] for gid,_ in genomes}
                for ep in range(settings["episodes"]):
                    scores=simulate(genomes,config,settings["seed"]+ep,settings["max_steps"],ui,
                                    {"generation":generation,"ancestry":base,"episode":ep+1,
                                     "episodes":settings["episodes"],"record":max(0,record)*.025,
                                     "history":history[-100:],"species":len(pop.species.species)})
                    for gid,v in scores.items(): totals[gid].append(v)
                for gid,g in genomes:
                    values=totals[gid]
                    g.fitness=statistics.mean(x[0] for x in values)
                    causes=[x[1] for x in values]
                    writer.writerow([generation,gid,g.fitness,g.fitness*.025,causes.count("rock"),causes.count("flyer"),causes.count("límite")])
                f.flush()
                winner=max((g for _,g in genomes),key=lambda g:g.fitness)
                avg=statistics.mean(g.fitness for _,g in genomes)
                if winner.fitness>record:
                    record=winner.fitness
                    archive={"format":"arena-v3-model","genome":copy.deepcopy(winner),"config":config,
                             "generation":generation,"fitness":record,"settings":settings}
                    atomic_pickle(run/"best_genome.pkl",archive)
                history.append({"gen":generation,"best":winner.fitness*.025,"avg":avg*.025,"record":record*.025})
                stagnant=0
                for i in range(len(history)-1,0,-1):
                    if history[i]["record"]>history[i-1]["record"]: break
                    stagnant+=1
                all_causes=[v[1] for vs in totals.values() for v in vs]
                print(f"Fin de partidas: suelo={all_causes.count('rock')} vuelo={all_causes.count('flyer')} límite={all_causes.count('límite')}",flush=True)
                print(f"V3 Gen {generation} | mejor={winner.fitness*.025:.1f} puntos | promedio={avg*.025:.1f} | récord={record*.025:.1f} | especies={len(pop.species.species)} | sin récord={stagnant}",flush=True)
                if stagnant>=20:
                    print("Aviso: estancamiento del récord; NEAT elimina especies estancadas salvo las protegidas.",flush=True)
            if archive: atomic_pickle(run/"best_genome.pkl",archive)
            for _ in range(args.generations):
                pop.run(evaluate,1)
                ckpt={"format":"arena-v3-checkpoint","population":pop,"archive":archive,"record":record,
                      "settings":settings,"history":history,"base":base,"migration":migration,"random":random.getstate()}
                path=run/f"checkpoint-{pop.generation}.pkl"
                atomic_pickle(path,ckpt)
                print(f"Checkpoint: {path}",flush=True)
        if ui:
            ui.publish({**ui.data,"status":"Entrenamiento terminado","history":history[-100:],
                        "record":max(record,0)*.025},force=True)
            print("Entrenamiento finalizado. Ctrl+C para cerrar el panel.",flush=True)
            while True: time.sleep(1)
    except KeyboardInterrupt:
        print("\nDetenido. Los checkpoints completos permanecen guardados.",flush=True)
    finally:
        if ui: ui.close()
if __name__=="__main__": main()

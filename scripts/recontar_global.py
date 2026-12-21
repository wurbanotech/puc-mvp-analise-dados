"""Reconta por ano civil todos os eventos dos centros das tabelas EXP, WBGT 28/30/32.
Uso: python scripts/recontar_global.py
Lê o ZIP em blocos, verifica datas/temperaturas/duplicações, preserva os originais.
"""
import hashlib,io,json,time
from datetime import datetime,timezone
from pathlib import Path
from zipfile import ZipFile
import numpy as np
import pandas as pd
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.populacao_calendario import carregar, completar

ROOT=Path(__file__).resolve().parents[1]
class HashReader(io.RawIOBase):
    def __init__(self,origem):
        self.origem=origem;self.hash=hashlib.sha256()
    def readable(self):return True
    def readinto(self,b):
        data=self.origem.read(len(b));self.hash.update(data);b[:len(data)]=data;return len(data)
def sha(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def write_csv(df,p):
    df.to_csv(p,index=False)
def main():
    start=time.monotonic()
    source=json.loads((ROOT/"dados/fontes/manifesto_nasa.json").read_text(encoding="utf-8"))
    extra=json.loads((ROOT/"dados/fontes/manifesto_sensibilidade.json").read_text(encoding="utf-8"))
    archive=ROOT/"dados/original"/source["arquivo_original"]
    assert sha(archive)==source["sha256"]
    out=ROOT/"dados/recontagem_global";out.mkdir(exist_ok=True)
    dates=pd.date_range("1983-01-01","2016-12-31")
    textdates=dates.strftime("%Y.%m.%d").tolist()
    lookup={s:i for i,s in enumerate(textdates)}
    # Uma representação canônica permite verificar cada data sem executar textos.
    canonical=", ".join("'"+s+"'" for s in textdates)
    yearvec=dates.year.to_numpy()
    ranges={y:np.flatnonzero(yearvec==y) for y in range(1983,2017)}
    dateref={**source["extraidos"],**extra["extraidos"]}
    tables={};grids={};man=[];crossings=[]
    populacao,meta_pop=carregar(ROOT)
    with ZipFile(archive) as z:
        for t in [28,30,32]:
            fname=f"wbgtmax{t}_EXP.csv"
            rawpath=ROOT/"dados/nasa"/fname
            assert sha(rawpath)==dateref[fname]["sha256"]
            exp=pd.read_csv(rawpath,usecols=["ID_HDC_G0","year","UC_NM_MN","CTR_MN_NM",
                               "tot_days","P","people_days","P1983","P2016"])
            ids=np.sort(exp.ID_HDC_G0.unique())
            assert len(exp)==len(ids)*34 and not exp.duplicated(["ID_HDC_G0","year"]).any()
            pos={v:i for i,v in enumerate(ids)}
            daily=np.zeros((len(ids),len(dates)),dtype=np.bool_)
            bystart=np.zeros((len(ids),34),dtype=np.int32)
            uid_seen=set();total=used=outside=transfers=0
            member=f"wbgtmax{t}-tabular/wbgtmax{t}_STATS.csv"
            info=z.getinfo(member)
            last=time.monotonic()
            with z.open(member) as raw:
                hr=HashReader(raw)
                with io.BufferedReader(hr) as stream:
                    cols=["ID_HDC_G0","year","duration","event_dates","tmax","UID"]
                    for chunk in pd.read_csv(stream,chunksize=10000,usecols=cols):
                        total+=len(chunk)
                        for row in chunk[cols].itertuples(index=False,name=None):
                            ident,year,duration,ds,ts,uid=row
                            if ident not in pos:
                                outside+=1;continue
                            p=pos[ident];used+=1
                            assert isinstance(ds,str) and ds[0]=="[" and ds[-1]=="]"
                            lo=lookup[ds[2:12]];hi=lookup[ds[-12:-2]]
                            assert hi-lo+1==duration and yearvec[lo]==year
                            assert ds=="["+canonical[14*lo:14*hi+12]+"]",f"Datas não contínuas: {uid}"
                            temps=np.fromstring(ts[1:-1],sep=",")
                            assert len(temps)==duration and np.isfinite(temps).all() and (temps>t).all()
                            assert uid not in uid_seen;uid_seen.add(uid)
                            assert not daily[p,lo:hi+1].any(),f"Dia duplicado: {ident}, {uid}"
                            daily[p,lo:hi+1]=True
                            bystart[p,year-1983]+=duration
                            if yearvec[hi]!=year:
                                displaced=hi-ranges[year][-1]
                                transfers+=displaced
                                crossings.append({"limiar":t,"ID_HDC_G0":ident,"UID":uid,"ano_inicio":year,
                                                  "inicio":textdates[lo],"fim":textdates[hi],
                                                  "duracao":duration,"dias_fora_ano_inicio":displaced})
                        if time.monotonic()-last>25:
                            print(f"{t} °C: {total:,} eventos lidos.",flush=True);last=time.monotonic()
                    stream.read()
            # O hash inclui o membro completo, mesmo para IDs ausentes da tabela EXP.
            counts=np.column_stack([daily[:,ranges[y]].sum(axis=1) for y in range(1983,2017)])
            panel=exp.sort_values(["ID_HDC_G0","year"]).reset_index(drop=True)
            assert np.array_equal(panel.ID_HDC_G0,np.repeat(ids,34))
            assert np.array_equal(panel.year,np.tile(np.arange(1983,2017),len(ids)))
            assert np.array_equal(bystart.ravel(),panel.tot_days.to_numpy())
            assert np.array_equal(bystart.sum(axis=1),counts.sum(axis=1))
            panel["dias_calendario"]=counts.ravel()
            panel["exposicao_calendario"]=panel.dias_calendario*panel.P
            panel.loc[panel.dias_calendario.eq(0),"exposicao_calendario"]=0.
            panel["delta_dias"]=panel.dias_calendario-panel.tot_days
            panel["limiar"]=t
            missing=int((panel.dias_calendario.gt(0)&panel.P.isna()).sum())
            # Se faltar população em um ano agora positivo, buscar fonte demográfica antes de encerrar.
            print(f"{t} °C: {used:,} eventos usados, {missing} populações necessárias ausentes.",flush=True)
            panel,recuperadas=completar(panel,populacao)
            path=out/f"wbgtmax{t}_anual_calendario.csv";write_csv(panel,path)
            packed=out/f"wbgtmax{t}_datas_validacao.npz"
            np.savez_compressed(packed,ids=ids,inicio="1983-01-01",dias=len(dates),
                                packed=np.packbits(daily,axis=1,bitorder="little"))
            summary={"limiar":t,"centros":len(ids),"linhas":len(panel),"eventos_lidos":total,
                     "eventos_utilizados":used,"eventos_fora_painel":outside,
                     "eventos_entre_anos":sum(c["limiar"]==t for c in crossings),
                     "dias_realocados":int(transfers),"linhas_anuais_alteradas":int(panel.delta_dias.ne(0).sum()),
                     "centros_alterados":int(panel.loc[panel.delta_dias.ne(0),"ID_HDC_G0"].nunique()),
                     "populacoes_ausentes_em_anos_positivos":0,"populacoes_recuperadas":recuperadas,
                     "csv":path.name,"sha256_csv":sha(path),"datas":packed.name,"sha256_datas":sha(packed),
                     "membro_stats":member,"bytes_stats":info.file_size,"crc32_stats":f"{info.CRC:08x}",
                     "sha256_stats":hr.hash.hexdigest(),"sha256_exp":dateref[fname]["sha256"]}
            man.append(summary);tables[t]=panel;grids[t]=(ids,daily)
            del uid_seen
    for a,b in [(28,30),(30,32)]:
        ids_a,da=grids[a];ids_b,db=grids[b]
        assert np.isin(ids_b,ids_a).all()
        assert not (db & ~da[np.searchsorted(ids_a,ids_b)]).any(),f"Datas não aninhadas em {a}/{b}"
    recuperadas=pd.concat([df.loc[df.populacao_recuperada] for df in tables.values()],ignore_index=True)
    write_csv(recuperadas,out/"populacoes_recuperadas.csv")
    cross=pd.DataFrame(crossings)
    p=out/"eventos_entre_anos.csv";write_csv(cross,p)
    manifest={"doi":source["doi"],"fonte":source["fonte"],"sha256_zip":source["sha256"],
              "periodo":[1983,2016],"regra":"Cada data única de evento conta no seu ano civil.",
              "escopo":"Todos os IDs das tabelas EXP do respectivo limiar. IDs de STATS ausentes de EXP contabilizados separadamente.",
              "sha256_populacoes_recuperadas":sha(out/"populacoes_recuperadas.csv"),
              "populacao_autores":meta_pop,"limiares":man,"eventos_cruzados_csv":p.name,"sha256_eventos_cruzados":sha(p),
              "datas_unicas_continuas_e_limiares_verificados":True,"datas_aninhadas_entre_limiares":True,
              "duracao_por_ano_inicio_reproduz_EXP":True,"totais_dias_por_cidade_preservados":True,
              "populacao_completa_para_recalculo":all(x["populacoes_ausentes_em_anos_positivos"]==0 for x in man),
              "gerado_utc":datetime.now(timezone.utc).isoformat()}
    p=ROOT/"dados/fontes/manifesto_recontagem_global.json"
    p.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(man,ensure_ascii=False),flush=True)
    print(f"Tempo: {time.monotonic()-start:.1f}s.",flush=True)
    assert manifest["populacao_completa_para_recalculo"],"Resolver populações ausentes antes de analisar exposição."
if __name__=="__main__":main()

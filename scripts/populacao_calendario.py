"""Completa somente populações necessárias, a partir da série publicada pelos autores."""
import hashlib,json
from pathlib import Path
import numpy as np
import pandas as pd

def carregar(base):
    base=Path(base)
    m=json.loads((base/"dados/fontes/manifesto_populacao_autores.json").read_text(encoding="utf-8"))
    p=base/"dados/nasa/GHS-UCDB-Interp.csv"
    with p.open("rb") as f:assert hashlib.file_digest(f,"sha256").hexdigest()==m["sha256"]
    df=pd.read_csv(p).set_index("ID_HDC_G0")
    assert df.index.is_unique
    return df,m

def completar(painel,pop):
    esperado=np.empty(len(painel))
    for ano in range(1983,2017):
        mask=painel.year.eq(ano)
        esperado[mask]=pop[f"P{ano}"].reindex(painel.loc[mask,"ID_HDC_G0"]).to_numpy()
    conhecido=painel.P.notna()
    assert np.allclose(painel.loc[conhecido,"P"],esperado[conhecido],rtol=0,atol=1e-6)
    precisa=painel.dias_calendario.gt(0)&painel.P.isna()
    assert np.isfinite(esperado[precisa]).all() and (esperado[precisa]>0).all()
    painel["populacao_calculo"]=painel.P.copy()
    painel.loc[precisa,"populacao_calculo"]=esperado[precisa]
    painel["populacao_recuperada"]=precisa
    painel["exposicao_calendario"]=0.0
    positivos=painel.dias_calendario.gt(0)
    painel.loc[positivos,"exposicao_calendario"]=(
        painel.loc[positivos,"dias_calendario"]*painel.loc[positivos,"populacao_calculo"])
    assert np.isfinite(painel.exposicao_calendario).all()
    return painel,int(precisa.sum())

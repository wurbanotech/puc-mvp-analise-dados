"""Obtém a população publicada pelos autores, verificando a versão pelo hash Git."""
import hashlib,json,urllib.request
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
URL="https://raw.githubusercontent.com/ecohydro/GlobalUrbanHeat/main/GHS-UCDB-Interp.csv"
BLOB_SHA="d9b4d4424ef0f681071445f74277733341ce1bce"
def main():
    p=ROOT/"dados/nasa/GHS-UCDB-Interp.csv"
    data=p.read_bytes() if p.exists() else urllib.request.urlopen(URL,timeout=60).read()
    gitsha=hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()
    assert gitsha==BLOB_SHA, "O arquivo mudou; confira a nova versão antes de usar."
    if not p.exists():p.write_bytes(data)
    m={"url":URL,"blob_sha":gitsha,"sha256":hashlib.sha256(data).hexdigest(),"bytes":len(data),
       "consulta_utc":datetime.now(timezone.utc).isoformat(),
       "uso":"População anual dos mesmos autores, para anos com dias recontados mas população ausente no EXP."}
    dest=ROOT/"dados/fontes/manifesto_populacao_autores.json"
    if dest.exists():
        antigo=json.loads(dest.read_text(encoding="utf-8"))
        assert antigo["sha256"]==m["sha256"] and antigo["blob_sha"]==gitsha
    else:dest.write_text(json.dumps(m,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("População dos autores conferida pela versão e pelo SHA-256.")
if __name__=="__main__":main()

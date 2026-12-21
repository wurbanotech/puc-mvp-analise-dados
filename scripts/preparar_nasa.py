"""Instala o ZIP oficial da NASA e extrai apenas os CSVs e a documentação usados.
Exemplo: python scripts/preparar_nasa.py "C:/caminho/sdei-high-res-daily-uhe-1983-2016-csv-json.zip"
"""
import argparse
import hashlib
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path
from zipfile import ZipFile

BASE = Path(__file__).resolve().parents[1]
NOME = "sdei-high-res-daily-uhe-1983-2016-csv-json.zip"
MEMBROS = [
    "wbgtmax30-tabular/wbgtmax30_TREND_ALL.csv",
    "wbgtmax30-tabular/wbgtmax30_EXP.csv",
    "sdei-high-res-daily-uhe-1983-2016-readme-csv-json-shp.txt",
    "sdei-high-res-daily-uhe-1983-2016-readme.txt",
]

def checksum(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def main(entrada):
    original = BASE / "dados" / "original" / NOME
    destino = BASE / "dados" / "nasa"
    for pasta in [original.parent, destino, BASE / "dados" / "fontes"]:
        pasta.mkdir(parents=True, exist_ok=True)
    if entrada.resolve() != original.resolve():
        if not original.exists():
            with entrada.open("rb") as i, original.open("xb") as o:
                shutil.copyfileobj(i, o, 2**20)
        if checksum(entrada) != checksum(original):
            raise ValueError("A cópia do arquivo difere da origem.")
    registros = {}
    with ZipFile(original) as z:
        for nome in MEMBROS:
            info = z.getinfo(nome)
            arquivo = destino / Path(nome).name
            with z.open(info) as membro:
                # A leitura completa também verifica o CRC registrado no diretório do ZIP.
                if arquivo.exists():
                    if hashlib.file_digest(membro, "sha256").hexdigest() != checksum(arquivo):
                        raise ValueError(f"Cópia anterior diferente: {arquivo}")
                else:
                    with arquivo.open("xb") as f:
                        shutil.copyfileobj(membro, f, 2**20)
            registros[arquivo.name] = {"membro":nome, "bytes":info.file_size,
                                       "crc32":f"{info.CRC:08x}", "sha256":checksum(arquivo)}
    granules = json.loads((BASE / "dados/fontes/nasa_arquivos.json").read_text(encoding="utf-8"))
    urls = [u["URL"] for g in granules for u in g["umm"].get("RelatedUrls", []) if u["URL"].endswith("/" + NOME)]
    assert urls, "ZIP ausente do catálogo CMR."
    dados = {"doi":"10.7927/fq7g-ny13", "fonte":urls[0], "licenca":"CC BY 4.0",
             "arquivo_original":NOME,"bytes":original.stat().st_size, "sha256":checksum(original),
             "extraidos":registros}
    manifesto = BASE / "dados/fontes/manifesto_nasa.json"
    if manifesto.exists():
        antigo = json.loads(manifesto.read_text(encoding="utf-8"))
        if any(antigo[k] != v for k,v in dados.items()):
            raise ValueError("Manifesto existente diverge da nova extração.")
    else:
        dados["captura_utc"] = datetime.now(timezone.utc).isoformat()
        with manifesto.open("x", encoding="utf-8") as f:
            json.dump(dados, f, indent=2, ensure_ascii=False)
            f.write("\n")
    print(f"ZIP: {original.stat().st_size:,} bytes. {len(registros)} arquivos conferidos.")

if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("zip", type=Path)
    main(args.parse_args().zip)

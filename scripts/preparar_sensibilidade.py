"""Extrai os dados de WBGT 28 e 32 do ZIP original, sem alterar a captura de 30.
Uso: python scripts/preparar_sensibilidade.py
"""
import hashlib
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path
from zipfile import ZipFile

BASE = Path(__file__).resolve().parents[1]

def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def main():
    metadir = BASE / "dados/fontes"
    original = json.loads((metadir / "manifesto_nasa.json").read_text(encoding="utf-8"))
    arquivo = BASE / "dados/original" / original["arquivo_original"]
    assert sha(arquivo) == original["sha256"], "O ZIP diverge da captura original."
    pasta = BASE / "dados/nasa"
    registros = {}
    with ZipFile(arquivo) as z:
        for limiar in [28, 32]:
            for tipo in ["EXP", "TREND_ALL"]:
                nome = f"wbgtmax{limiar}_{tipo}.csv"
                membro = f"wbgtmax{limiar}-tabular/{nome}"
                info = z.getinfo(membro)
                dest = pasta / nome
                with z.open(info) as f:
                    if dest.exists():
                        assert hashlib.file_digest(f, "sha256").hexdigest() == sha(dest), nome
                    else:
                        with dest.open("xb") as o:
                            shutil.copyfileobj(f, o, 2**20)
                registros[nome] = {"membro":membro, "bytes":info.file_size, "crc32":f"{info.CRC:08x}",
                                    "sha256":sha(dest)}
    meta = {"fonte":original["fonte"], "doi":original["doi"], "sha256_zip":original["sha256"],
            "extraidos":registros}
    dest = metadir / "manifesto_sensibilidade.json"
    if dest.exists():
        antigo = json.loads(dest.read_text(encoding="utf-8"))
        assert all(antigo[k] == v for k,v in meta.items()), "A captura mudou."
    else:
        meta["extraido_utc"] = datetime.now(timezone.utc).isoformat()
        with dest.open("x", encoding="utf-8") as f:
            json.dump(meta, f, indent=2, ensure_ascii=False)
            f.write("\n")
    print("Quatro CSVs extraídos; SHA-256 e CRC conferidos.")

if __name__ == "__main__":
    main()

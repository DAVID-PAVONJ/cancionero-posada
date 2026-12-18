"""Prueba que acomodo.js y acomodo.py den el mismo resultado (textos inventados en tools/pruebas)."""
import json, pathlib, subprocess, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from acomodo import acomodar
R = pathlib.Path(__file__).resolve().parent.parent
ok = True
for f in sorted((R / "tools/pruebas").glob("*.txt")):
    t = f.read_text(encoding="utf-8")
    py, rp = acomodar(t)
    js = json.loads(subprocess.run(["node", "-e", "const A=require(process.argv[1]);const r=A.acomodar(require('fs').readFileSync(process.argv[2],'utf8'));process.stdout.write(JSON.stringify(r))", str(R / "acomodo.js"), str(f)], capture_output=True, text=True, check=True).stdout)
    igual = js["texto"] == py and js["reporte"] == rp
    ok &= igual
    print(("OK   " if igual else "DIFERENTE ") + f.name, rp)
    if not igual:
        print("--- JS ---\n" + js["texto"] + "\n--- PY ---\n" + py)
sys.exit(0 if ok else 1)

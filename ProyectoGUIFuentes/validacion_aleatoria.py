"""
Validación aleatoria del modelo MinPol: contraste MiniZinc vs. fuerza bruta.

Proyecto II - Análisis de Algoritmos II (Universidad del Valle)

Qué hace
--------
Genera 10 instancias pequeñas aleatorias (semilla fija, resultados
reproducibles), algunas con los valores de opinión ``v`` en orden ascendente
y otras en orden arbitrario. Para cada instancia:

1. Calcula el óptimo por enumeración exhaustiva (fuerza bruta sobre todas
   las matrices de traslados factibles, factibilidad y polarización
   recalculadas con ``modelo.py``).
2. Resuelve la misma instancia con ``Proyecto.mzn`` mediante MiniZinc
   (solver CBC) y compara el valor objetivo.
3. Incluye además un caso borde explícito con ``m = 1``.

Uso
---
    python validacion_aleatoria.py

Requiere MiniZinc en el PATH (o en una ruta estándar de Windows) y los
módulos ``modelo.py`` / ``archivos.py`` / ``solvers.py`` de esta carpeta.
La salida se imprime en consola; el archivo
``validacion_aleatoria_resultados.txt`` guarda la corrida registrada.

Limitaciones: la fuerza bruta es exponencial, por lo que solo sirve para
instancias pequeñas (``m <= 4``). Es una verificación de contraste, no una
prueba general de optimalidad del modelo.

Código de salida: 0 si todos los casos coinciden, 1 si alguno falla,
2 si no se encuentra MiniZinc.
"""

from __future__ import annotations

from itertools import product
import random
import re
import subprocess
import sys
import tempfile
from pathlib import Path

# Resuelve los módulos hermanos sin importar el directorio de ejecución
DIRECTORIO_FUENTES = Path(__file__).resolve().parent
if str(DIRECTORIO_FUENTES) not in sys.path:
    sys.path.insert(0, str(DIRECTORIO_FUENTES))

from archivos import generar_archivo_dzn
from modelo import InstanciaMinPol, calcular_polarizacion
from solvers import buscar_ejecutable_minizinc

RUTA_MODELO = DIRECTORIO_FUENTES.parent / "Proyecto.mzn"
SEMILLA = 7


def generar_composiciones(total: int, partes: int):
    """Genera todas las tuplas de ``partes`` enteros no negativos que suman ``total``."""
    if partes == 1:
        yield (total,)
        return
    for valor in range(total + 1):
        for resto in generar_composiciones(total - valor, partes - 1):
            yield (valor,) + resto


def polarizacion_optima_fuerza_bruta(instancia: InstanciaMinPol):
    """Óptimo exacto por enumeración de todas las matrices de traslados factibles."""
    m = instancia.m
    costos_unit = instancia.matriz_costos_unitarios()
    opciones = [list(generar_composiciones(pi, m)) for pi in instancia.p]
    mejor = None
    for filas in product(*opciones):
        costo = sum(costos_unit[i][j] * filas[i][j] for i in range(m) for j in range(m))
        if costo > instancia.ct + 1e-9:
            continue
        movimientos = sum(abs(j - i) * filas[i][j] for i in range(m) for j in range(m))
        if movimientos > instancia.max_movs:
            continue
        p_final = [sum(filas[i][j] for i in range(m)) for j in range(m)]
        polarizacion = calcular_polarizacion(p_final, instancia.v)
        if mejor is None or polarizacion < mejor - 1e-9:
            mejor = polarizacion
    return mejor


def polarizacion_con_minizinc(instancia: InstanciaMinPol, ejecutable: str, carpeta_tmp: Path):
    """Resuelve la instancia con Proyecto.mzn (CBC) y devuelve (valor, error)."""
    ruta_dzn = carpeta_tmp / "validacion.dzn"
    generar_archivo_dzn(instancia, ruta_dzn)
    proceso = subprocess.run(
        [ejecutable, "--solver", "cbc", str(RUTA_MODELO), str(ruta_dzn)],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    if proceso.returncode != 0:
        return None, (proceso.stderr.strip() or proceso.stdout.strip())[-200:]
    coincidencia = re.search(r"Polarizacion optima:\s*([-\d.eE+]+)", proceso.stdout)
    if coincidencia is None:
        return None, "la salida de MiniZinc no contiene 'Polarizacion optima'"
    return float(coincidencia.group(1)), ""


def generar_instancia_aleatoria(numero_caso: int) -> InstanciaMinPol:
    """Instancia pequeña reproducible (misma secuencia de llamadas aleatorias)."""
    m = random.choice([2, 3, 3, 4])
    p = [random.randint(0, 4) for _ in range(m)]
    if sum(p) == 0:
        p[0] = 2
    n = sum(p)
    valores_posibles = [0, 0.1, 0.25, 0.4, 0.5, 0.65, 0.8, 1.0]
    if numero_caso % 2 == 0:
        v = sorted(random.sample(valores_posibles, k=m))
    else:
        v = random.sample(valores_posibles, k=m)
    ce = [random.randint(0, 3) for _ in range(m)]
    c = [[0 if i == j else random.randint(0, 5) for j in range(m)] for i in range(m)]
    ct = random.randint(3, 25)
    max_movs = random.randint(1, 12)
    return InstanciaMinPol(
        n=n,
        m=m,
        p=p,
        v=[float(x) for x in v],
        ce=[float(x) for x in ce],
        c=[[float(x) for x in fila] for fila in c],
        ct=float(ct),
        max_movs=max_movs,
    )


def main() -> int:
    print("Validación aleatoria MinPol: MiniZinc (Proyecto.mzn/CBC) vs. fuerza bruta")
    print(f"Semilla aleatoria: {SEMILLA} (resultados reproducibles)")
    print()

    ejecutable = buscar_ejecutable_minizinc() or shutil_which_minizinc()
    if ejecutable is None:
        print("ERROR: no se encontró MiniZinc en el PATH ni en rutas estándar de Windows.")
        return 2

    fallas = 0
    random.seed(SEMILLA)
    with tempfile.TemporaryDirectory(prefix="minpol_validacion_") as carpeta:
        carpeta_tmp = Path(carpeta)
        for numero_caso in range(10):
            instancia = generar_instancia_aleatoria(numero_caso)
            esperado = polarizacion_optima_fuerza_bruta(instancia)
            obtenido, error = polarizacion_con_minizinc(instancia, ejecutable, carpeta_tmp)
            coincide = (esperado is None and obtenido is None) or (
                esperado is not None
                and obtenido is not None
                and abs(esperado - obtenido) < 1e-4
            )
            if not coincide:
                fallas += 1
            detalle = "" if coincide else f"  FALLA ({error})"
            print(
                f"caso{numero_caso} m={instancia.m} n={instancia.n} "
                f"v={instancia.v} fuerza_bruta={esperado} modelo={obtenido} "
                f"{'OK' if coincide else 'FALLA'}{detalle}"
            )

        borde = InstanciaMinPol(
            n=5, m=1, p=[5], v=[0.7], ce=[1.0], c=[[0.0]], ct=10.0, max_movs=3
        )
        esperado_borde = polarizacion_optima_fuerza_bruta(borde)
        obtenido_borde, error_borde = polarizacion_con_minizinc(
            borde, ejecutable, carpeta_tmp
        )
        coincide_borde = (
            esperado_borde is not None
            and obtenido_borde is not None
            and abs(esperado_borde - obtenido_borde) < 1e-4
        )
        if not coincide_borde:
            fallas += 1
        print(
            f"borde m=1 fuerza_bruta={esperado_borde} modelo={obtenido_borde} "
            f"{'OK' if coincide_borde else 'FALLA'}"
            + ("" if coincide_borde else f"  FALLA ({error_borde})")
        )

    print()
    print(f"Resumen: 10 casos aleatorios + 1 caso borde (m=1); fallas = {fallas}")
    return 1 if fallas else 0


def shutil_which_minizinc():
    import shutil

    return shutil.which("minizinc")


if __name__ == "__main__":
    raise SystemExit(main())

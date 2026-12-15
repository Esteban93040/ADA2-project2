"""
Punto de entrada principal de la aplicación MinPol (GUI y CLI).
Proyecto II - Análisis de Algoritmos II (Universidad del Valle).

Uso:
- Modo GUI (por defecto):        python main.py
- Modo consola con MiniZinc:    python main.py --cli DatosProyecto/ejemplo_2_4.mpl
- Modo consola con SciPy:       python main.py --cli DatosProyecto/ejemplo_2_4.mpl --scipy
"""

from __future__ import annotations

import argparse
from pathlib import Path
import sys
import tkinter as tk

# Asegura resolución de módulos hermanos sin importar el directorio de ejecución
DIRECTORIO_FUENTES = Path(__file__).resolve().parent
if str(DIRECTORIO_FUENTES) not in sys.path:
    sys.path.insert(0, str(DIRECTORIO_FUENTES))

from archivos import (
    RUTA_DZN_DEFECTO,
    RUTA_MODELO_DEFECTO,
    generar_archivo_dzn,
    leer_archivo_mpl,
)
from gui import MinPolGUI
from modelo import formatear_resultado_texto
from solvers import ejecutar_minizinc, resolver_minpol_scipy


def main() -> None:
    parser = argparse.ArgumentParser(description="Gestor y GUI para el proyecto MinPol.")
    parser.add_argument(
        "--cli", type=Path, help="Ejecuta en modo consola sobre un archivo .mpl."
    )
    parser.add_argument(
        "--solver", default="cbc", help="Solver de MiniZinc a utilizar (defecto: cbc)."
    )
    parser.add_argument(
        "--scipy",
        action="store_true",
        help="Usa el solver de referencia en Python (SciPy) en lugar de MiniZinc.",
    )
    args = parser.parse_args()

    if args.cli:
        instancia = leer_archivo_mpl(args.cli)
        ruta_dzn = generar_archivo_dzn(instancia, RUTA_DZN_DEFECTO)
        print(f"Generado: {ruta_dzn}")
        if args.scipy:
            res = resolver_minpol_scipy(instancia)
            print(formatear_resultado_texto(res, instancia))
        else:
            exito, salida, tiempo_ms = ejecutar_minizinc(
                RUTA_MODELO_DEFECTO, ruta_dzn, solver=args.solver
            )
            print(f"Tiempo MiniZinc ({args.solver}): {tiempo_ms:.2f} ms")
            print(salida)
            if not exito:
                raise SystemExit(1)
        return

    root = tk.Tk()
    MinPolGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
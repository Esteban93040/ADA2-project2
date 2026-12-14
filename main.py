"""
Aplicación MinPol (Minimizar la Polarización presente en una Población).
Proyecto II - Análisis de Algoritmos II (Universidad del Valle).

Este módulo implementa de forma explícita y modular:
1. Lectura y validación de instancias en formato `.mpl` (Sección 3.1 del enunciado).
2. Conversión automática al formato `.dzn` (`DatosProyecto.dzn`) para MiniZinc.
3. Ejecución del modelo genérico `Proyecto.mzn` mediante la CLI de MiniZinc.
4. Interfaz gráfica (GUI) en Tkinter para cargar/editar instancias, generar
   `DatosProyecto.dzn`, ejecutar `Proyecto.mzn` y visualizar la solución.
5. Solver de referencia opcional en Python (`scipy.optimize.milp`) con la
   formulación MILP y linealización de McCormick documentadas paso a paso.

Uso:
    - Modo GUI (por defecto):        python main.py
    - Modo consola con MiniZinc:    python main.py --cli DatosProyecto/ejemplo_2_4.mpl
    - Modo consola con SciPy:       python main.py --cli DatosProyecto/ejemplo_2_4.mpl --scipy
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
import shutil
import subprocess
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext
from typing import Any


RUTA_MODELO_DEFECTO = Path("Proyecto.mzn")
RUTA_DZN_DEFECTO = Path("DatosProyecto.dzn")
RUTA_EJEMPLO_DEFECTO = Path("DatosProyecto/ejemplo_2_4.mpl")


@dataclass
class InstanciaMinPol:
    """Representa una instancia válida del problema MinPol según la Sección 2.3 y 3.1."""

    n: int                  # Número total de personas en la población
    m: int                  # Número de opiniones posibles (1..m)
    p: list[int]            # Población inicial por cada opinión i (sum(p) == n)
    v: list[float]          # Valor real de cada opinión i en [0, 1]
    ce: list[float]         # Costo extra por mover personas hacia opinión i si p[i] == 0
    c: list[list[float]]    # Matriz m x m con costo base c[i][j] de mover de i a j
    ct: float               # Presupuesto máximo permitido (costo total)
    max_movs: int           # Número máximo de movimientos permitidos

    def validar(self) -> None:
        """Verifica que dimensiones, rangos y conservación inicial sean consistentes."""
        if self.n <= 0 or self.m <= 0:
            raise ValueError("n y m deben ser enteros positivos.")
        if len(self.p) != self.m or len(self.v) != self.m or len(self.ce) != self.m:
            raise ValueError("Los vectores p, v y ce deben tener longitud m.")
        if sum(self.p) != self.n:
            raise ValueError(
                f"La suma de p ({sum(self.p)}) debe ser igual a n ({self.n})."
            )
        if any(pi < 0 for pi in self.p):
            raise ValueError("Ningún valor en p puede ser negativo.")
        if len(self.c) != self.m or any(len(fila) != self.m for fila in self.c):
            raise ValueError("La matriz de costos c debe tener dimensiones m x m.")
        if self.ct < 0 or self.max_movs < 0:
            raise ValueError("ct y maxM deben ser no negativos.")


def parsear_texto_mpl(contenido: str) -> InstanciaMinPol:
    """
    Parsea el texto de un archivo `.mpl` (Sección 3.1):
        Línea 1: n
        Línea 2: m
        Línea 3: p_1, p_2, ..., p_m
        Línea 4: v_1, v_2, ..., v_m
        Línea 5: ce_1, ce_2, ..., ce_m
        Líneas 6..(5+m): matriz c_{i,j} fila por fila
        Línea 6+m: ct
        Línea 7+m: maxM
    """
    lineas = [linea.strip() for linea in contenido.splitlines() if linea.strip()]
    if len(lineas) < 7:
        raise ValueError("El archivo .mpl no tiene suficientes líneas.")

    n = int(lineas[0])
    m = int(lineas[1])
    esperadas = 7 + m
    if len(lineas) != esperadas:
        raise ValueError(
            f"Se esperaban {esperadas} líneas no vacías para m={m}, pero hay {len(lineas)}."
        )

    p = [int(x.strip()) for x in lineas[2].split(",")]
    v = [float(x.strip()) for x in lineas[3].split(",")]
    ce = [float(x.strip()) for x in lineas[4].split(",")]
    c = [[float(x.strip()) for x in lineas[5 + i].split(",")] for i in range(m)]
    ct = float(lineas[5 + m])
    max_movs = int(float(lineas[6 + m]))

    instancia = InstanciaMinPol(n=n, m=m, p=p, v=v, ce=ce, c=c, ct=ct, max_movs=max_movs)
    instancia.validar()
    return instancia


def leer_archivo_mpl(ruta_archivo: Path) -> InstanciaMinPol:
    """Lee y valida un archivo `.mpl` desde disco."""
    contenido = ruta_archivo.read_text(encoding="utf-8")
    return parsear_texto_mpl(contenido)


def generar_archivo_dzn(instancia: InstanciaMinPol, ruta_dzn: Path = RUTA_DZN_DEFECTO) -> Path:
    """
    Convierte una `InstanciaMinPol` al formato `.dzn` esperado por `Proyecto.mzn`.
    """
    instancia.validar()

    filas_c = " |\n    ".join(", ".join(f"{val:g}" for val in fila) for fila in instancia.c)
    contenido_dzn = (
        f"n = {instancia.n};\n"
        f"m = {instancia.m};\n"
        f"p = [{', '.join(str(x) for x in instancia.p)}];\n"
        f"v = [{', '.join(f'{x:g}' for x in instancia.v)}];\n"
        f"ce = [{', '.join(f'{x:g}' for x in instancia.ce)}];\n"
        f"c = [|\n    {filas_c}\n|];\n"
        f"ct = {instancia.ct:g};\n"
        f"maxM = {instancia.max_movs};\n"
    )
    ruta_dzn.write_text(contenido_dzn, encoding="utf-8")
    return ruta_dzn


def ejecutar_minizinc(
    ruta_modelo: Path = RUTA_MODELO_DEFECTO,
    ruta_dzn: Path = RUTA_DZN_DEFECTO,
    solver: str = "cbc",
) -> tuple[bool, str]:
    """
    Ejecuta el modelo genérico `Proyecto.mzn` con `DatosProyecto.dzn` usando la CLI de MiniZinc.

    Retorna:
        (exito, salida_texto)
    """
    if not ruta_modelo.exists():
        return False, f"No se encontró el modelo MiniZinc en: {ruta_modelo.resolve()}"
    if not ruta_dzn.exists():
        return False, f"No se encontró el archivo de datos en: {ruta_dzn.resolve()}"

    ejecutable = shutil.which("minizinc")
    if ejecutable is None:
        return (
            False,
            "No se encontró el comando 'minizinc' en el PATH del sistema.\n"
            "Instale MiniZinc (con solver CBC/HiGHS) o agréguelo al PATH para ejecutar Proyecto.mzn.",
        )

    comando = [ejecutable, "--solver", solver, str(ruta_modelo), str(ruta_dzn)]
    proceso = subprocess.run(comando, capture_output=True, text=True, check=False)
    if proceso.returncode != 0:
        detalle = proceso.stderr.strip() or proceso.stdout.strip()
        return False, f"Error al ejecutar MiniZinc (código {proceso.returncode}):\n{detalle}"

    return True, proceso.stdout.strip()


def resolver_minpol_scipy(instancia: InstanciaMinPol) -> dict[str, Any]:
    """
    Solver de referencia en Python (`scipy.optimize.milp`) que replica exactamente
    el modelo MILP de `Proyecto.mzn`.

    Explicación matemática explícita del modelo:
    --------------------------------------------
    1. Ordenamiento por valor de opinión `v_i`:
       Para calcular la mediana mediante suma acumulada de población, las opiniones
       deben estar ordenadas de menor a mayor según `v_i`. Guardamos `orden = argsort(v)`
       para poder restaurar el orden original al final y para calcular los movimientos
       `|orden[j] - orden[i]|` usando los índices originales.

    2. Costo unitario de traslado `costo_unit[i, j]`:
       Mover 1 persona desde la opinión `i` a la opinión `j` (`i != j`) cuesta:
           c[i, j] * (1 + p[i] / n) + (ce[j] si p[j] == 0, en otro caso 0)

    3. Variables de decisión (todas indexadas sobre el orden creciente de `v`):
       - x[i, j] >= 0 (entera): personas trasladadas de opinión `i` a `j`.
       - p'[j] >= 0 (entera): población final en la opinión `j`.
       - y[k] in {0, 1} (binaria): vale 1 si la mediana cae en la opinión `k`.
       - z[j, k] >= 0 (continua): variable auxiliar de McCormick que representa `p'[j] * y[k]`.

    4. Caracterización lineal de la mediana (R5, R6, R7):
       Sea H = (n // 2) + 1 la posición de la mediana.
       (Nota: cuando n es par, cualquier valor entre las posiciones n/2 y n/2 + 1
       minimiza la suma de distancias absolutas sum(p'_j * |v_j - mu|), por lo que
       tomar H = n/2 + 1 alcanza exactamente el mismo óptimo).
       - R5: sum_k y[k] == 1  (exactamente una opinión es la mediana).
       - R6: sum_{j=0..k} p'[j] >= H * y[k]
             Si y[k] == 1, la población acumulada hasta k alcanza al menos H.
       - R7: sum_{j=0..k-1} p'[j] <= (H - 1) + n * (1 - y[k])   (para k >= 1)
             Si y[k] == 1, la población estrictamente anterior a k es a lo sumo H - 1.

    5. Linealización de McCormick para z[j, k] = p'[j] * y[k] (R8):
       Como p'[j] * y[k] es no lineal, usamos 0 <= p'[j] <= n e y[k] in {0, 1}:
       - z[j, k] <= n * y[k]                 (si y[k] == 0, fuerza z[j, k] = 0)
       - z[j, k] <= p'[j]                    (cota superior cuando y[k] == 1)
       - z[j, k] >= p'[j] - n * (1 - y[k])   (cota inferior cuando y[k] == 1)
       Así, si y[k] == 1 entonces z[j, k] == p'[j], y si y[k] == 0 entonces z[j, k] == 0.

    6. Función objetivo:
       Minimizar sum_{j, k} |v[j] - v[k]| * z[j, k] = sum_j p'[j] * |v[j] - v_mediana|.
    """
    try:
        import numpy as np
        from scipy.optimize import Bounds, LinearConstraint, milp
    except ImportError as exc:
        raise RuntimeError(
            "Para usar el solver de referencia en Python instale numpy y scipy "
            "(pip install -r requirements.txt)."
        ) from exc

    instancia.validar()
    n = instancia.n
    m = instancia.m

    # Ordenar internamente por v_i creciente
    orden = np.argsort(np.array(instancia.v, dtype=float))
    p = np.array(instancia.p, dtype=int)[orden]
    v = np.array(instancia.v, dtype=float)[orden]
    ce = np.array(instancia.ce, dtype=float)[orden]
    c = np.array(instancia.c, dtype=float)[orden][:, orden]

    # Precalcular costo unitario real de mover 1 persona de i a j
    costo_unit = np.zeros((m, m), dtype=float)
    for i in range(m):
        for j in range(m):
            if i != j:
                costo_base = c[i, j] * (1.0 + p[i] / n)
                costo_extra = ce[j] if p[j] == 0 else 0.0
                costo_unit[i, j] = costo_base + costo_extra

    # Mapa de índices dentro del vector único de decisión
    num_x = m * m
    num_p = m
    num_y = m
    num_z = m * m
    total_vars = num_x + num_p + num_y + num_z

    idx_x = lambda i, j: i * m + j
    idx_p = lambda j: num_x + j
    idx_y = lambda k: num_x + num_p + k
    idx_z = lambda j, k: num_x + num_p + num_y + j * m + k

    # Función objetivo: Minimizar sum_{j,k} |v_j - v_k| * z_{j,k}
    c_obj = np.zeros(total_vars, dtype=float)
    for j in range(m):
        for k in range(m):
            c_obj[idx_z(j, k)] = abs(v[j] - v[k])

    # Cotas [lb, ub] e integralidad (0 = continua, 1 = entera/binaria)
    lb = np.zeros(total_vars, dtype=float)
    ub = np.full(total_vars, float(n), dtype=float)
    integrality = np.zeros(total_vars, dtype=int)
    integrality[: num_x + num_p] = 1
    for k in range(m):
        ub[idx_y(k)] = 1.0
        integrality[idx_y(k)] = 1

    filas_A: list[Any] = []
    lb_r: list[float] = []
    ub_r: list[float] = []

    def agregar_restriccion(fila: Any, inferior: float, superior: float) -> None:
        filas_A.append(fila)
        lb_r.append(inferior)
        ub_r.append(superior)

    # R1: Conservación de población inicial: sum_j x_{i,j} == p_i
    for i in range(m):
        fila = np.zeros(total_vars)
        for j in range(m):
            fila[idx_x(i, j)] = 1.0
        agregar_restriccion(fila, float(p[i]), float(p[i]))

    # R2: Distribución final: sum_i x_{i,j} - p'_j == 0
    for j in range(m):
        fila = np.zeros(total_vars)
        for i in range(m):
            fila[idx_x(i, j)] = 1.0
        fila[idx_p(j)] = -1.0
        agregar_restriccion(fila, 0.0, 0.0)

    # R3: Presupuesto máximo: sum_{i,j} costo_unit_{i,j} * x_{i,j} <= ct
    fila_costo = np.zeros(total_vars)
    for i in range(m):
        for j in range(m):
            fila_costo[idx_x(i, j)] = costo_unit[i, j]
    agregar_restriccion(fila_costo, -np.inf, float(instancia.ct))

    # R4: Movimientos máximos usando índices originales: sum_{i,j} |orden[j] - orden[i]| * x_{i,j} <= maxM
    fila_mov = np.zeros(total_vars)
    for i in range(m):
        for j in range(m):
            fila_mov[idx_x(i, j)] = float(abs(int(orden[j]) - int(orden[i])))
    agregar_restriccion(fila_mov, -np.inf, float(instancia.max_movs))

    # R5: Unicidad de la mediana: sum_k y_k == 1
    fila_y = np.zeros(total_vars)
    for k in range(m):
        fila_y[idx_y(k)] = 1.0
    agregar_restriccion(fila_y, 1.0, 1.0)

    # R6: Cota inferior de la mediana: sum_{j=0..k} p'_j - H * y_k >= 0
    h_med = (n // 2) + 1
    for k in range(m):
        fila = np.zeros(total_vars)
        for j in range(k + 1):
            fila[idx_p(j)] = 1.0
        fila[idx_y(k)] = -float(h_med)
        agregar_restriccion(fila, 0.0, np.inf)

    # R7: Cota superior de la mediana: sum_{j=0..k-1} p'_j + n * y_k <= (H - 1) + n
    for k in range(1, m):
        fila = np.zeros(total_vars)
        for j in range(k):
            fila[idx_p(j)] = 1.0
        fila[idx_y(k)] = float(n)
        agregar_restriccion(fila, -np.inf, float((h_med - 1) + n))

    # R8: Linealización de McCormick para z_{j,k} = p'_j * y_k
    for j in range(m):
        for k in range(m):
            f1 = np.zeros(total_vars)
            f1[idx_z(j, k)] = 1.0
            f1[idx_y(k)] = -float(n)
            agregar_restriccion(f1, -np.inf, 0.0)

            f2 = np.zeros(total_vars)
            f2[idx_z(j, k)] = 1.0
            f2[idx_p(j)] = -1.0
            agregar_restriccion(f2, -np.inf, 0.0)

            f3 = np.zeros(total_vars)
            f3[idx_z(j, k)] = 1.0
            f3[idx_p(j)] = -1.0
            f3[idx_y(k)] = -float(n)
            agregar_restriccion(f3, -float(n), np.inf)

    resultado = milp(
        c=c_obj,
        integrality=integrality,
        bounds=Bounds(lb, ub),
        constraints=LinearConstraint(np.array(filas_A), lb_r, ub_r),
    )

    if not resultado.success:
        raise RuntimeError(f"No se encontró solución factible: {resultado.message}")

    sol = np.round(resultado.x).astype(int)
    x_ordenado = sol[:num_x].reshape((m, m))
    p_final_ord = sol[num_x : num_x + num_p]
    y_ord = sol[num_x + num_p : num_x + num_p + num_y]

    # Restaurar los índices originales de las opiniones
    inv_orden = np.argsort(orden)
    x_orig = x_ordenado[inv_orden][:, inv_orden]
    p_final = p_final_ord[inv_orden]
    indice_mediana = int(orden[int(np.argmax(y_ord))]) + 1  # base 1 como en MiniZinc

    costo_total = float(np.sum(costo_unit * x_ordenado))
    movs_totales = sum(abs(j - i) * int(x_orig[i, j]) for i in range(m) for j in range(m))

    return {
        "polarizacion": round(float(resultado.fun), 6),
        "costo_total": round(costo_total, 4),
        "movimientos": int(movs_totales),
        "distribucion_final": p_final.tolist(),
        "mediana_indice": indice_mediana,
        "matriz_x": x_orig.tolist(),
    }


def formatear_resultado_dict(res: dict[str, Any], instancia: InstanciaMinPol) -> str:
    """Formatea la solución del solver de referencia en un texto legible."""
    filas_x = "\n".join(str(fila) for fila in res["matriz_x"])
    return (
        f"Polarización óptima: {res['polarizacion']}\n"
        f"Costo utilizado:     {res['costo_total']} / {instancia.ct}\n"
        f"Movimientos usados:  {res['movimientos']} / {instancia.max_movs}\n"
        f"Distribución final:  {res['distribucion_final']}\n"
        f"Mediana (índice 1..m): {res['mediana_indice']}\n"
        f"Matriz de traslados x_{{i,j}}:\n{filas_x}"
    )


class MinPolGUI:
    """Interfaz gráfica en Tkinter para configurar, convertir a .dzn y ejecutar MinPol."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("MinPol - Minimización de Polarización (ADA II)")
        self.root.geometry("780x640")

        self._construir_interfaz()
        if RUTA_EJEMPLO_DEFECTO.exists():
            self.txt_entrada.insert("1.0", RUTA_EJEMPLO_DEFECTO.read_text(encoding="utf-8"))

    def _construir_interfaz(self) -> None:
        frame_top = tk.Frame(self.root, padx=10, pady=8)
        frame_top.pack(fill=tk.X)

        tk.Button(
            frame_top,
            text="Cargar archivo .mpl",
            command=self._cargar_mpl,
        ).pack(side=tk.LEFT, padx=(0, 8))

        tk.Label(frame_top, text="Solver MiniZinc:").pack(side=tk.LEFT)
        self.var_solver = tk.StringVar(value="cbc")
        tk.Entry(frame_top, textvariable=self.var_solver, width=10).pack(side=tk.LEFT, padx=6)

        tk.Button(
            frame_top,
            text="Generar DatosProyecto.dzn y Ejecutar Proyecto.mzn",
            bg="#1f6feb",
            fg="white",
            command=self._ejecutar_flujo_minizinc,
        ).pack(side=tk.LEFT, padx=8)

        tk.Button(
            frame_top,
            text="Verificar con SciPy",
            command=self._ejecutar_scipy,
        ).pack(side=tk.LEFT)

        tk.Label(
            self.root,
            text="Entrada en formato .mpl (Sección 3.1: n, m, p, v, ce, matriz c, ct, maxM):",
            anchor="w",
            padx=10,
        ).pack(fill=tk.X)
        self.txt_entrada = scrolledtext.ScrolledText(self.root, height=13, font=("Consolas", 10))
        self.txt_entrada.pack(fill=tk.BOTH, expand=True, padx=10, pady=(2, 8))

        tk.Label(self.root, text="Resultados de la ejecución:", anchor="w", padx=10).pack(fill=tk.X)
        self.txt_salida = scrolledtext.ScrolledText(self.root, height=13, font=("Consolas", 10))
        self.txt_salida.pack(fill=tk.BOTH, expand=True, padx=10, pady=(2, 10))

    def _cargar_mpl(self) -> None:
        ruta = filedialog.askopenfilename(
            title="Seleccionar archivo .mpl",
            filetypes=[("Archivos MinPol", "*.mpl"), ("Todos los archivos", "*.*")],
        )
        if ruta:
            contenido = Path(ruta).read_text(encoding="utf-8")
            self.txt_entrada.delete("1.0", tk.END)
            self.txt_entrada.insert("1.0", contenido)

    def _leer_instancia_ui(self) -> InstanciaMinPol | None:
        try:
            return parsear_texto_mpl(self.txt_entrada.get("1.0", tk.END))
        except Exception as exc:
            messagebox.showerror("Entrada inválida", str(exc))
            return None

    def _mostrar_salida(self, texto: str) -> None:
        self.txt_salida.delete("1.0", tk.END)
        self.txt_salida.insert("1.0", texto)

    def _ejecutar_flujo_minizinc(self) -> None:
        instancia = self._leer_instancia_ui()
        if instancia is None:
            return

        ruta_dzn = generar_archivo_dzn(instancia, RUTA_DZN_DEFECTO)
        exito, salida = ejecutar_minizinc(
            RUTA_MODELO_DEFECTO, ruta_dzn, solver=self.var_solver.get().strip() or "cbc"
        )
        encabezado = f"[Archivo generado: {ruta_dzn.resolve()}]\n"
        if exito:
            self._mostrar_salida(f"{encabezado}\n{salida}")
        else:
            self._mostrar_salida(f"{encabezado}\n{salida}")
            messagebox.showwarning("MiniZinc", salida)

    def _ejecutar_scipy(self) -> None:
        instancia = self._leer_instancia_ui()
        if instancia is None:
            return
        try:
            res = resolver_minpol_scipy(instancia)
            self._mostrar_salida(formatear_resultado_dict(res, instancia))
        except Exception as exc:
            messagebox.showerror("Error en solver SciPy", str(exc))


def main() -> None:
    parser = argparse.ArgumentParser(description="Gestor y GUI para el proyecto MinPol.")
    parser.add_argument("--cli", type=Path, help="Ejecuta en modo consola sobre un archivo .mpl.")
    parser.add_argument("--solver", default="cbc", help="Solver de MiniZinc a utilizar (defecto: cbc).")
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
            print(formatear_resultado_dict(res, instancia))
        else:
            exito, salida = ejecutar_minizinc(RUTA_MODELO_DEFECTO, ruta_dzn, solver=args.solver)
            print(salida)
            if not exito:
                raise SystemExit(1)
        return

    root = tk.Tk()
    MinPolGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()

"""
Capa de Optimización: ejecución del modelo MiniZinc por CLI (con búsqueda
automática de binario en Windows) y solver MILP de referencia en SciPy.
"""

from __future__ import annotations

from pathlib import Path
import shutil
import subprocess
import time
from typing import Any

from archivos import RUTA_DZN_DEFECTO, RUTA_MODELO_DEFECTO
from modelo import InstanciaMinPol, verificar_solucion


def buscar_ejecutable_minizinc() -> str | None:
    """Localiza `minizinc` en el PATH o en rutas estándar de instalación en Windows."""
    ejecutable = shutil.which("minizinc")
    if ejecutable:
        return ejecutable

    bases = (
        Path("C:/Program Files"),
        Path("C:/Program Files (x86)"),
        Path.home() / "AppData/Local/Programs",
    )
    for base in bases:
        if base.exists():
            for candidato in sorted(base.glob("MiniZinc*/minizinc.exe"), reverse=True):
                return str(candidato)
    return None


def ejecutar_minizinc(
    ruta_modelo: Path = RUTA_MODELO_DEFECTO,
    ruta_dzn: Path = RUTA_DZN_DEFECTO,
    solver: str = "cbc",
) -> tuple[bool, str, float]:
    """
    Ejecuta `Proyecto.mzn` con `DatosProyecto.dzn` mediante la CLI de MiniZinc.

    Retorna:
        (exito, salida_texto, tiempo_ms)
    """
    if not ruta_modelo.exists():
        return False, f"No se encontró el modelo MiniZinc en: {ruta_modelo.resolve()}", 0.0
    if not ruta_dzn.exists():
        return False, f"No se encontró el archivo de datos en: {ruta_dzn.resolve()}", 0.0

    ejecutable = buscar_ejecutable_minizinc()
    if ejecutable is None:
        return (
            False,
            "No se encontró el comando 'minizinc' en el PATH ni en Program Files.\n"
            "Instale MiniZinc (con solver CBC/HiGHS) o agréguelo al PATH.",
            0.0,
        )

    comando = [ejecutable, "--solver", solver, str(ruta_modelo), str(ruta_dzn)]
    inicio = time.perf_counter()
    proceso = subprocess.run(comando, capture_output=True, text=True, check=False)
    tiempo_ms = (time.perf_counter() - inicio) * 1000.0

    if proceso.returncode != 0:
        detalle = proceso.stderr.strip() or proceso.stdout.strip()
        return (
            False,
            f"Error al ejecutar MiniZinc (código {proceso.returncode}):\n{detalle}",
            tiempo_ms,
        )

    return True, proceso.stdout.strip(), tiempo_ms


def resolver_minpol_scipy(instancia: InstanciaMinPol) -> dict[str, Any]:
    """
    Resuelve MinPol mediante Programación Entera Mixta (`scipy.optimize.milp`)
    usando ordenamiento por v_i, caracterización lineal de la mediana y
    linealización de McCormick para z_{j,k} = p'_j * y_k.
    """
    try:
        import numpy as np
        from scipy.optimize import Bounds, LinearConstraint, milp
    except ImportError as exc:
        raise RuntimeError(
            "Instale numpy y scipy para usar el solver de referencia (pip install -r requirements.txt)."
        ) from exc

    instancia.validar()
    inicio = time.perf_counter()

    n = instancia.n
    m = instancia.m

    orden = np.argsort(np.array(instancia.v, dtype=float))
    p = np.array(instancia.p, dtype=int)[orden]
    v = np.array(instancia.v, dtype=float)[orden]
    ce = np.array(instancia.ce, dtype=float)[orden]
    c = np.array(instancia.c, dtype=float)[orden][:, orden]

    costo_unit = np.zeros((m, m), dtype=float)
    for i in range(m):
        for j in range(m):
            if i != j:
                costo_unit[i, j] = c[i, j] * (1.0 + p[i] / n) + (
                    ce[j] if p[j] == 0 else 0.0
                )

    num_x = m * m
    num_p = m
    num_y = m
    num_z = m * m
    total_vars = num_x + num_p + num_y + num_z

    idx_x = lambda i, j: i * m + j
    idx_p = lambda j: num_x + j
    idx_y = lambda k: num_x + num_p + k
    idx_z = lambda j, k: num_x + num_p + num_y + j * m + k

    c_obj = np.zeros(total_vars, dtype=float)
    for j in range(m):
        for k in range(m):
            c_obj[idx_z(j, k)] = abs(v[j] - v[k])

    lb = np.zeros(total_vars, dtype=float)
    ub = np.full(total_vars, float(n), dtype=float)
    integrality = np.zeros(total_vars, dtype=int)
    integrality[: num_x + num_p] = 1
    for k in range(m):
        ub[idx_y(k)] = 1.0
        integrality[idx_y(k)] = 1

    filas_a: list[Any] = []
    lb_r: list[float] = []
    ub_r: list[float] = []

    def agregar_restriccion(fila: Any, inferior: float, superior: float) -> None:
        filas_a.append(fila)
        lb_r.append(inferior)
        ub_r.append(superior)

    # R1: Conservación de población inicial
    for i in range(m):
        fila = np.zeros(total_vars)
        for j in range(m):
            fila[idx_x(i, j)] = 1.0
        agregar_restriccion(fila, float(p[i]), float(p[i]))

    # R2: Distribución resultante p'_j
    for j in range(m):
        fila = np.zeros(total_vars)
        for i in range(m):
            fila[idx_x(i, j)] = 1.0
        fila[idx_p(j)] = -1.0
        agregar_restriccion(fila, 0.0, 0.0)

    # R3: Presupuesto máximo ct
    fila_costo = np.zeros(total_vars)
    for i in range(m):
        for j in range(m):
            fila_costo[idx_x(i, j)] = costo_unit[i, j]
    agregar_restriccion(fila_costo, -np.inf, float(instancia.ct))

    # R4: Movimientos máximos maxM (usando índices originales de opiniones)
    fila_mov = np.zeros(total_vars)
    for i in range(m):
        for j in range(m):
            fila_mov[idx_x(i, j)] = float(abs(int(orden[j]) - int(orden[i])))
    agregar_restriccion(fila_mov, -np.inf, float(instancia.max_movs))

    # R5: Unicidad de la mediana
    fila_y = np.zeros(total_vars)
    for k in range(m):
        fila_y[idx_y(k)] = 1.0
    agregar_restriccion(fila_y, 1.0, 1.0)

    # R6 y R7: Caracterización lineal de la mediana H = (n // 2) + 1
    h_med = (n // 2) + 1
    for k in range(m):
        fila = np.zeros(total_vars)
        for j in range(k + 1):
            fila[idx_p(j)] = 1.0
        fila[idx_y(k)] = -float(h_med)
        agregar_restriccion(fila, 0.0, np.inf)

    for k in range(1, m):
        fila = np.zeros(total_vars)
        for j in range(k):
            fila[idx_p(j)] = 1.0
        fila[idx_y(k)] = float(n)
        agregar_restriccion(fila, -np.inf, float((h_med - 1) + n))

    # R8: Envolventes de McCormick para z_{j,k} = p'_j * y_k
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
        constraints=LinearConstraint(np.array(filas_a), lb_r, ub_r),
    )
    tiempo_ms = (time.perf_counter() - inicio) * 1000.0

    if not resultado.success:
        raise RuntimeError(f"No se encontró solución factible: {resultado.message}")

    x_ordenado = np.round(resultado.x[:num_x]).astype(int).reshape((m, m))
    y_ord = np.round(resultado.x[num_x + num_p : num_x + num_p + num_y]).astype(int)

    inv_orden = np.argsort(orden)
    x_orig = x_ordenado[inv_orden][:, inv_orden].tolist()
    indice_mediana = int(orden[int(np.argmax(y_ord))]) + 1

    verificacion = verificar_solucion(instancia, x_orig)
    verificacion["mediana_indice"] = indice_mediana
    verificacion["matriz_x"] = x_orig
    verificacion["tiempo_ms"] = round(tiempo_ms, 2)
    return verificacion
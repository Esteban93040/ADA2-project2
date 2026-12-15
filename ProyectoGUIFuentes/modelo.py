"""
Capa de Dominio: estructuras de datos del problema MinPol, cálculo exacto
de la polarización y verificación formal de restricciones.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class InstanciaMinPol:
    """Representa una instancia válida del problema MinPol (Secciones 2.3 y 3.1)."""

    n: int                  # Número total de personas en la población
    m: int                  # Número de opiniones posibles (1..m)
    p: list[int]            # Población inicial por cada opinión i (sum(p) == n)
    v: list[float]          # Valor real de cada opinión i en [0, 1]
    ce: list[float]         # Costo extra por mover hacia opinión i si p[i] == 0
    c: list[list[float]]    # Matriz m x m con costo base c[i][j] de mover de i a j
    ct: float               # Presupuesto máximo permitido (costo total)
    max_movs: int           # Número máximo de movimientos permitidos

    def validar(self) -> None:
        """Verifica dimensiones, rangos y conservación inicial de población."""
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

    def matriz_costos_unitarios(self) -> list[list[float]]:
        """Calcula el costo real unitario C_{i,j} incluyendo ce_j si p_j == 0."""
        costos = [[0.0] * self.m for _ in range(self.m)]
        for i in range(self.m):
            for j in range(self.m):
                if i != j:
                    base = self.c[i][j] * (1.0 + self.p[i] / self.n)
                    extra = self.ce[j] if self.p[j] == 0 else 0.0
                    costos[i][j] = base + extra
        return costos


def calcular_polarizacion(p_final: list[int], v: list[float]) -> float:
    """Calcula Pol(p', v) = sum_j p'_j * |v_j - mediana(p', v)|."""
    n_total = sum(p_final)
    if n_total == 0:
        return 0.0
    pares = sorted(zip(v, p_final), key=lambda par: par[0])
    objetivo = (n_total // 2) + 1
    acumulado = 0
    v_mediana = pares[-1][0]
    for valor_op, cant in pares:
        acumulado += cant
        if acumulado >= objetivo:
            v_mediana = valor_op
            break
    return sum(cant * abs(valor_op - v_mediana) for valor_op, cant in pares)


def verificar_solucion(
    instancia: InstanciaMinPol, matriz_x: list[list[int]]
) -> dict[str, Any]:
    """Evalúa métricas y verifica el cumplimiento de todas las restricciones."""
    m = instancia.m
    costos_unit = instancia.matriz_costos_unitarios()

    sumas_filas = [sum(matriz_x[i]) for i in range(m)]
    p_final = [sum(matriz_x[i][j] for i in range(m)) for j in range(m)]

    no_negatividad_ok = all(matriz_x[i][j] >= 0 for i in range(m) for j in range(m))
    conservacion_filas_ok = sumas_filas == instancia.p
    conservacion_total_ok = sum(p_final) == instancia.n
    poblacion_ok = no_negatividad_ok and conservacion_filas_ok and conservacion_total_ok

    costo_total = sum(
        costos_unit[i][j] * matriz_x[i][j] for i in range(m) for j in range(m)
    )
    costo_ok = costo_total <= instancia.ct + 1e-6

    movimientos = sum(
        abs(j - i) * matriz_x[i][j] for i in range(m) for j in range(m)
    )
    movimientos_ok = movimientos <= instancia.max_movs

    polarizacion = calcular_polarizacion(p_final, instancia.v)

    return {
        "polarizacion": round(polarizacion, 6),
        "costo_total": round(costo_total, 4),
        "costo_ok": costo_ok,
        "movimientos": int(movimientos),
        "movimientos_ok": movimientos_ok,
        "poblacion_final": p_final,
        "poblacion_total": sum(p_final),
        "poblacion_ok": poblacion_ok,
        "factible": poblacion_ok and costo_ok and movimientos_ok,
    }


def formatear_resultado_texto(res: dict[str, Any], instancia: InstanciaMinPol) -> str:
    """Formatea los resultados y la verificación de restricciones en texto legible."""
    filas_x = "\n".join(str(fila) for fila in res["matriz_x"])
    estado_pob = "CUMPLE" if res["poblacion_ok"] else "NO CUMPLE"
    estado_costo = "CUMPLE" if res["costo_ok"] else "NO CUMPLE"
    estado_movs = "CUMPLE" if res["movimientos_ok"] else "NO CUMPLE"

    return (
        f"Polarización óptima:   {res['polarizacion']}\n"
        f"Tiempo de ejecución:   {res['tiempo_ms']} ms\n"
        f"Mediana (índice 1..m): {res['mediana_indice']}\n"
        f"Distribución final p': {res['poblacion_final']}\n\n"
        f"--- Verificación de Restricciones ---\n"
        f"[{estado_pob}] Población conservada: {res['poblacion_total']} / {instancia.n}\n"
        f"[{estado_costo}] Presupuesto máximo:   {res['costo_total']} / {instancia.ct}\n"
        f"[{estado_movs}] Límite movimientos:   {res['movimientos']} / {instancia.max_movs}\n\n"
        f"Matriz de traslados x_{{i,j}}:\n{filas_x}"
    )
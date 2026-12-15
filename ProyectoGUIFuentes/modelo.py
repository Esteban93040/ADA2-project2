"""
Capa de Dominio: estructuras de datos del problema MinPol, cálculo exacto
de la polarización y verificación formal de restricciones.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from numbers import Integral, Real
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

    def __post_init__(self) -> None:
        # Una instancia construida directamente desde Python también debe ser válida.
        self.validar()

    def validar(self) -> None:
        """Verifica tipos, dimensiones, dominios y conservación de población."""
        if isinstance(self.n, bool) or not isinstance(self.n, Integral) or self.n <= 0:
            raise ValueError(f"n debe ser un entero positivo; se recibió {self.n!r}.")
        if isinstance(self.m, bool) or not isinstance(self.m, Integral) or self.m <= 0:
            raise ValueError(f"m debe ser un entero positivo; se recibió {self.m!r}.")
        if len(self.p) != self.m or len(self.v) != self.m or len(self.ce) != self.m:
            raise ValueError(
                f"p, v y ce deben tener longitud m={self.m}; "
                f"se recibieron {len(self.p)}, {len(self.v)} y {len(self.ce)} elementos."
            )
        for i, pi in enumerate(self.p, start=1):
            if isinstance(pi, bool) or not isinstance(pi, Integral):
                raise ValueError(f"p[{i}] debe ser un entero no negativo; se recibió {pi!r}.")
            if pi < 0:
                raise ValueError(f"p[{i}] debe ser no negativo; se recibió {pi!r}.")
        if sum(self.p) != self.n:
            raise ValueError(
                f"La suma de p ({sum(self.p)}) debe ser igual a n ({self.n})."
            )
        if len(self.c) != self.m or any(len(fila) != self.m for fila in self.c):
            raise ValueError(
                f"c debe tener dimensiones m x m ({self.m}x{self.m}); "
                "revise las filas y columnas de la matriz."
            )

        def validar_finito(nombre: str, valor: Any) -> float:
            if isinstance(valor, bool) or not isinstance(valor, Real):
                raise ValueError(f"{nombre} debe ser numérico y finito; se recibió {valor!r}.")
            convertido = float(valor)
            if not math.isfinite(convertido):
                raise ValueError(f"{nombre} debe ser finito; se recibió {valor!r}.")
            return convertido

        for i, vi in enumerate(self.v, start=1):
            valor = validar_finito(f"v[{i}]", vi)
            if not 0.0 <= valor <= 1.0:
                raise ValueError(f"v[{i}] debe pertenecer a [0, 1]; se recibió {vi!r}.")
        for i, cei in enumerate(self.ce, start=1):
            valor = validar_finito(f"ce[{i}]", cei)
            if valor < 0:
                raise ValueError(f"ce[{i}] debe ser no negativo; se recibió {cei!r}.")
        for i, fila in enumerate(self.c, start=1):
            for j, cij in enumerate(fila, start=1):
                valor = validar_finito(f"c[{i},{j}]", cij)
                if valor < 0:
                    raise ValueError(f"c[{i},{j}] debe ser no negativo; se recibió {cij!r}.")
                if i == j and valor != 0.0:
                    raise ValueError(f"c[{i},{j}] debe ser 0; se recibió {cij!r}.")

        ct = validar_finito("ct", self.ct)
        if ct < 0:
            raise ValueError(f"ct debe ser no negativo; se recibió {self.ct!r}.")
        if (
            isinstance(self.max_movs, bool)
            or not isinstance(self.max_movs, Integral)
            or self.max_movs <= 0
        ):
            raise ValueError(
                f"maxM debe ser un entero estrictamente positivo; se recibió {self.max_movs!r}."
            )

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

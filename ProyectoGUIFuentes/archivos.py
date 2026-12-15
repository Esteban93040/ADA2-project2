"""
Capa de Entrada/Salida: resolución de rutas del proyecto, lectura de `.mpl`,
generación de `.dzn` y extracción de matrices desde la salida de MiniZinc.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from pathlib import Path
import re

from modelo import InstanciaMinPol


def resolver_ruta_proyecto(nombre_relativo: str) -> Path:
    """Busca un recurso en el directorio actual o en la carpeta raíz del proyecto."""
    ruta_cwd = Path(nombre_relativo)
    if ruta_cwd.exists():
        return ruta_cwd
    ruta_padre = Path(__file__).resolve().parent.parent / nombre_relativo
    if ruta_padre.exists():
        return ruta_padre
    return ruta_cwd


RUTA_MODELO_DEFECTO = resolver_ruta_proyecto("Proyecto.mzn")
RUTA_DZN_DEFECTO = Path("DatosProyecto.dzn")
RUTA_EJEMPLO_DEFECTO = resolver_ruta_proyecto("DatosProyecto/ejemplo_2_4.mpl")


def parsear_texto_mpl(contenido: str) -> InstanciaMinPol:
    """Parsea y valida el contenido de un archivo `.mpl` según la Sección 3.1."""
    lineas = [linea.strip() for linea in contenido.splitlines() if linea.strip()]
    if len(lineas) < 7:
        raise ValueError("El archivo .mpl no tiene suficientes líneas.")

    try:
        n = int(lineas[0])
    except ValueError as exc:
        raise ValueError(f"n debe ser un entero positivo; se recibió {lineas[0]!r}.") from exc
    try:
        m = int(lineas[1])
    except ValueError as exc:
        raise ValueError(f"m debe ser un entero positivo; se recibió {lineas[1]!r}.") from exc
    esperadas = 7 + m
    if len(lineas) != esperadas:
        raise ValueError(
            f"Se esperaban {esperadas} líneas no vacías para m={m}, pero hay {len(lineas)}."
        )

    try:
        p = [int(x.strip()) for x in lineas[2].split(",")]
    except ValueError as exc:
        raise ValueError("Cada p[i] debe escribirse como un entero no negativo.") from exc

    def parsear_vector_real(nombre: str, linea: str) -> list[float]:
        try:
            return [float(x.strip()) for x in linea.split(",")]
        except ValueError as exc:
            raise ValueError(f"Los elementos de {nombre} deben ser valores numéricos finitos.") from exc

    v = parsear_vector_real("v", lineas[3])
    ce = parsear_vector_real("ce", lineas[4])
    c = [parsear_vector_real(f"fila {i + 1} de c", lineas[5 + i]) for i in range(m)]
    try:
        ct = float(lineas[5 + m])
    except ValueError as exc:
        raise ValueError(f"ct debe ser un valor numérico finito; se recibió {lineas[5 + m]!r}.") from exc
    try:
        max_m_decimal = Decimal(lineas[6 + m])
    except InvalidOperation as exc:
        raise ValueError(
            f"maxM debe ser un entero estrictamente positivo; se recibió {lineas[6 + m]!r}."
        ) from exc
    if not max_m_decimal.is_finite() or max_m_decimal != max_m_decimal.to_integral_value():
        raise ValueError(
            f"maxM debe ser un entero estrictamente positivo; se recibió {lineas[6 + m]!r}."
        )
    max_movs = int(max_m_decimal)

    instancia = InstanciaMinPol(
        n=n, m=m, p=p, v=v, ce=ce, c=c, ct=ct, max_movs=max_movs
    )
    instancia.validar()
    return instancia


def leer_archivo_mpl(ruta_archivo: Path) -> InstanciaMinPol:
    """Lee y valida un archivo `.mpl` desde disco."""
    return parsear_texto_mpl(ruta_archivo.read_text(encoding="utf-8"))


def generar_archivo_dzn(
    instancia: InstanciaMinPol, ruta_dzn: Path = RUTA_DZN_DEFECTO
) -> Path:
    """Convierte una `InstanciaMinPol` al formato `.dzn` requerido por `Proyecto.mzn`."""
    instancia.validar()

    filas_c = " |\n    ".join(
        ", ".join(f"{val:g}" for val in fila) for fila in instancia.c
    )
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


def extraer_matriz_x_minizinc(salida: str, m: int) -> list[list[int]] | None:
    """Extrae la matriz entera x_{i,j} (m x m) de la salida estándar de MiniZinc."""
    patron_bloque = re.search(
        r"Matriz de traslados x:\s*((?:\[[^\]]+\]\s*){" + str(m) + r"})",
        salida,
        flags=re.IGNORECASE,
    )
    if patron_bloque:
        numeros = [int(num) for num in re.findall(r"-?\d+", patron_bloque.group(1))]
        if len(numeros) == m * m:
            return [numeros[i * m : (i + 1) * m] for i in range(m)]

    patron = re.search(
        r"\bx\s*=\s*(?:array2d\([^,]+,[^,]+,\s*)?\[([^\]]+)\]",
        salida,
        flags=re.IGNORECASE | re.DOTALL,
    )
    if patron:
        numeros = [int(num) for num in re.findall(r"-?\d+", patron.group(1))]
        if len(numeros) == m * m:
            return [numeros[i * m : (i + 1) * m] for i in range(m)]
    return None

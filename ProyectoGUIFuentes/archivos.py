"""
Capa de Entrada/Salida: resolución de rutas del proyecto, lectura de `.mpl`,
generación de `.dzn` y extracción de matrices desde la salida de MiniZinc.
"""

from __future__ import annotations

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
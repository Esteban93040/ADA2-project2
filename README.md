## 1. Información general e integrantes

**Proyecto II — Análisis de Algoritmos II**<br>
Escuela de Ingeniería de Sistemas y Computación, Universidad del Valle<br>
**MinPol:** Minimizar la Polarización presente en una Población.

La aplicación resuelve instancias de MinPol con un modelo MiniZinc y permite consultar y verificar la solución desde una GUI o la línea de comandos.

**Integrantes del grupo** (datos conservados del README anterior):

- Juan Sebastian Oviedo Oviedo - 2510104
- Kevin Andrés Girón Villegas - 2510102
- Esteban Andres Espinosa Aragon - 2610114
- Jaider Bermudez Giron - 2569453

## 2. Estructura de archivos y carpetas

| Ruta | Contenido |
|---|---|
| `README.md` | Guía de uso del proyecto. |
| `Proyecto.mzn` | Modelo genérico de optimización en MiniZinc. |
| `DatosProyecto/` | Instancia del profesor `ejemplo_2_4.mpl`. |
| `MisInstancias/` | Cinco instancias propias y `salidas_esperadas.txt`, con soluciones de referencia que no constituyen por sí solas una prueba de optimalidad. |
| `ProyectoGUIFuentes/` | Código Python, dependencias y un archivo `.dzn` de datos. |
| `documents/` | Enunciado y `Análisis del Proyecto MinPol y Distribución de Trabajo.pdf`. |
| `DatosProyecto.dzn` | Archivo de datos MiniZinc existente en la raíz; la aplicación puede regenerarlo. |

La aplicación escribe `DatosProyecto.dzn` en el directorio de trabajo actual. El archivo de la raíz y el ubicado en `ProyectoGUIFuentes/` se conservan como datos existentes; ejecutar desde uno de esos directorios puede sobrescribir el `.dzn` correspondiente.

El código Python está dividido así, con una responsabilidad por archivo:

- `main.py`: entrada de la aplicación y selección entre GUI y CLI.
- `gui.py`: interfaz Tkinter para cargar instancias y ejecutar MiniZinc o SciPy.
- `modelo.py`: instancia MinPol, cálculo de polarización y verificación de resultados.
- `archivos.py`: lectura y validación de `.mpl`, y conversión a `.dzn`.
- `solvers.py`: invocación de MiniZinc y resolución alternativa mediante SciPy.
- `validacion_aleatoria.py`: script de pruebas (no forma parte del flujo de la GUI) que contrasta `Proyecto.mzn` contra fuerza bruta en instancias pequeñas aleatorias, incluidas con `v` desordenado y un caso borde con `m = 1`.
- `validacion_aleatoria_resultados.txt`: salida registrada de ese script (10 casos aleatorios + 1 borde; sin fallas).
- `requirements.txt`: dependencias Python para la opción SciPy.

## 3. Requisitos, instalación y ejecución

### Requisitos

- Python 3.10 o posterior y Tkinter para la GUI.
- MiniZinc con un solver compatible para ejecutar el modelo principal. CBC es el valor predeterminado; CBC y HiGHS se probaron con las instancias del proyecto. Otros solvers instalados no se consideran verificados aquí.
- NumPy y SciPy son opcionales y solo se requieren para la alternativa SciPy.

En el entorno donde se verificó el proyecto se usaron Python 3.13.7 y MiniZinc 2.11.0. El proyecto no fija versiones mínimas de MiniZinc ni versiones exactas de Python en un archivo de configuración.

Desde PowerShell, en la carpeta raíz del repositorio, instala la opción SciPy si la vas a utilizar:

```powershell
python -m pip install -r ProyectoGUIFuentes/requirements.txt
```

En Linux, Tkinter puede requerir el paquete del sistema `python3-tk`. En Windows, comprueba que tu instalación de Python incluya Tkinter.

### Ejecución

**GUI**

```powershell
python ProyectoGUIFuentes/main.py
```

En la ventana, carga un `.mpl`, revisa el campo **Solver MiniZinc** (`cbc` por defecto) y pulsa **Generar DatosProyecto.dzn y Ejecutar Proyecto.mzn**. Para usar la alternativa, pulsa **Verificar con SciPy**.

**CLI con MiniZinc**

```powershell
python ProyectoGUIFuentes/main.py --cli DatosProyecto/ejemplo_2_4.mpl --solver cbc
```

**CLI con SciPy**

```powershell
python ProyectoGUIFuentes/main.py --cli DatosProyecto/ejemplo_2_4.mpl --scipy
```

Ambos comandos CLI generan `DatosProyecto.dzn` en el directorio de trabajo actual antes de resolver; si ya existe allí, se sobrescribe. Para correr MiniZinc directamente, el archivo debe existir:

```powershell
minizinc --solver cbc Proyecto.mzn DatosProyecto.dzn
```

La interfaz muestra la salida del solver y, si puede leer la matriz de traslados, presenta verificaciones de población, presupuesto y movimientos. Revisa también el estado final que imprime MiniZinc para determinar si la búsqueda terminó demostrando optimalidad.

**Validación aleatoria (opcional, script de pruebas)**

```powershell
python ProyectoGUIFuentes/validacion_aleatoria.py
```

Contrasta el modelo MiniZinc (CBC) contra fuerza bruta en 10 instancias pequeñas aleatorias con semilla fija (algunas con `v` desordenado) y un caso borde con `m = 1`. Requiere MiniZinc en el PATH. Los resultados de la corrida registrada están en `ProyectoGUIFuentes/validacion_aleatoria_resultados.txt` (fallas = 0).

## 4. Formato de entrada `.mpl`

El archivo debe tener **m + 7 líneas no vacías**, en este orden:

1. `n`: entero positivo.
2. `m`: entero positivo.
3. `p`: `m` poblaciones enteras no negativas separadas por coma; su suma debe ser `n`.
4. `v`: `m` valores de opinión entre 0 y 1.
5. `ce`: `m` costos adicionales no negativos.
6. a `5 + m`: `m` filas de la matriz `c`, cada una con `m` costos no negativos separados por coma y diagonal igual a cero.
7. línea `6 + m`: `ct`, presupuesto no negativo.
8. línea `7 + m`: `maxM`, entero estrictamente positivo.

Ejemplo válido con `m = 3`:

```text
3
3
1,1,1
0,0.5,1
0,1,2
0,1,2
1,0,1
2,1,0
10
3
```

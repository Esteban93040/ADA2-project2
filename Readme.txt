Proyecto II - Análisis de Algoritmos II (Universidad del Valle)
MinPol: Minimizar la polarización presente en una población

Integrantes:
- Juan Sebastian Oviedo Oviedo - 2510104
- Kevin Andrés Girón Villegas - 2510102
- Esteban Andres Espinosa Aragon - 2610114
- Jaider Bermudez Giron - 2569453

Video de sustentación: PENDIENTE - pegar aquí el enlace al video (el mismo enlace va en Informe.pdf).

======================================================================
CONTENIDO DEL ZIP
======================================================================

- Readme.txt: este archivo. Describe los archivos entregados y cómo ejecutar la aplicación.
- Informe.pdf: informe del proyecto (modelo, implementación, Branch and Bound, pruebas, análisis y conclusiones), con el enlace al video.
- Proyecto.mzn: modelo genérico MinPol en MiniZinc. Recibe n, m, p, v, ce, c, ct y maxM desde un archivo .dzn.
- DatosProyecto/: datos de prueba del modelo. Incluye ejemplo_2_4.mpl, la entrada del ejemplo de la sección 2.4 del enunciado en formato .mpl.
- ProyectoGUIFuentes/: código fuente de la interfaz gráfica y utilidades:
  - main.py: punto de entrada (GUI por defecto, CLI con --cli).
  - gui.py: interfaz Tkinter (carga/edita .mpl, botón que genera DatosProyecto.dzn y ejecuta Proyecto.mzn, verificación de restricciones).
  - modelo.py: instancia MinPol, cálculo de polarización y verificación de población, costo y movimientos.
  - archivos.py: lectura/validación del .mpl, generación del .dzn y lectura de la matriz de traslados de la salida de MiniZinc.
  - solvers.py: ejecución de MiniZinc por línea de comandos y formulación de contraste con SciPy (opcional).
  - validacion_aleatoria.py: script de pruebas que contrasta Proyecto.mzn contra fuerza bruta en instancias pequeñas aleatorias.
  - validacion_aleatoria_resultados.txt: salida registrada de ese script.
  - requirements.txt: dependencias opcionales (NumPy y SciPy) solo para la opción SciPy.
- MisInstancias/: las 5 instancias propias del grupo (instancia_1_consenso.mpl, instancia_2_limite_movimientos.mpl, instancia_3_vacias_estrategicas.mpl, instancia_4_escala_media.mpl e instancia_5_gran_escala.mpl) y salidas_esperadas.txt con la solución de referencia de cada una.

======================================================================
REQUISITOS
======================================================================

- Python 3.10 o posterior, con Tkinter (en Windows viene con el instalador oficial de Python; en Linux puede requerirse el paquete python3-tk).
- MiniZinc 2.11.0 (versión con la que se verificó el proyecto), con un solver MIP: CBC (COIN-BC) es el predeterminado e HiGHS también fue probado. MiniZinc debe estar en el PATH o en una ruta estándar de instalación.
- NumPy y SciPy: opcionales, solo si se usa la comprobación con SciPy (--scipy o el botón "Verificar con SciPy"). Se instalan con:
    python -m pip install -r ProyectoGUIFuentes/requirements.txt

======================================================================
CÓMO EJECUTAR
======================================================================

Interfaz gráfica (desde la raíz del proyecto):

    python ProyectoGUIFuentes/main.py

En la ventana: carga un archivo .mpl (o edita el texto precargado con el ejemplo 2.4), revisa el campo "Solver MiniZinc" (cbc por defecto) y pulsa "Generar DatosProyecto.dzn y Ejecutar Proyecto.mzn". La interfaz crea DatosProyecto.dzn en el directorio desde donde se ejecuta, corre Proyecto.mzn y muestra la polarización, el tiempo y el cumplimiento de población, presupuesto y movimientos.

Línea de comandos con MiniZinc:

    python ProyectoGUIFuentes/main.py --cli DatosProyecto/ejemplo_2_4.mpl --solver cbc

Línea de comandos con SciPy (opcional, requiere las dependencias de requirements.txt):

    python ProyectoGUIFuentes/main.py --cli DatosProyecto/ejemplo_2_4.mpl --scipy

MiniZinc directo (requiere un DatosProyecto.dzn ya generado):

    minizinc --solver cbc Proyecto.mzn DatosProyecto.dzn

Validación aleatoria (script de pruebas, opcional):

    python ProyectoGUIFuentes/validacion_aleatoria.py

======================================================================
FORMATO DE ENTRADA
======================================================================

La entrada de la interfaz es un archivo de texto .mpl (sección 3.1 del enunciado) con m + 7 líneas no vacías: n, m, la lista p, la lista v, la lista ce, las m filas de la matriz de costos c, el presupuesto ct y el máximo de movimientos maxM (entero positivo). La interfaz convierte esa entrada a DatosProyecto.dzn con los nombres que espera Proyecto.mzn (c y maxM); por eso los .dzn del campus que usan costo/C o MaxMovs se trabajan a través del .mpl y la conversión de la interfaz.

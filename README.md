================================================================================
PROYECTO II - ANÁLISIS DE ALGORITMOS II
Minimizar la Polarización presente en una Población (MinPol)
Escuela de Ingeniería de Sistemas y Computación - Universidad del Valle
================================================================================

INTEGRANTES DEL GRUPO:

- Juan Sebastian Oviedo Oviedo - 2510104
- Kevin Andrés Girón Villegas - 2510102
- Esteban Andres Espinosa Aragon - 2610114
- Jaider Bermudez Giron - 2569453

--------------------------------------------------------------------------------
1. DESCRIPCIÓN DE LOS ARCHIVOS ENTREGADOS
--------------------------------------------------------------------------------

La estructura del paquete entregado contiene los siguientes archivos y carpetas:

1. Readme.txt
   Archivo actual. Describe la estructura modular de los entregables, los
   requisitos del sistema y las instrucciones detalladas para ejecutar la
   aplicación.

2. Informe.pdf
   Documento técnico del proyecto que incluye:
   - Formulación matemática genérica (parámetros, variables, restricciones,
     función objetivo y clasificación lineal/entera/mixta).
   - Detalles de implementación del modelo y de la interfaz gráfica modular.
   - Análisis de los árboles de búsqueda generados mediante Branch and Bound
     (trazado detallado en instancia pequeña y visualización en MiniZinc).
   - Batería de pruebas, tablas comparativas, gráficas y análisis de
     eficiencia, optimalidad, bondades y falencias.
   - Enlace al video de sustentación en funcionamiento.
   - Conclusiones.

3. Proyecto.mzn
   Implementación del modelo genérico de Programación Entera Mixta (MILP) en
   MiniZinc para resolver cualquier instancia válida del problema MinPol.

4. DatosProyecto/
   Directorio que contiene las instancias de prueba suministradas para el
   proyecto en formato `.mpl` (incluyendo `ejemplo_2_4.mpl` de la Sección 2.4).

5. ProyectoGUIFuentes/
   Directorio con el código fuente de la aplicación organizado en una
   arquitectura modular por capas:
   - main.py: Punto de entrada único de la aplicación (modos GUI y CLI) y
     configuración automática de rutas de importación.
   - modelo.py: Capa de dominio con la clase `InstanciaMinPol`, el cálculo
     exacto de polarización y la verificación formal de restricciones.
   - archivos.py: Capa de entrada/salida encargada de leer y validar archivos
     `.mpl`, generar `DatosProyecto.dzn` y extraer matrices desde la salida
     de MiniZinc.
   - solvers.py: Capa de optimización que gestiona la ejecución de MiniZinc
     por CLI (con autodetección de `minizinc.exe` en Windows) y el solver
     MILP de referencia implementado con `scipy.optimize.milp`.
   - gui.py: Capa de presentación con la interfaz gráfica en Tkinter y el
     panel visual de cumplimiento de restricciones.
   - requirements.txt: Lista de dependencias externas de Python (`numpy`,
     `scipy`) utilizadas para el solver de referencia.

6. MisInstancias/
   Directorio con las 5 instancias diseñadas por el grupo de trabajo en formato
   `.mpl` y sus respectivas salidas óptimas verificadas:
   - instancia_1_consenso.mpl
   - instancia_2_limite_movimientos.mpl
   - instancia_3_vacias_estrategicas.mpl
   - instancia_4_escala_media.mpl
   - instancia_5_gran_escala.mpl
   - salidas_esperadas.txt

(Nota: Al ejecutar la aplicación se genera automáticamente en el directorio de
trabajo el archivo `DatosProyecto.dzn` con los parámetros convertidos para
MiniZinc).

--------------------------------------------------------------------------------
2. REQUISITOS DEL SISTEMA
--------------------------------------------------------------------------------

Para ejecutar correctamente el modelo y la interfaz gráfica se requiere:

1. MiniZinc (versión 2.6 o superior recomendado):
   - Debe estar instalado en el sistema (agregado al PATH del sistema o en
     las rutas estándar de instalación en Windows, donde la aplicación lo
     detecta automáticamente).
   - Solvers soportados: CBC (por defecto), HiGHS, Gecode, Chuffed, etc.

2. Python (versión 3.10 o superior):
   - Debe incluir la librería estándar `tkinter` para la interfaz gráfica
     (incluida por defecto en Windows y macOS; en distribuciones Linux
     Debian/Ubuntu puede instalarse con `sudo apt-get install python3-tk`).

3. Dependencias de Python (opcionales, solo para el solver de referencia):
   - `numpy` y `scipy` (necesarias únicamente si se desea utilizar el botón
     "Verificar con SciPy" o la bandera `--scipy` en consola).

--------------------------------------------------------------------------------
3. INSTRUCCIONES DE INSTALACIÓN Y EJECUCIÓN
--------------------------------------------------------------------------------

Paso 1: Abrir una terminal en la carpeta raíz del proyecto (donde se encuentran
        `Proyecto.mzn`, `DatosProyecto/`, `MisInstancias/` y
        `ProyectoGUIFuentes/`).

Paso 2: (Opcional) Instalar las dependencias de Python para el solver de
        referencia:
        pip install -r ProyectoGUIFuentes/requirements.txt

Paso 3: Ejecutar la aplicación en cualquiera de los siguientes modos:

--- A. MODO INTERFAZ GRÁFICA (GUI - RECOMENDADO) ---

Desde la carpeta raíz del proyecto:
    python ProyectoGUIFuentes/main.py

(También puede ejecutarse ubicándose dentro de `ProyectoGUIFuentes/` y
corriendo `python main.py`; el sistema resuelve automáticamente tanto los
módulos secundarios como las rutas a `Proyecto.mzn` y `DatosProyecto/`).

Uso dentro de la interfaz gráfica:
1. Presione el botón "Cargar archivo .mpl" para seleccionar una instancia desde
   `DatosProyecto/` o `MisInstancias/`.
2. Verifique o modifique el nombre del solver en el campo "Solver MiniZinc"
   (por defecto `cbc`).
3. Presione el botón "Generar DatosProyecto.dzn y Ejecutar Proyecto.mzn".
   Automáticamente la aplicación:
   - Valida la consistencia de los datos de entrada.
   - Crea/actualiza el archivo `DatosProyecto.dzn`.
   - Ejecuta `Proyecto.mzn` con `DatosProyecto.dzn` mediante MiniZinc.
   - Muestra el tiempo de ejecución, la solución obtenida y el panel de
     verificación automática del cumplimiento de las restricciones
     (conservación de población, presupuesto máximo `ct` y límite de
     movimientos `maxM`).
4. (Opcional) Presione "Verificar con SciPy" para resolver la misma instancia
   con el modelo MILP de referencia en Python y contrastar resultados.

--- B. MODO LÍNEA DE COMANDOS (CLI) ---

1. Ejecutar con MiniZinc desde Python (genera `DatosProyecto.dzn` y corre
   `Proyecto.mzn`):
   python ProyectoGUIFuentes/main.py --cli DatosProyecto/ejemplo_2_4.mpl --solver cbc

2. Ejecutar con el solver de referencia en SciPy:
   python ProyectoGUIFuentes/main.py --cli DatosProyecto/ejemplo_2_4.mpl --scipy

3. Ejecutar directamente desde la CLI de MiniZinc (una vez generado el .dzn):
   minizinc --solver cbc Proyecto.mzn DatosProyecto.dzn

--------------------------------------------------------------------------------
4. FORMATO DE LOS ARCHIVOS DE ENTRADA (.mpl)
--------------------------------------------------------------------------------

Todo archivo `.mpl` cargado en la interfaz o por consola debe seguir la
estructura definida en la Sección 3.1 del enunciado:

- Línea 1:       n (entero, total de personas en la población)
- Línea 2:       m (entero, cantidad de opiniones posibles)
- Línea 3:       p_1, p_2, ..., p_m (m enteros separados por coma; sum(p) = n)
- Línea 4:       v_1, v_2, ..., v_m (m reales en [0, 1] separados por coma)
- Línea 5:       ce_1, ce_2, ..., ce_m (m reales >= 0 separados por coma)
- Líneas 6 a 5+m: m filas de m reales >= 0 separados por coma (matriz c_{i,j})
- Línea 6+m:     ct (real >= 0, presupuesto máximo permitido)
- Línea 7+m:     maxM (entero >= 0, máximo número de movimientos permitido)
================================================================================

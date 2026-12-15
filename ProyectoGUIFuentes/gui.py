"""
Capa de Presentación: interfaz gráfica en Tkinter para cargar instancias,
generar `DatosProyecto.dzn`, invocar los solvers y auditar restricciones.
"""

from __future__ import annotations

from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext
from typing import Any

from archivos import (
    RUTA_DZN_DEFECTO,
    RUTA_EJEMPLO_DEFECTO,
    RUTA_MODELO_DEFECTO,
    extraer_matriz_x_minizinc,
    generar_archivo_dzn,
    parsear_texto_mpl,
)
from modelo import InstanciaMinPol, formatear_resultado_texto, verificar_solucion
from solvers import ejecutar_minizinc, resolver_minpol_scipy


class MinPolGUI:
    """Interfaz gráfica para configurar instancias, generar .dzn y visualizar soluciones."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("MinPol - Minimización de Polarización (ADA II)")
        self.root.geometry("840x720")

        self._construir_interfaz()
        if RUTA_EJEMPLO_DEFECTO.exists():
            self.txt_entrada.insert(
                "1.0", RUTA_EJEMPLO_DEFECTO.read_text(encoding="utf-8")
            )

    def _construir_interfaz(self) -> None:
        barra_superior = tk.Frame(self.root, padx=10, pady=8)
        barra_superior.pack(fill=tk.X)

        tk.Button(
            barra_superior,
            text="Cargar archivo .mpl",
            command=self._cargar_mpl,
        ).pack(side=tk.LEFT, padx=(0, 8))

        tk.Label(barra_superior, text="Solver MiniZinc:").pack(side=tk.LEFT)
        self.var_solver = tk.StringVar(value="cbc")
        tk.Entry(barra_superior, textvariable=self.var_solver, width=10).pack(
            side=tk.LEFT, padx=6
        )

        tk.Button(
            barra_superior,
            text="Generar DatosProyecto.dzn y Ejecutar Proyecto.mzn",
            bg="#1f6feb",
            fg="white",
            font=("Segoe UI", 9, "bold"),
            command=self._ejecutar_flujo_minizinc,
        ).pack(side=tk.LEFT, padx=8)

        tk.Button(
            barra_superior,
            text="Verificar con SciPy",
            command=self._ejecutar_scipy,
        ).pack(side=tk.LEFT)

        tk.Label(
            self.root,
            text="Entrada en formato .mpl (Sección 3.1: n, m, p, v, ce, matriz c, ct, maxM):",
            anchor="w",
            padx=10,
        ).pack(fill=tk.X)
        self.txt_entrada = scrolledtext.ScrolledText(
            self.root, height=11, font=("Consolas", 10)
        )
        self.txt_entrada.pack(fill=tk.BOTH, expand=True, padx=10, pady=(2, 8))

        panel_verif = tk.LabelFrame(
            self.root,
            text="Resumen de Optimalidad y Cumplimiento de Restricciones",
            padx=10,
            pady=6,
            font=("Segoe UI", 9, "bold"),
        )
        panel_verif.pack(fill=tk.X, padx=10, pady=(0, 8))

        self.lbl_polarizacion = tk.Label(
            panel_verif, text="Polarización: -", font=("Consolas", 10, "bold")
        )
        self.lbl_polarizacion.grid(row=0, column=0, sticky="w", padx=(0, 20))

        self.lbl_tiempo = tk.Label(
            panel_verif, text="Tiempo: -", font=("Consolas", 10)
        )
        self.lbl_tiempo.grid(row=0, column=1, sticky="w")

        self.lbl_restriccion_pob = tk.Label(
            panel_verif, text="Población: pendiente", font=("Consolas", 9)
        )
        self.lbl_restriccion_pob.grid(row=1, column=0, sticky="w", pady=(4, 0), padx=(0, 20))

        self.lbl_restriccion_costo = tk.Label(
            panel_verif, text="Presupuesto: pendiente", font=("Consolas", 9)
        )
        self.lbl_restriccion_costo.grid(row=1, column=1, sticky="w", pady=(4, 0), padx=(0, 20))

        self.lbl_restriccion_movs = tk.Label(
            panel_verif, text="Movimientos: pendiente", font=("Consolas", 9)
        )
        self.lbl_restriccion_movs.grid(row=1, column=2, sticky="w", pady=(4, 0))

        tk.Label(
            self.root, text="Salida detallada del solver:", anchor="w", padx=10
        ).pack(fill=tk.X)
        self.txt_salida = scrolledtext.ScrolledText(
            self.root, height=12, font=("Consolas", 10)
        )
        self.txt_salida.pack(fill=tk.BOTH, expand=True, padx=10, pady=(2, 10))

    def _actualizar_panel_verificacion(
        self,
        instancia: InstanciaMinPol,
        verif: dict[str, Any] | None,
        tiempo_ms: float,
    ) -> None:
        self.lbl_tiempo.config(text=f"Tiempo: {tiempo_ms:.2f} ms")
        if verif is None:
            self.lbl_polarizacion.config(text="Polarización: ver salida", fg="#24292f")
            self.lbl_restriccion_pob.config(text="Población: ver salida", fg="#57606a")
            self.lbl_restriccion_costo.config(text="Presupuesto: ver salida", fg="#57606a")
            self.lbl_restriccion_movs.config(text="Movimientos: ver salida", fg="#57606a")
            return

        color_ok = "#1a7f37"
        color_err = "#cf222e"

        self.lbl_polarizacion.config(
            text=f"Polarización: {verif['polarizacion']}", fg="#0969da"
        )
        self.lbl_restriccion_pob.config(
            text=(
                f"[{'CUMPLE' if verif['poblacion_ok'] else 'FALLA'}] "
                f"Población: {verif['poblacion_total']}/{instancia.n}"
            ),
            fg=color_ok if verif["poblacion_ok"] else color_err,
        )
        self.lbl_restriccion_costo.config(
            text=(
                f"[{'CUMPLE' if verif['costo_ok'] else 'FALLA'}] "
                f"Costo: {verif['costo_total']}/{instancia.ct}"
            ),
            fg=color_ok if verif["costo_ok"] else color_err,
        )
        self.lbl_restriccion_movs.config(
            text=(
                f"[{'CUMPLE' if verif['movimientos_ok'] else 'FALLA'}] "
                f"Movimientos: {verif['movimientos']}/{instancia.max_movs}"
            ),
            fg=color_ok if verif["movimientos_ok"] else color_err,
        )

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
        solver = self.var_solver.get().strip() or "cbc"
        exito, salida, tiempo_ms = ejecutar_minizinc(
            RUTA_MODELO_DEFECTO, ruta_dzn, solver=solver
        )

        encabezado = (
            f"[Archivo generado: {ruta_dzn.resolve()}]\n"
            f"[Solver: {solver} | Tiempo: {tiempo_ms:.2f} ms]\n"
        )

        if not exito:
            self._actualizar_panel_verificacion(instancia, None, tiempo_ms)
            self._mostrar_salida(f"{encabezado}\n{salida}")
            messagebox.showwarning("MiniZinc", salida)
            return

        matriz_x = extraer_matriz_x_minizinc(salida, instancia.m)
        if matriz_x is not None:
            verif = verificar_solucion(instancia, matriz_x)
            self._actualizar_panel_verificacion(instancia, verif, tiempo_ms)
            resumen = (
                f"\n--- Verificación Automática de Restricciones ---\n"
                f"Población conservada: {verif['poblacion_total']} / {instancia.n} "
                f"({'CUMPLE' if verif['poblacion_ok'] else 'NO CUMPLE'})\n"
                f"Presupuesto usado:    {verif['costo_total']} / {instancia.ct} "
                f"({'CUMPLE' if verif['costo_ok'] else 'NO CUMPLE'})\n"
                f"Movimientos usados:   {verif['movimientos']} / {instancia.max_movs} "
                f"({'CUMPLE' if verif['movimientos_ok'] else 'NO CUMPLE'})\n"
            )
            self._mostrar_salida(f"{encabezado}\n{salida}\n{resumen}")
        else:
            self._actualizar_panel_verificacion(instancia, None, tiempo_ms)
            self._mostrar_salida(f"{encabezado}\n{salida}")

    def _ejecutar_scipy(self) -> None:
        instancia = self._leer_instancia_ui()
        if instancia is None:
            return
        try:
            res = resolver_minpol_scipy(instancia)
            self._actualizar_panel_verificacion(instancia, res, res["tiempo_ms"])
            self._mostrar_salida(formatear_resultado_texto(res, instancia))
        except Exception as exc:
            messagebox.showerror("Error en solver SciPy", str(exc))
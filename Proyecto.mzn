% ==============================================================================
% Proyecto II - Análisis de Algoritmos II (Universidad del Valle)
% Problema: Minimizar la Polarización presente en una Población (MinPol)
% Modelo Genérico MILP en MiniZinc (compatible con solvers MIP como CBC / HiGHS)
% ==============================================================================

% ------------------------------------------------------------------------------
% 1. PARÁMETROS DE ENTRADA (leídos desde DatosProyecto.dzn)
% ------------------------------------------------------------------------------
int: n;                          % Número total de personas en la población
int: m;                          % Número de opiniones posibles (1..m)
array[1..m] of int: p;           % p[i]: personas con opinión inicial i (sum(p) = n)
array[1..m] of float: v;         % v[i] in [0, 1]: valor real de la opinión i
array[1..m] of float: ce;        % ce[i]: costo extra al mover hacia opinión i si p[i] == 0
array[1..m, 1..m] of float: c;   % c[i,j]: costo base de mover 1 persona de i a j
float: ct;                       % Presupuesto máximo permitido (costo total)
float: maxM;                     % Se valida que sea entero positivo; float permite emitir error descriptivo

% ------------------------------------------------------------------------------
% 1.1 VALIDACIÓN DE PARÁMETROS (se aplica también al ejecutar un .dzn directo)
% ------------------------------------------------------------------------------
constraint assert(n > 0, "n debe ser un entero positivo", true);
constraint assert(m > 0, "m debe ser un entero positivo", true);
constraint assert(forall(i in 1..m)(p[i] >= 0),
    "Cada p[i] debe ser un entero no negativo", true);
constraint assert(sum(i in 1..m)(p[i]) == n,
    "La suma de p debe ser igual a n", true);
constraint assert(forall(i in 1..m)(v[i] >= 0.0 /\ v[i] <= 1.0),
    "Cada v[i] debe pertenecer al intervalo [0, 1] y ser finito", true);
constraint assert(forall(i, j in 1..m)(c[i, j] >= 0.0 /\ c[i, j] < infinity),
    "Cada c[i,j] debe ser no negativo y finito", true);
constraint assert(forall(i in 1..m)(ce[i] >= 0.0 /\ ce[i] < infinity),
    "Cada ce[i] debe ser no negativo y finito", true);
constraint assert(ct >= 0.0 /\ ct < infinity,
    "ct debe ser no negativo y finito", true);
constraint assert(maxM > 0.0 /\ maxM < infinity /\ maxM == floor(maxM),
    "maxM debe ser un entero estrictamente positivo", true);
constraint assert(forall(i in 1..m)(c[i, i] == 0.0),
    "La diagonal de c debe ser cero", true);

% ------------------------------------------------------------------------------
% 2. PARÁMETROS DERIVADOS
% ------------------------------------------------------------------------------
% Permutación que ordena las opiniones de menor a mayor valor v[i].
% Necesario porque la mediana depende del orden de los valores v[i],
% mientras que los movimientos |j - i| usan los índices originales.
array[1..m] of 1..m: orden = arg_sort(v);

% Posición de la mediana en una población de tamaño n.
% Para minimizar sum(p'_j * |v_j - mu|), el elemento en la posición floor(n/2) + 1
% alcanza el mismo valor óptimo que cualquier mediana en [v_(n/2), v_(n/2+1)].
int: H = (n div 2) + 1;

% Costo unitario real de trasladar 1 persona de la opinión i a la opinión j:
%   - Si i == j: 0.0 (permanecer en la misma opinión no tiene costo).
%   - Si p[j] > 0: c[i,j] * (1 + p[i] / n)
%   - Si p[j] == 0: c[i,j] * (1 + p[i] / n) + ce[j]
array[1..m, 1..m] of float: costo_unit = array2d(1..m, 1..m, [
    if i == j then 0.0
    else c[i, j] * (1.0 + int2float(p[i]) / int2float(n))
         + (if p[j] == 0 then ce[j] else 0.0 endif)
    endif
    | i in 1..m, j in 1..m
]);

% ------------------------------------------------------------------------------
% 3. VARIABLES DE DECISIÓN Y AUXILIARES
% ------------------------------------------------------------------------------
% x[i,j]: número entero de personas que pasan de la opinión inicial i a la final j.
array[1..m, 1..m] of var 0..n: x;

% p_final[j]: población resultante con opinión j después de los traslados.
array[1..m] of var 0..n: p_final;

% y[k]: variable binaria que vale 1 si la mediana de la población final cae
% en la k-ésima opinión ordenada según v (es decir, en la opinión orden[k]).
array[1..m] of var 0..1: y;

% z[j,k]: variable continua auxiliar para linealizar el producto p_final[orden[j]] * y[k].
array[1..m, 1..m] of var 0.0..int2float(n): z;

% ------------------------------------------------------------------------------
% 4. RESTRICCIONES DEL MODELO
% ------------------------------------------------------------------------------
% R1. Conservación de la población inicial:
% Todas las personas que parten de la opinión i deben quedar asignadas a alguna opinión j.
constraint forall(i in 1..m)(
    sum(j in 1..m)(x[i, j]) == p[i]
);

% R2. Definición de la distribución final:
% La población final en j es la suma de todas las personas que llegan a j desde cualquier i.
constraint forall(j in 1..m)(
    p_final[j] == sum(i in 1..m)(x[i, j])
);

% R3. Restricción presupuestaria:
% El costo total de los traslados no puede superar el presupuesto ct.
constraint sum(i in 1..m, j in 1..m)(
    costo_unit[i, j] * int2float(x[i, j])
) <= ct;

% R4. Límite máximo de movimientos:
% Mover 1 persona de i a j equivale a |j - i| movimientos en los índices originales.
constraint sum(i in 1..m, j in 1..m)(
    abs(j - i) * x[i, j]
) <= maxM;

% R5. Unicidad de la mediana:
% Exactamente una opinión ordenada k es seleccionada como la mediana.
constraint sum(k in 1..m)(y[k]) == 1;

% R6. Cota inferior para la mediana:
% Si y[k] == 1, la población acumulada hasta la k-ésima opinión ordenada es >= H.
constraint forall(k in 1..m)(
    sum(j in 1..k)(p_final[orden[j]]) >= H * y[k]
);

% R7. Cota superior para la mediana:
% Si y[k] == 1 (k >= 2), la población acumulada estrictamente antes de k es <= H - 1.
% Si y[k] == 0, la cota derecha queda (H - 1) + n, lo cual es trivialmente cierto.
constraint forall(k in 2..m)(
    sum(j in 1..k-1)(p_final[orden[j]]) <= (H - 1) + n * (1 - y[k])
);

% R8. Linealización de McCormick para z[j,k] = p_final[orden[j]] * y[k]:
%   - Si y[k] == 0 => z[j,k] <= 0 => z[j,k] = 0.
%   - Si y[k] == 1 => z[j,k] <= p_final[orden[j]] y z[j,k] >= p_final[orden[j]] => z[j,k] = p_final[orden[j]].
constraint forall(j in 1..m, k in 1..m)(
    z[j, k] <= int2float(n) * int2float(y[k]) /\
    z[j, k] <= int2float(p_final[orden[j]]) /\
    z[j, k] >= int2float(p_final[orden[j]]) - int2float(n) * (1.0 - int2float(y[k]))
);

% ------------------------------------------------------------------------------
% 5. FUNCIÓN OBJETIVO
% ------------------------------------------------------------------------------
% Minimizar Pol(p', v) = sum_{j=1..m} p'_j * |v_j - mediana(p', v)|
var float: polarizacion = sum(j in 1..m, k in 1..m)(
    abs(v[orden[j]] - v[orden[k]]) * z[j, k]
);

solve minimize polarizacion;

% ------------------------------------------------------------------------------
% 6. FORMATO DE SALIDA
% ------------------------------------------------------------------------------
output [
    "Polarizacion optima: ", show_float(0, 6, polarizacion), "\n",
    "Costo utilizado: ", show_float(0, 4, sum(i in 1..m, j in 1..m)(costo_unit[i, j] * int2float(x[i, j]))), " / ", show(ct), "\n",
    "Movimientos usados: ", show(sum(i in 1..m, j in 1..m)(abs(j - i) * x[i, j])), " / ", show(maxM), "\n",
    "Distribucion final: ", show(p_final), "\n",
    "Mediana (indice original): ", show([orden[k] | k in 1..m where fix(y[k]) == 1]), "\n",
    "Matriz de traslados x:\n"
] ++ [
    show([x[i, j] | j in 1..m]) ++ "\n" | i in 1..m
];

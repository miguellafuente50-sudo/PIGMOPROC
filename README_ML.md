# PIGMOPROC — módulo ML v1 (sin modelos entrenados)

Complemento para el backend existente. No sustituye `backend/main.py`, `backend/database.py`, `backend/models`, `backend/services`, las migraciones, los notebooks, `.env`, `requirements.txt` ni el Dockerfile. No contiene archivos Joblib, datasets reales ni secretos. La plantilla CSV es ficticia y demasiado pequeña para entrenar.

## 1. Instalación

Desde la raíz de PIGMOPROC, extraer el ZIP conservando las rutas. Haz una copia de seguridad si ya existe `backend/ml` o alguno de los archivos nuevos. No eliminar volúmenes existentes.

```text
backend/ml/                 # código del módulo
requirements-ml.txt         # dependencias nuevas (Python 3.11)
compose.ml.yml               # extensión del compose existente
.env.ml.example              # variables documentadas, no es un secreto real
README_ML.md
 tests/test_pigml.py
 ejemplos_ml/plantilla_diaria.csv
```

### Dependencias

Revisa `requirements.txt` y añade las dependencias de `requirements-ml.txt`. Si no hay entradas ya existentes de estas librerías, puedes hacerlo así una sola vez:

```bash
printf '\n# PIGMOPROC ML\n' >> requirements.txt
cat requirements-ml.txt >> requirements.txt
```

Se añaden las líneas al archivo principal porque el Dockerfile anterior sólo copiaba `requirements.txt` antes de instalar. No uses `-r requirements-ml.txt` salvo que copies también ese archivo antes del `pip install`. Resuelve duplicados o versiones incompatibles si ya tienes NumPy, pandas, scikit-learn, Joblib, multipart o HTTPX en requirements. Se fijan versiones que se han probado en este entorno; no se ha construido aquí la imagen Docker del usuario.

### FastAPI

En `backend/main.py`, después de crear `app = FastAPI(...)`, añade:

```python
from backend.ml.api import router as ml_router

app.include_router(ml_router)
```

No reemplaces tu aplicación ni los endpoints existentes.

### Variables de entorno

En `.env`, añadir las variables del archivo `.env.ml.example`. Configura `PIGML_EMPRESA` con el ID real de tu empresa en PostgreSQL. El ejemplo usa 1 sólo como ilustración. Genera un token de administrador para usar **únicamente en el servidor y en pruebas locales**:

```bash
python -c 'import secrets; print(secrets.token_urlsafe(48))'
```

Copia ese valor a `PIGML_TOKEN`. No lo envíes al repositorio, no lo pongas en un frontend ni lo compartas. El router deniega las peticiones si el token no está configurado correctamente. Es un router administrativo **de una sola empresa por configuración**, no un sistema de autenticación multiusuario/multitenant completo. Antes de exponerlo a Internet sustituir la dependencia `empresa_autorizada` por autenticación y permisos reales del proyecto (identidad de usuario, empresa, roles, auditoría). Usar TLS, límites de tamaño en proxy y cuotas. No publicar el directorio de artefactos.

### Docker

El compose de extensión conserva el backend y PostgreSQL originales y añade un trabajador separado que lee una cola persistente. El backend y el trabajador comparten el volumen `pigml_artifacts`. Si tu archivo base se llama `compose.yml` o tiene otro nombre, sustituye `docker-compose.yml` en los comandos. Ejecuta desde la raíz:

```bash
docker compose -f docker-compose.yml -f compose.ml.yml config --quiet
docker compose -f docker-compose.yml -f compose.ml.yml up -d --build
docker compose -f docker-compose.yml -f compose.ml.yml ps
docker compose -f docker-compose.yml -f compose.ml.yml logs --tail=100 ml-worker
```

Este complemento usa `build: .` y `.env`, como la infraestructura previa. Si tu servicio backend usa un Dockerfile alternativo, cambia el build del worker al mismo Dockerfile. Si el contenedor usa un usuario no root, asegúrate de que ambos tienen permiso de escritura en el volumen compartido. `tzdata` o la base IANA del sistema son necesarias para el adaptador PostgreSQL. El código ML no requiere migraciones: registra trabajos, datasets y versiones en SQLite dentro del volumen local, no en la base productiva. Diseñado para una instancia y almacenamiento local (no NFS ni varios hosts). Para despliegue distribuido, migrar a PostgreSQL y un gestor de trabajos apropiado. No ejecutes `docker compose down -v`: borraría volúmenes.

### Pruebas

```bash
docker compose -f docker-compose.yml -f compose.ml.yml run --rm \
  -v "$PWD:/app" -w /app backend python -m unittest discover -s tests -p test_pigml.py -v
```

Después puedes ejecutar todas las pruebas existentes sin `-p test_pigml.py`. Si conservas las 38 anteriores, tendrás 55 pruebas (asumiendo que no has añadido otras). Se han ejecutado 17 pruebas nuevas en el entorno de creación del ZIP con datos sintéticos temporales. No se han guardado modelos de esas pruebas. No se ha comprobado el compose en Docker ni la extracción contra una instancia real de PostgreSQL/PostGIS: no estaban disponibles. Los esquemas y nombres SQL se han contrastado con el ZIP de modelos/migraciones previo, no con tu base de datos local actual.

## 2. Contrato de datos: formato diario v1

El objetivo de esta nueva etapa es entrenar con datos **nuevos**, no forzar un modelo a partir del histórico de 2014. El CSV maestro antiguo y las exportaciones del notebook tienen otro esquema y no pueden subirse directamente. Si se desea usarlos, elaborar un adaptador separado que preserve el significado de las mediciones y fechas y no invente registros diarios. El módulo incluye extracción de las tablas actuales y una plantilla de importación canónica.

Una fila por empresa, ciclo y día completo. `id_empresa`, `id_granja`, `id_piscina`, `id_ciclo` son identificadores estables, de máximo 100 caracteres alfanuméricos, guion o guion bajo. Para integración con PostgreSQL, usar IDs reales de la BD. El CSV se limita a la empresa autorizada, pero **no verifica que los IDs existan en las tablas productivas**: es un snapshot administrativo, no una importación a producción. `fecha`, `fecha_siembra`: YYYY-MM-DD. La fecha es el día local de la granja; no mezclar zonas en el mismo ciclo. Las filas deben referirse a información disponible al final del día indicado, sin reconstruir retrospectivamente features a partir de datos posteriores. Subir días completos, nunca un día parcial. Las fechas posteriores al corte se rechazan.

| Campo | Unidad / regla |
|---|---|
| `area_ha` | hectáreas, positiva, constante en el ciclo |
| `poblacion_siembra` | individuos enteros, positiva, constante |
| `peso_siembra_mg` | mg por individuo, opcional, constante |
| `peso_g` | g por individuo; vacío en días sin muestreo |
| `poblacion_estimada` | individuos enteros; vacío cuando no se midió/estimó; no superior a la siembra (traslados no soportados) |
| `alimento_kg` | kg **suministrados durante ese día completo**; cero sólo si se confirmó que no se suministró; vacío si se desconoce |
| `temperatura_c` | °C, media diaria, opcional |
| `oxigeno_mg_l` | mg/L, media diaria, opcional |
| `salinidad_ppt` | ppt, media diaria, opcional |
| `ph` | 0–14, media diaria, opcional |
| `cosecha` | `ninguna` si se sabe que no hubo retiros, `parcial`, `final`, `desconocida` si no puede verificarse |

No rellenar días sin mediciones con ceros. No repetir el peso semanal en todas las filas; registrar el día de medición. No reutilizar IDs de ciclo ni piscina física. No mezclar empresas. No introducir eventos futuros en features. Filas posteriores a una cosecha final se rechazan. El snapshot es una versión inmutable (SHA-256); cada nuevo envío debe contener el conjunto completo de observaciones que se quiera usar, no sólo el incremento del último día. Si se sube una corrección, generar un snapshot nuevo. El histórico productivo permanente se mantiene en PostgreSQL; el snapshot es para ML. Los IDs de snapshot y los modelos quedan separados por empresa.

## 3. Qué aprende cada modelo

- Crecimiento: `peso(t+7) - peso(t)` en g, con dos muestreos exactamente separados 7 días. Se permiten incrementos negativos observados; no se impone crecimiento positivo ficticio.
- Mortalidad: `1 - (N(t+7)/N(t))**(1/7)` en fracción diaria. Sólo intervalos con población final positiva no superior a la inicial y sin retiradas. Excluye cierres completos, raleos, eventos desconocidos y aumentos de población. Modela pérdidas aparentes ordinarias; no predice enfermedades, mortalidad catastrófica ni supervivencia observada individualmente.
- Alimentación: suma de alimento suministrado en los días t+1 a t+7, con los siete totales diarios conocidos. Predice decisiones históricas de suministro, no consumo real, no dosis óptima ni una recomendación alimentaria.

Para los tres objetivos se exige registro explícito de ausencia de retiradas durante t y los siete días posteriores. Las entradas usan sólo información hasta el final de t. 19 features: edad, peso y peso de siete días antes, ADG anterior, área, población y peso de siembra, densidades, población actual, supervivencia, biomasa, alimento previo, alimento relativo a biomasa y condiciones del agua de los últimos siete días. La media del agua se calcula con al menos tres días medidos por variable; se conserva un indicador de cobertura. No se inventan mediciones de peso o población. La imputación se ajusta dentro de cada fold. Se omiten FCA y alimento acumulado del contrato v1 porque todavía no existe una reconstrucción consistente a partir de los registros operativos; pueden añadirse versionando las features más adelante.

Candidatos: DummyRegressor (mediana), Ridge, Random Forest y Gradient Boosting, sin GridSearch. XGBoost queda como ampliación, no es dependencia obligatoria. Se usa validación cruzada de cinco folds por piscina física en train. Test combina piscinas disjuntas y un periodo posterior; ningún target de train alcanza el inicio del test. La CV interna no es temporal (la separación temporal se reserva para el test). Métricas: MAE, RMSE, MAE por piscina, sesgo, R², WAPE y porcentaje de aciertos dentro de tolerancia (0,5 g, 0,005 fracción diaria = 0,5 puntos porcentuales, 100 kg). No hay accuracy de clasificación. Los umbrales de tolerancia son ilustrativos.

La política por defecto exige 500 intervalos, 30 piscinas y 50 ciclos, además de 200 filas de train, 50 test, 6 piscinas de test y 5 piscinas de train. Son mínimos orientativos; la combinación de separación temporal y de piscinas puede necesitar bastantes más datos. No exige ciclos finalizados para una predicción de 7 días. La preparación excluye datos sin target válido; no calcula rendimientos de ciclo completo.

Para convertirse en candidato revisable, el modelo debe mejorar el MAE por piscina frente al baseline tanto en CV como en test y quedar por debajo de un umbral absoluto configurado por objetivo. **Por defecto no hay umbral absoluto y no se puede activar ningún modelo**. Un candidato requiere revisión humana documentada antes de activarse; el software no certifica que esa revisión o validación externa haya sido realizada de verdad. No rebajar umbrales sólo para aceptar un modelo. Los mismos conjuntos de test no deben reutilizarse iterativamente para afinar hiperparámetros; registrar validaciones nuevas, temporales y externas. La selección se hace por CV, no por el test. No se reentrena automáticamente al subir datos.

## 4. Uso de la API

Abre `http://127.0.0.1:8000/docs` y pulsa Authorize; introduce el token de servidor en el esquema Bearer. Si tienes otro puerto, ajusta la URL. Todos los endpoints de este router requieren token. Los endpoints de datos y modelos quedan asociados a la empresa configurada en el servidor; no reciben un parámetro de empresa del cliente.

| Método | Ruta | Acción |
|---|---|---|
| POST | `/ml/datasets/csv` | multipart `archivo`: sube un snapshot diario validado |
| POST | `/ml/datasets/postgres` | crea snapshot leyendo las tablas existentes |
| GET | `/ml/datasets` | lista versiones de datos |
| GET | `/ml/datasets/{i}/calidad` | disponibilidad y suficiencia por objetivo |
| POST | `/ml/entrenar/{objetivo}` | encola un entrenamiento |
| GET | `/ml/entrenamientos/{i}` | estado del trabajo, modelo o error |
| POST | `/ml/entrenamientos/{i}/reintentar` | reintenta trabajo fallido |
| GET | `/ml/modelos` | versiones y métricas |
| GET | `/ml/modelos/{i}/metricas` | detalles de la versión |
| POST | `/ml/modelos/{i}/activar` | activa candidato revisado (retira versión anterior) |
| POST | `/ml/modelos/{i}/retirar` | desactiva versión actual |
| POST | `/ml/predecir/{objetivo}` | inferencia de un modelo activo |
| POST | `/ml/proyeccion/7d` | combinación de predicciones y escenarios manuales |

Los valores de objetivo son `crecimiento`, `mortalidad`, `alimentacion`.

### 4.1 Importar CSV

En Swagger, elegir archivo `ejemplos_ml/plantilla_diaria.csv` (modificar la empresa de ejemplo si procede). El snapshot sirve para probar importación, validación y consulta de calidad. No tiene datos suficientes para entrenar. Nunca usar sus valores como parámetros biológicos reales. La API devuelve `dataset_id`; conservarlo. La subida tiene límite de 20 MiB y 200.000 días-ciclo. Configurar también límites HTTP en proxy, ya que el parsing multipart puede empezar antes de aplicar el límite del handler.

### 4.2 Extraer datos desde PostgreSQL

Ejemplo JSON para `/ml/datasets/postgres`:

```json
{"desde":"2025-01-01","hasta":"2025-12-31","zona":"America/Managua","eventos_completos":false}
```

Ajustar fechas (máximo 1096 días completos antes de hoy en la zona elegida) y la zona IANA real de la granja. `eventos_completos=false` es el valor seguro: la ausencia de eventos en la BD no certifica que no los hubo. Con este valor, los días sin evento quedan `desconocida` y no se forman intervalos aptos; cambia a `true` sólo cuando se haya confirmado que los registros de cosechas/retiradas de ese periodo son completos. No implica que los registros de alimentación estén completos; éstos necesitan totales diarios completos.

Se leen `ciclos_productivos`, `piscinas`, `granjas`, `muestreos`, `supervivencia`, `alimentacion`, `parametros_agua`, `cosechas`, con filtro de empresa. No hay escrituras SQL productivas. Para cada día se toma el último muestreo y última estimación poblacional disponibles ese día, la suma de alimentación y la media de agua. No se deriva población desde una fracción de supervivencia sin conocer su definición. No se usan como features registros introducidos después del fin del día de medición; si hubo alimentación tardía, el día queda ausente. Por prudencia, también se descartan etiquetas registradas tarde en esta versión. Los eventos conocidos a fecha de corte sirven para excluir intervalos. Un cierre sin cosecha confirmada queda desconocido. La extracción usa `fecha_registro` para controlar disponibilidad histórica, por lo que un histórico importado hoy en PostgreSQL puede quedar sin mediciones antiguas utilizables; para esos datos, usar CSV con procedencia y fechas de disponibilidad verificadas. No se resuelven revisiones retroactivas de registros; para ello harán falta versiones/auditoría de eventos. Revisar la extracción contra tu BD real antes de usarla en producción. La consulta puede ser costosa; limitar el rango y no exponerla a usuarios sin permisos.

### 4.3 Comprobar y entrenar

Consultar calidad. Si es entrenable, enviar a `/ml/entrenar/crecimiento` (o los otros objetivos):

```json
{"dataset_id":"ID_DEVUELTO_POR_LA_API"}
```

Consultar `/ml/entrenamientos/{i}` con el `trabajo_id`. El trabajador separado procesa la cola y guarda un artefacto privado si el entrenamiento finaliza, incluso si se rechaza para mantener trazabilidad. `completado` no equivale a `activo`. Si no hay datos suficientes, el trabajo acaba `fallido` con el motivo. El mismo dataset, objetivo y política se deduplican; con más datos, subir otra versión. Los modelos no se actualizan por el mero hecho de reiniciar Docker. En un cambio de código/contrato futuro, versionar también las ejecuciones (v1 deduplica por dataset, objetivo y política; no reusar el registro anterior como si fuera un experimento nuevo).

El worker puede probarse también con `python -m backend.ml.worker --once`. Si se mata un worker a mitad de entrenamiento, el trabajo puede quedar en `ejecutando`. **Detener todos los workers primero**; después ejecutar el recuperador y reintentar por API:

```bash
docker compose -f docker-compose.yml -f compose.ml.yml stop ml-worker
docker compose -f docker-compose.yml -f compose.ml.yml run --rm ml-worker python -m backend.ml.worker --recuperar
docker compose -f docker-compose.yml -f compose.ml.yml up -d ml-worker
```

No ejecutar recuperación mientras otro trabajador esté entrenando. No hay scheduler, watchdog, registro de latidos ni reintentos automáticos en v1.

### 4.4 Revisar, activar e inferir

Configurar `PIGML_MAX_MAE_CRECIMIENTO`, `PIGML_MAX_MAE_MORTALIDAD`, `PIGML_MAX_MAE_ALIMENTACION` sólo tras decidir errores máximos admisibles con la explotación (unidades g/7 días, fracción/día y kg/7 días). Reiniciar/recrear servicios tras cambiar `.env`. Evaluar métricas, sesgos, cobertura e impacto económico; validar con datos independientes. Para activar un candidato elegible, `/ml/modelos/{i}/activar` requiere:

```json
{"revision":"Referencia verificable a la evaluación independiente y decisión del responsable"}
```

El texto anterior es un ejemplo de formato, **no una revisión real**. Los modelos rechazados no se pueden activar. Un modelo retirado elegible puede reactivarse para rollback. El artefacto debe coincidir con la versión de scikit-learn y el contrato de features; si no, se rechaza la carga. Los Joblib son deserialización de código: sólo se cargan los creados por este worker desde su volumen privado; no hay subida de Joblib por API. Protege tanto los archivos como el registro.

Para `/ml/predecir/crecimiento`, por ejemplo:

```json
{"dataset_id":"ID_DE_SNAPSHOT_RECIENTE","id_ciclo":"1","fecha":"2025-01-08"}
```

La fecha es opcional: si no se indica, se usa el último día registrado del ciclo, no la última medición disponible. Si ese día no tiene peso, indicar explícitamente el día del muestreo o registrar uno nuevo. El resultado especifica la fecha de origen y destino, el modelo y el snapshot. La predicción se hace al cierre de un día sin retiradas; mortalidad y alimentación requieren población estimada positiva. Se rechazan edad/peso fuera del rango entrenado y cobertura de features presentes inferior al 60 % (umbral provisional); son chequeos mínimos, no detección completa de cambio de distribución. Estados esperables: `SIN_MODELO_ACTIVO`, `DATOS_INSUFICIENTES`, `FUERA_DE_DOMINIO`, `PREDICCION_INCOHERENTE`, `OK`. No se devuelve un número inventado si no existe modelo.

## 5. Conexión con simulación y bioeconomía

`backend/ml/integracion.py` expone `proyectar_7d()`. El endpoint `/ml/proyeccion/7d` puede combinar modelos activos con hipótesis manuales explícitas. Ejemplo de formato usando la plantilla ficticia:

```json
{
  "dataset_id":"ID_DE_SNAPSHOT",
  "id_ciclo":"1",
  "fecha":"2025-01-08",
  "escenarios":{"crecimiento":1.0,"mortalidad":0.001,"alimentacion":500}
}
```

Las hipótesis del ejemplo no han sido calibradas. El crecimiento se expresa en g/7d, mortalidad en fracción/día y alimentación en kg/7d. Si falta un componente, devuelve `INCOMPLETO` con los estados de cada objetivo. Si se usan hipótesis, devuelve `ESCENARIO`. La salida completa incluye peso, población y biomasa actuales y futuros, y alimento semanal. Biomasa se deriva de población × peso / 1000, no se predice independientemente. Es un puente hacia los servicios existentes, que todavía no modifica `planificacion.py`, `optimizacion_cosecha.py` ni `simulacion.py`. El siguiente paso será calcular el beneficio incremental con precios/costes reales y varios escenarios. No extrapolar un modelo de siete días a ciclos enteros mediante recursión no validada. Mantener el planificador previo a la siembra como simulación por escenarios hasta tener cobertura de postlarvas y validación de ciclos completos.

## 6. Archivos y responsabilidades

| Archivo | Responsabilidad |
|---|---|
| `configuracion.py` | horizonte, tolerancias, política y almacenamiento |
| `validacion_datos.py` | contrato diario y calidad |
| `extraccion.py` | lectura de PostgreSQL por empresa |
| `feature_engineering.py` | variables históricas y targets semanales |
| `datasets.py` | separación por piscina y tiempo; CV agrupada |
| `pipelines.py` | candidatos e imputación encapsulada |
| `evaluacion.py` | métricas de regresión y restricciones de salida |
| `entrenamiento.py` | selección por CV y evaluación en test |
| `registro_modelos.py` | snapshots, cola, artefactos, estados y versiones |
| `worker.py` | proceso de entrenamiento separado |
| `inferencia.py` | comprobaciones y predicciones de versión activa |
| `integracion.py` | proyección a siete días con escenarios explícitos |
| `api.py` | endpoints FastAPI |

## 7. Siguiente paso y límites

El módulo no contiene frontend, CRUD de registros productivos, importación de Excel histórico, scheduler automático, autorización por usuario/rol, registro de resultados observados para monitorizar cada predicción, intervalos probabilísticos calibrados, detección avanzada de drift, almacenamiento de artefactos en cloud, CI/CD ni validación externa. No se ha entrenado un modelo real para ninguna granja. El objetivo es tener el ciclo técnico funcionando primero. El siguiente paso lógico es implementar y verificar el flujo de recogida de datos en PostgreSQL, sus validaciones y su trazabilidad, luego conectar el motor económico. Las simulaciones por escenarios continúan disponibles aun sin modelos aprobados. Copiar y respaldar el volumen ML de manera consistente (detener escritura o usar herramientas de backup SQLite; incluir snapshots, Joblib y registro). Conservar los notebooks de investigación y sus modelos experimentales separados del volumen activo.

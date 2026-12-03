# AGENTS.md — ClasiFoto

## Identidad y objetivo del proyecto

ClasiFoto es una aplicación local desarrollada en Python para inventariar, clasificar y organizar fotografías y vídeos en carpetas por año y por viaje.

El objetivo es construir primero un **MVP funcional, seguro, explicable y no destructivo**, según `specs/001-clasifoto-mvp/spec.md`. La aplicación debe:

1. Explorar recursivamente una carpeta de origen por ejecución, con una carpeta de destino.
2. Detectar archivos multimedia compatibles, inicialmente imágenes JPG/JPEG, PNG y HEIC, y vídeos MP4.
3. Extraer y normalizar metadatos disponibles sin asumir que todos los archivos contienen los mismos campos.
4. Clasificar los elementos por año y mes y agrupar viajes por cantidad y proximidad temporal, según los umbrales de la especificación. La ubicación GPS no determina los viajes del MVP.
5. Copiar los archivos y mostrar el resultado, motivos de asignación y errores al terminar. Las correcciones posteriores quedan a cargo del usuario, fuera de ClasiFoto en el MVP.
6. Copiar los archivos a una estructura de destino, conservando intactos los originales.
7. Mantener un inventario local, procesar nuevas incorporaciones de forma incremental y registrar las operaciones.

El funcionamiento básico debe ser local. No se deben enviar archivos multimedia ni sus metadatos a servicios externos sin autorización expresa.

## Documentación obligatoria

Antes de modificar código:

1. Leer `docs/constitution.md`.
2. Leer `specs/001-clasifoto-mvp/spec.md` y comprobar que es la especificación activa.
3. Inspeccionar la estructura real del repositorio y sus archivos de configuración.
4. Revisar las decisiones y convenciones ya existentes antes de crear módulos o dependencias.

La constitución define principios innegociables. La especificación define el comportamiento funcional aprobado. Este archivo define cómo debe trabajar el agente en el repositorio.

Si falta documentación, hay contradicciones o una decisión funcional importante no está especificada, no inventar requisitos: explicar el bloqueo y preguntar.

## Alcance del MVP

### Incluido

- Escaneo recursivo de carpetas dentro de la ruta especificada por el usuario.
- Imágenes JPG, JPEG, PNG y HEIC.
- Vídeos MP4.
- Extracción de fechas de captura/grabación cuando estén disponibles. La fecha de modificación del archivo es el último recurso y se informa como estimada.
- Clasificación por año y mes; los archivos sin año van a `SIN_AÑO` y los que tienen año pero no mes van a `SIN_MES` dentro del año.
- Detección de viajes cuando hay más de 40 fotos y vídeos (sin contar capturas) en menos de siete días. Dos días con menos de 10 fotos o vídeos separan viajes. GPS no interviene en la detección.
- Clasificación de capturas identificadas por “screenshot” o “captura” en el nombre, sin distinguir mayúsculas, bajo una única carpeta `Capturas` por año.
- Gestión de elementos con fechas o metadatos incompletos, informando de los datos utilizados.
- Detección de duplicados exactos mediante SHA-256.
- Copia no destructiva a una estructura de destino.
- Informe al terminar con asignaciones, motivos, duplicados omitidos y errores.
- Omisión de copias ya existentes en ejecuciones posteriores; si el archivo de origen cambió, notificarlo y conservar la copia previa.
- Manifiesto JSON local en el destino para inventario, asignaciones y estado de operaciones.
- Registro de errores y operaciones.
- Pruebas automatizadas de la lógica crítica.

### Fuera del MVP, salvo aprobación expresa

- Reconocimiento de personas o reconocimiento facial.
- Clasificación semántica del contenido visual mediante IA.
- Identificación automática de monumentos u objetos.
- Detección de duplicados visuales mediante pHash.
- Procesamiento avanzado de formatos RAW y TIFF.
- Edición, transcodificación o compresión de fotos y vídeos.
- Sincronización cloud.
- Borrado automático de originales o duplicados.

## Arquitectura y separación de responsabilidades

Mantener separadas estas áreas siguiendo los módulos planos que ya existen:

```text
src/
└── clasifoto/
    ├── cli.py             # Comandos `organize` y `report`; salida en español
    ├── application.py     # Coordinación del flujo completo
    ├── scanner.py         # Descubrimiento de archivos y validación de rutas
    ├── media.py           # Modelo normalizado de imagen/vídeo
    ├── models.py          # Asignaciones, resultados e informes del dominio
    ├── metadata.py        # Extracción local y normalización de fechas
    ├── classification.py  # Clasificación por año, mes, capturas y viajes
    ├── manifest_store.py  # Lectura, validación y actualización del JSON
    ├── integrity.py       # Hashes y comparación exacta de contenido
    ├── organizer.py       # Planificación de destino, deduplicación y copia
    └── reporting.py       # Resumen de ejecución y consulta posterior

tests/
specs/001-clasifoto-mvp/
```

No crear módulos duplicados ni estructuras de paquetes anidados salvo que una necesidad aprobada lo justifique. La clasificación debe seguir siendo probada sin CLI, manifiesto ni archivos del usuario; usar directorios temporales y lectores simulados en tests.

## Reglas específicas para imágenes y vídeos

- No asumir que imágenes y vídeos utilizan el mismo esquema de metadatos.
- Para imágenes, comprobar `EXIF:DateTimeOriginal`, `XMP:DateCreated` e `IPTC:DateCreated`.
- Para MP4, comprobar los campos QuickTime `CreateDate`, `CreationDate` y `MediaCreateDate`.
- Usar ExifTool local en modo de lectura para imágenes y MP4. Comprobar su disponibilidad y manejar los errores por archivo; no asumir que todos los medios contienen fechas.
- No se requiere FFprobe ni FFmpeg en el MVP. No convertir, recodificar ni alterar medios.
- Si un medio no contiene fecha original, aplicar la fecha de modificación solo como último recurso y marcarla como estimada; si no se puede determinar el año, asignar `SIN_AÑO`.
- Conservar la extensión y el contenido original durante la copia.
- No generar miniaturas ni extraer fotogramas de vídeo salvo que se incorpore expresamente a la especificación.

## Criterios de clasificación

- Priorizar la fecha original de captura/grabación disponible en los metadatos.
- Usar la fecha de modificación del sistema de archivos solo como último recurso; marcarla como estimada e informar su procedencia.
- Registrar la fuente de la fecha y si es original, estimada o desconocida.
- Detectar viajes cuando haya más de 40 fotos y vídeos no identificados como capturas dentro de un intervalo inferior a siete días.
- Separar viajes cuando haya dos días con menos de 10 fotos o vídeos.
- No utilizar GPS para detectar o separar viajes en el MVP.
- Identificar capturas por “screenshot” o “captura” en el nombre del archivo, sin distinguir mayúsculas, y guardarlas en una única carpeta `Capturas` por año.
- Al finalizar, explicar la asignación y su motivo. Las correcciones posteriores son responsabilidad del usuario y no se gestionan en la aplicación durante el MVP.

Los umbrales corresponden exactamente a la especificación: más de 40 elementos en una ventana inferior a 168 horas; dos días naturales consecutivos con menos de 10 elementos combinados marcan pausa, y esos elementos quedan en el mes. Las capturas y los elementos sin fecha completa no cuentan para viajes. Los viajes se ubican según el inicio y conservan la numeración del manifiesto. No añadir criterios geográficos.

## Integridad y seguridad de archivos

- Copiar por defecto; no mover ni borrar.
- No sobrescribir archivos en destino silenciosamente.
- Ante nombres coincidentes con contenidos distintos, añadir un sufijo determinista y registrar el conflicto.
- Ante duplicados exactos, indexar mediante SHA-256 y confirmar la igualdad comparando bytes antes de declarar el duplicado; conservar una sola copia en todo el destino y mantener intactos todos los originales.
- Si duplicados del origen recibirían asignaciones distintas, elegir el representante por primera ruta relativa en orden alfabético sin distinguir mayúsculas e informar de las rutas omitidas y de la copia conservada.
- Ante contenidos diferentes con el mismo nombre de destino, añadir el siguiente sufijo numérico libre antes de la extensión.
- Registrar ruta de origen, destino, operación, estado, fecha y error si lo hubiera.
- No marcar una operación parcial como completada.
- Evitar que la carpeta de destino se vuelva a escanear como origen.
- Gestionar enlaces simbólicos de forma explícita para evitar ciclos.
- No utilizar fotografías personales reales en tests ni incorporarlas al repositorio.

## Manifiesto y procesamiento incremental

- Utilizar `.clasifoto-manifest.json` en la raíz del destino para inventario, metadatos normalizados, viajes y operaciones.
- No almacenar el contenido binario de fotos o vídeos en el manifiesto.
- Actualizar el manifiesto de forma atómica; si es ilegible o inválido, no reemplazarlo ni continuar con copias.
- Identificar archivos ya procesados para no volver a copiarlos. Si el origen cambia después de la copia, no actualizar ni duplicar silenciosamente el destino: notificarlo y conservar la copia existente.
- Buscar duplicados exactos en todo el destino, incluidos archivos que existían antes de la primera ejecución; no asumir que el manifiesto los inventaría.
- No asumir que una ruta identifica para siempre el mismo contenido.
- Mantener las migraciones o cambios de esquema controlados.
- No guardar información personal innecesaria.

## Dependencias y herramientas

La versión objetivo es Python 3.12 o superior, salvo restricción del entorno.

El núcleo Python usa la biblioteca estándar y no tiene dependencias de paquetes Python de ejecución. ExifTool es un requisito externo para extraer metadatos originales de imágenes y vídeos; si falta o falla, la ejecución continúa con los datos disponibles, puede usar la fecha de modificación como estimada y se informa el resultado parcial. No se requieren Pillow, FFprobe, FFmpeg, pytest, Ruff ni Streamlit para el MVP actual. No añadirlos sin necesidad aprobada.

## Comandos

No inventar comandos. Inspeccionar `pyproject.toml`, `requirements.txt`, `Makefile` y la estructura real antes de ejecutar.

Ejecutar desde la raíz del repositorio. El proyecto usa módulos bajo `src/` y aún no define un comando instalado ni un punto de entrada de paquete, por lo que hay que establecer `PYTHONPATH=src`:

- Organizar una carpeta: `PYTHONPATH=src python3 -m clasifoto organize RUTA_ORIGEN RUTA_DESTINO`
- Consultar el último informe: `PYTHONPATH=src python3 -m clasifoto report RUTA_DESTINO`
- Mostrar ayuda: `PYTHONPATH=src python3 -m clasifoto --help`
- Tests: `PYTHONPATH=src python3 -m unittest discover -s tests -v`
- Comprobación sintáctica: `PYTHONPATH=src python3 -m compileall -q src tests`

Requiere Python 3.12 o superior y ExifTool disponible en `PATH`. `organize` requiere origen y destino como argumentos posicionales; deben ser carpetas distintas y no estar anidadas. No existe modo de previsualización: la ejecución copia archivos y escribe el manifiesto en el destino. Los códigos de salida son 0 (completada), 1 (parcial) y 2 (fallida).

## Estilo y convenciones

- Type hints en funciones y métodos.
- PEP 8; `snake_case` para módulos, funciones y variables; `PascalCase` para clases.
- Código e identificadores en inglés.
- Documentación y textos de interfaz en español.
- Preferir `pathlib.Path` para rutas.
- Mantener mensajes operativos en español; la salida de informe se escribe en la CLI mediante `print`, y el núcleo no debe imprimir directamente.
- Gestionar los errores por archivo para que un elemento corrupto no interrumpa todo el lote.
- No silenciar excepciones ni registrar metadatos personales innecesarios.
- Mantener funciones pequeñas, responsabilidades claras y dependencias desacopladas.
- Evitar rutas, extensiones y umbrales hardcodeados cuando deban ser configurables.

## Reglas de trabajo del agente

- No implementar funcionalidades fuera de la especificación activa.
- No cambiar la arquitectura completa para resolver una tarea localizada.
- No añadir dependencias sin explicar por qué son necesarias.
- No modificar ni eliminar archivos personales del usuario.
- No ejecutar operaciones reales de organización sin una acción explícita.
- No sobrescribir copias existentes en silencio; notificar cambios en el origen.
- No incorporar servicios externos, IA o reconocimiento facial al MVP sin aprobación.
- Si hay una decisión funcional importante sin resolver, preguntar antes de implementarla.
- Mantener los cambios acotados y explicar cualquier desviación de la especificación.

## Pruebas mínimas esperadas

Añadir o actualizar pruebas para las áreas afectadas. Como mínimo, la suite debe cubrir:

- Escaneo recursivo y filtrado de extensiones.
- Extracción de metadatos de imágenes.
- Extracción de metadatos MP4 y ausencia de metadatos.
- Precedencia de fechas y fuentes de fallback.
- Fechas originales, fecha de modificación como último recurso y ausencia de fecha.
- Detección de capturas y organización anual de capturas.
- Conteo de más de 40 elementos en menos de siete días y separación tras dos días con menos de 10 elementos.
- Ubicación de viajes que cruzan el límite entre meses.
- SHA-256 y duplicados exactos.
- Conflictos de nombres.
- Copia y conservación de originales.
- Fallos parciales de lectura y copia.
- Persistencia del manifiesto JSON y procesamiento incremental, incluidos cambios detectados en el origen.

Utilizar medios sintéticos o fixtures creados para las pruebas. No depender de servicios externos en la suite normal.

## Al terminar cualquier tarea

1. Ejecutar los tests pertinentes y, cuando sea posible, la suite completa.
2. Ejecutar Ruff si está configurado.
3. Comprobar que no se han modificado originales ni datos personales.
4. Verificar el cumplimiento de `docs/constitution.md` y `specs/001-clasifoto-mvp/spec.md`.
5. Informar de los archivos modificados, decisiones tomadas y comandos ejecutados.
6. Indicar los resultados reales de las verificaciones y cualquier comprobación que no haya podido ejecutarse.

# Plan 001 — MVP de ClasiFoto

> **Fuente funcional:** `specs/001-clasifoto-mvp/spec.md`, RF-1 a RF-20.

## Estructura de módulos

El núcleo se mantendrá independiente de la CLI y de los servicios externos. La CLI será un adaptador delgado; las reglas de clasificación se podrán probar sin interfaz, lectura/escritura del manifiesto ni archivos personales.

| Área | Responsabilidad | RF cubiertos |
|---|---|---|
| `cli` | Recibir origen y destino, iniciar una ejecución y presentar el resumen en español; no contiene reglas de clasificación. | RF-2, RF-18, RF-19 |
| `application` | Coordinar validación, escaneo, extracción de metadatos, clasificación, persistencia, copia y reporte; propagar el estado parcial o fallido. | RF-2, RF-3, RF-16–RF-20 |
| `scanner` | Explorar recursivamente, filtrar extensiones admitidas, contar formatos ignorados, evitar enlaces simbólicos y excluir el destino. | RF-1–RF-3 |
| `media` | Representar los datos normalizados de cada elemento multimedia y su procedencia sin incluir bytes del archivo. | RF-1, RF-5–RF-7, RF-16–RF-18 |
| `metadata` | Extraer candidatos de fecha en modo solo lectura, normalizar fechas por tipo de medio y devolver errores controlados y procedencia. | RF-5–RF-7, RF-16, RF-18 |
| `classification` | Asignar año/mes, reconocer capturas, detectar y separar viajes, fijar etiquetas consecutivas y explicar cada asignación. Será lógica pura respecto de la interfaz y del sistema de archivos. | RF-5–RF-13 |
| `manifest_store` | Leer, validar y actualizar atómicamente `.clasifoto-manifest.json`; guardar inventario mínimo, clasificación, identidad de contenido y trazabilidad para reejecuciones. No guarda contenido multimedia. | RF-11, RF-14, RF-17–RF-20 |
| `organizer` | Validar límites entre rutas, planificar destinos, deduplicar, resolver colisiones, copiar sin sobrescribir y registrar fallos parciales. | RF-2–RF-4, RF-14–RF-17 |
| `reporting` | Formar el resumen de ejecución y el motivo por archivo, incluyendo errores, fechas estimadas, omisiones y formatos ignorados. | RF-1, RF-5, RF-7, RF-11, RF-13–RF-19 |
| `tests` | Pruebas unitarias del núcleo y pruebas de integración con directorios temporales y medios sintéticos. | RF-1–RF-20 |

## Estrategia de clasificación

1. **Descubrimiento (RF-1–RF-3):** validar las rutas antes de escribir; recorrer solo el origen, de forma recursiva y sin seguir enlaces simbólicos. Admitir JPG/JPEG, PNG, HEIC y MP4, con extensión insensible a mayúsculas. Contabilizar los formatos ignorados. Rechazar origen/destino iguales o anidados y no escanear el destino.
2. **Fecha y procedencia (RF-5–RF-7):** extraer metadatos sin modificarlos. Usar una fecha original válida y completa; si está ausente, incompleta o inválida, usar la fecha de modificación completa como último recurso, marcada como estimada. No combinar campos de fuentes distintas ni convertir zonas horarias. Registrar la fuente para poder explicar la asignación. Sin año, asignar `SIN_AÑO`; con año sin mes, `AAAA/SIN_MES`. Los elementos sin fecha completa no intervienen en viajes.
3. **Capturas (RF-8, RF-13):** comprobar el nombre base (sin extensión) por los términos independientes `screenshot` y `captura`, sin distinguir mayúsculas. Las capturas van bajo `AAAA/Capturas`, o `SIN_AÑO/Capturas` si no tienen año, y quedan fuera del conteo de viajes.
4. **Candidatos de viaje (RF-9):** ordenar cronológicamente los medios con fecha completa que no sean capturas. Desde el elemento más antiguo aún no evaluado, evaluar el intervalo anterior a las 168 horas siguientes. Si tiene más de 40 elementos, tratarlo como candidato y avanzar tras el intervalo; si tiene 40 o menos, avanzar un elemento y volver a evaluar. Las ventanas no se solapan.
5. **Pausas y segmentos (RF-10):** dentro de un candidato, un periodo de dos días naturales consecutivos con menos de 10 elementos combinados separa los elementos anteriores y posteriores. Los elementos de esos días se quedan en la carpeta mensual. Si las pausas se solapan, se consideran un periodo continuo. Cada segmento solo es viaje si supera por sí mismo 40 elementos dentro de menos de 168 horas; si no, queda directamente en su mes.
6. **Destino y nombre de viaje (RF-8, RF-11–RF-13):** usar `AAAA/MM-Mes` con el nombre de mes en español. Los viajes que crucen mes o año quedan bajo el mes y año de inicio. Nombrarlos `Viaje 01`, `Viaje 02`, etc. dentro del mes de inicio; conservar números ya asignados en ejecuciones posteriores y dar al nuevo viaje el siguiente número no utilizado. Los elementos con fecha y mes válidos que no pertenezcan a un viaje quedan directamente en el mes.
7. **Duplicados y colisiones (RF-14–RF-15):** deduplicar por contenido en todo el destino, no solo dentro de una carpeta. Si copias idénticas tendrían asignaciones distintas, elegir la de la primera ruta relativa de origen en orden alfabético sin distinguir mayúsculas. Para archivos de contenido distinto con el mismo nombre de destino, probar sufijos numéricos crecientes antes de la extensión, sin reemplazar archivos existentes.
8. **Reejecución y resultado (RF-16–RF-19):** reconocer la ruta relativa de origen y comparar contenido. Si el origen cambió, conservar la copia previa, no copiar la versión alterada y notificarlo. Si el original desapareció, conservar su copia. Los fallos de lectura/copia se registran por archivo y el lote continúa. Mostrar asignación y motivo, fuente de fecha, copias, omisiones, errores y estado de la operación.
9. **Manifiesto (RF-17, RF-18, RF-20):** mantener `.clasifoto-manifest.json` en la raíz del destino. Guardar solo la información necesaria para reconocer rutas y contenidos, conservar nombres asignados, asociar operaciones con archivos y producir informes. No guardar bytes multimedia ni enviarlo fuera del equipo. Si no existe, crearlo; si existe pero es ilegible o inválido, detener la ejecución antes de copiar.

### Pseudocódigo de clasificación (RF-5–RF-15)

```text
función clasificar(elementos, manifiesto):
    para cada elemento:
        si la extensión no está admitida:
            contar como ignorado
            continuar

        fecha = fecha original válida y completa del elemento
        fuente = metadatos originales
        si fecha no existe:
            fecha = fecha de modificación válida y completa
            fuente = fecha de modificación estimada

        si el nombre base identifica una captura:
            asignar a año/Capturas, o SIN_AÑO/Capturas si falta el año
            excluir de la detección de viajes
            continuar

        si falta el año:
            asignar a SIN_AÑO
            excluir de la detección de viajes
        si el año existe y falta el mes:
            asignar a año/SIN_MES
            excluir de la detección de viajes
        en otro caso:
            añadir a elementos fechados y elegibles para viaje
        conservar fecha, fuente y explicación de la asignación

    ordenar los elementos elegibles por fecha y luego por ruta relativa
    aún_no_evaluados = elementos elegibles
    mientras aún_no_evaluados no esté vacío:
        inicio = elemento más antiguo aún no evaluado
        ventana = elementos desde inicio hasta antes de inicio + 168 horas
        si ventana tiene 40 elementos o menos:
            avanzar inicio al elemento siguiente y repetir
        si no:
            encontrar pares de días naturales consecutivos con menos de
            10 elementos combinados y fusionar periodos solapados
            separar ventana en segmentos alrededor de esos periodos
            dejar los elementos de los periodos de baja actividad en su mes
            para cada segmento:
                si contiene más de 40 elementos en menos de 168 horas:
                    asignar viaje bajo el año/mes inicial
                    conservar su número del manifiesto o asignar el siguiente libre
                si no:
                    dejar sus elementos directamente en el mes
            marcar la ventana completa como evaluada

    resolver duplicados por contenido usando la primera ruta relativa
    en orden alfabético como representante de su asignación
    construir destinos y añadir sufijos a colisiones de contenido distinto
    devolver asignaciones, motivos, procedencia de fechas y contadores
```

El pseudocódigo resume literalmente los umbrales de RF-9 y RF-10; no introduce criterio geográfico. (RF-5–RF-15.)

### Modelo de datos del manifiesto

El JSON tendrá una versión de esquema, una colección de elementos y una colección de ejecuciones. Cada elemento vincula ruta de origen y destino, identidad de contenido, asignación, fuente de fecha y estado de copia. Cada ejecución resume fecha, estado y contadores. El modelo no incluye medios binarios ni coordenadas.

Ejemplo ilustrativo:

```json
{
  "schema_version": 1,
  "items": [
    {
      "source_root": "/Fotos/Entrada",
      "source_relative_path": "Camara/IMG_1042.JPG",
      "content_sha256": "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef",
      "capture_datetime": "2026-03-14T10:25:00",
      "date_source": "original_metadata",
      "classification": {
        "year": 2026,
        "month": 3,
        "kind": "trip",
        "trip_name": "Viaje 01"
      },
      "destination_relative_path": "2026/03-Marzo/Viaje 01/IMG_1042.JPG",
      "status": "copied"
    }
  ],
  "runs": [
    {
      "run_id": "run-0001",
      "finished_at": "2026-12-03T11:30:00",
      "status": "completada",
      "copied_count": 1,
      "error_count": 0
    }
  ]
}
```

## Decisiones técnicas justificadas

| Decisión | Justificación | Alternativa descartada | RF relacionados |
|---|---|---|---|
| Python 3.12 o superior para la aplicación. | Es la versión objetivo de la constitución; mantiene un solo lenguaje para núcleo, CLI y pruebas. | Incorporar otro lenguaje para partes del núcleo, que dividiría responsabilidades y añadiría complejidad al MVP. | RF-1–RF-20 |
| Biblioteca estándar para rutas, copias, argumentos, hashing y JSON; módulos pequeños con responsabilidades separadas. | Reduce dependencias y permite probar clasificación sin interfaz ni servicios externos. | Framework de aplicación o de CLI como dependencia central; no aporta una necesidad funcional descrita. | RF-2–RF-4, RF-14–RF-18, RF-20 |
| ExifTool local como lector de metadatos para formatos de imagen y contenedores QuickTime/MP4, invocado en modo de lectura. La integración debe validar su disponibilidad y manejar fallos sin detener el lote por archivo. | Un lector local común evita mantener parsers distintos para imágenes y vídeo. La documentación de ExifTool describe soporte de QuickTime para MOV/MP4 y HEIC, y explica que MP4 normalmente expone fechas QuickTime como `CreateDate`, no necesariamente `DateTimeOriginal` ([QuickTime Tags](https://exiftool.org/TagNames/QuickTime.html), [ExifTool FAQ](https://exiftool.org/faq.html)). | Usar Pillow más un segundo lector de vídeo o mantener parsers propios por formato; aumenta dependencias y lógica específica. No usar geocodificación ni servicios remotos. | RF-5–RF-7, RF-16, RF-18 |
| Manifiesto JSON local en la raíz del destino para inventario mínimo, clasificaciones, identidad de contenido y operaciones; actualizarlo mediante escritura temporal y sustitución atómica. No incluir bytes multimedia. | Cumple el principio 8 actualizado, no añade una base de datos y conserva el estado necesario para RF-11 y RF-17 entre ejecuciones. El destino y sus originales siguen siendo independientes; solo se añade/actualiza el manifiesto en el destino. | SQLite, que añade una base de datos para un inventario pequeño; mantener el estado solo en memoria, que impediría reconocer cambios y conservar los nombres de viajes entre ejecuciones. | RF-11, RF-14, RF-17, RF-18, RF-20 |
| SHA-256 como índice de candidatos a duplicado, seguido de comparación exacta de bytes antes de declarar igualdad. | Los duplicados definidos por la especificación son de contenido idéntico; la comparación final evita tratar un hash coincidente como prueba suficiente. | Comparar solo nombres/tamaños o usar pHash; lo primero no prueba identidad y lo segundo detecta similitud visual fuera de alcance. | RF-14, RF-15, RF-17, RF-20 |
| Copia no destructiva, con destino temporal nuevo, verificación de contenido y publicación en el nombre final solo si sigue libre. | Protege originales y evita dejar archivos parciales presentados como completos; los conflictos se resuelven sin sobrescritura silenciosa. | `move` o reemplazo directo; contradicen RF-4 y los principios 4 y 11. | RF-2–RF-4, RF-14–RF-18 |
| Reporte por archivo más resultado agregado, todo en español. | Explica fechas, asignaciones, duplicados, fallos y estado conforme a RF-18 y el principio 9. | Mensajes operativos no estructurados como única salida; dificultan la trazabilidad de operaciones parciales. | RF-1, RF-5, RF-7, RF-11, RF-13–RF-20 |

**Precedencia de metadatos:** antes de cerrar la implementación del extractor, fijar y probar el mapeo de campos originales por tipo de medio (incluido MP4) con fixtures sintéticos. Un valor de fecha debe conservar fuente y validez; no se escogerá silenciosamente una fecha arbitraria si varios campos candidatos se contradicen. La especificación activa define el fallback a fecha de modificación para fechas originales ausentes, incompletas o inválidas, pero no resuelve el conflicto entre dos fechas originales válidas. Si se encuentra ese caso, la clasificación de ese archivo queda bloqueada hasta documentar una regla en la especificación, conforme al principio 2. (RF-5, RF-6, RF-16.)

**Integridad del manifiesto:** escribir una versión temporal completa, validar que sea JSON válido y después sustituir el manifiesto en una operación atómica. Si el manifiesto existente no se puede validar, no repararlo ni reinicializarlo automáticamente. Un fallo al persistir se refleja como parcial y en el informe visible. (RF-18, RF-20, principios 8 y 11.)

## Estrategia de tests

- **Unitarios de escaneo y rutas:** extensiones permitidas/no permitidas con distinta capitalización, recursividad, destino anidado o igual al origen, permisos, enlaces simbólicos y origen vacío. (RF-1–RF-3.)
- **Unitarios de fecha:** fecha original completa válida, ausencia, fecha parcial, fecha inválida, modificación como último recurso, procedencia, sin mezclar fuentes y cambio de día/zona horaria. (RF-5–RF-7.)
- **Unitarios de capturas:** términos independientes `screenshot`/`captura`, mayúsculas, subcadenas que no forman término, con y sin año; exclusión del conteo de viajes. (RF-8, RF-13.)
- **Unitarios de viajes:** exactamente 40 y 41 elementos, menos de 168 horas y exactamente 168, dos días naturales consecutivos con 9 y 10 elementos, pausas solapadas, segmentos insuficientes, ventanas solapables, viaje entre meses/años y estabilidad de numeración. (RF-9–RF-11.)
- **Unitarios de destino:** ruta mensual, `SIN_AÑO`, `SIN_MES`, capturas y viajes; archivos fuera de viaje directamente en el mes. (RF-7–RF-13.)
- **Unitarios de integridad:** duplicados idénticos dentro de una carpeta y entre carpetas, asignación canónica por ruta relativa, hash coincidente con bytes distintos simulado, colisiones de nombres y sufijos libres. (RF-14, RF-15.)
- **Integración de copia:** originales inalterados, destino nuevo/existente, copia verificada, fallo parcial, fallo de metadatos con copia posible, fallo de copia, cambio/eliminación/renombrado del origen y reejecución idempotente. (RF-2–RF-4, RF-16, RF-17.)
- **Integración del manifiesto y reporte:** creación, lectura, actualización atómica, rechazo de JSON inválido y fallo de escritura; persistencia sin contenido binario; contadores, asignaciones, fuentes de fecha, errores y estados `completada`/`parcial`/`fallida`; cero archivos compatibles. (RF-18–RF-20.)
- Todas las pruebas usarán medios sintéticos o fixtures no personales, no enviarán datos a la red y verificarán que los originales permanecen intactos. Cada RF tendrá al menos una prueba de aceptación; los casos límite tendrán pruebas específicas. No se dará por completo un cambio con pruebas pertinentes en rojo. (Principios 7 y 10.)

## Trazabilidad de cobertura por requisito

| RF | Cobertura en el plan |
|---|---|
| RF-1 | Scanner; pruebas de formatos y extensiones. |
| RF-2 | CLI y application; organizer; pruebas de ejecución integral. |
| RF-3 | Scanner/organizer; preflight de rutas y pruebas de límites/enlaces. |
| RF-4 | Organizer; copia verificada y pruebas de invariancia de originales. |
| RF-5 | Metadata y classification; pruebas de precedencia, fallback y procedencia. |
| RF-6 | Normalización de fecha; pruebas de interpretación sin conversión horaria. |
| RF-7 | Classification/path planner; pruebas `SIN_AÑO`, `SIN_MES` y no elegibilidad para viajes. |
| RF-8 | Classification/organizer; pruebas de estructura anual y mensual. |
| RF-9 | Classification; pruebas de ventanas, umbrales, cronología y no solapamiento. |
| RF-10 | Classification; pruebas de baja actividad, solapamiento de pausas y segmentos. |
| RF-11 | Classification/path planner/manifest_store; pruebas de cruce de mes/año y numeración persistente. |
| RF-12 | Classification/path planner; pruebas de elementos no asignados a viaje. |
| RF-13 | Classification; pruebas de términos, ubicación anual y exclusión del conteo. |
| RF-14 | Organizer/manifest_store; pruebas de deduplicación global y representante determinista. |
| RF-15 | Organizer; pruebas de colisiones, sufijos y ausencia de sobrescritura. |
| RF-16 | Metadata, organizer y reporting; pruebas de fallos por archivo y continuidad del lote. |
| RF-17 | Manifest_store/organizer; pruebas de reejecución, cambio, renombrado y eliminación en origen. |
| RF-18 | Reporting/manifest_store; pruebas de resumen, explicaciones, contadores y estados. |
| RF-19 | CLI/reporting; prueba de consulta del resultado posterior a la ejecución. |
| RF-20 | `manifest_store`; pruebas de creación, validación, persistencia de identidad/asignación/estado y actualización atómica sin bytes multimedia. |

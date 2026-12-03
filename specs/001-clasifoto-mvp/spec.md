# Especificación 001 — MVP de ClasiFoto

## Contexto y objetivo

ClasiFoto organiza localmente fotos y vídeos en una copia por año, mes y posibles viajes. El objetivo del MVP es reducir el trabajo manual de ordenar colecciones, conservar intactos los originales y explicar al terminar cómo se asignó cada elemento y qué errores ocurrieron.

## Usuarios

- Persona que tiene fotos y vídeos en una carpeta y quiere obtener una copia organizada en otra carpeta.

## Historias de usuario

- H1: Como usuario, quiero ejecutar ClasiFoto indicando una carpeta de origen y otra de destino para obtener una copia organizada de mis archivos.
- H2: Como usuario, quiero que ClasiFoto organice por fecha y detecte posibles viajes para localizar mis recuerdos con facilidad.
- H3: Como usuario, quiero conocer los motivos de las asignaciones y los errores para entender el resultado de cada ejecución.
- H4: Como usuario, quiero que los originales permanezcan intactos y que los archivos ya copiados no vuelvan a duplicarse en ejecuciones posteriores.

## Requisitos funcionales (criterios de aceptación en EARS)

- **RF-1 — Selección de elementos compatibles.** EL SISTEMA procesará imágenes JPG/JPEG, PNG y HEIC, y vídeos MP4, sin distinguir mayúsculas y minúsculas en las extensiones. EL SISTEMA ignorará los formatos no admitidos y contará cuántos ignoró en el resumen.
- **RF-2 — Ejecución por carpetas.** CUANDO el usuario ejecute ClasiFoto e indique una carpeta de origen y una de destino, EL SISTEMA explorará recursivamente el origen y organizará una copia en el destino.
- **RF-3 — Validación y recorrido de rutas.** SI el origen y el destino son la misma carpeta, o uno está dentro del otro, ENTONCES EL SISTEMA rechazará la ejecución antes de copiar. El origen debe existir y ser una carpeta legible. El destino puede no existir; en ese caso, EL SISTEMA lo creará si su carpeta contenedora existe y permite escritura. Si ya existe, debe ser una carpeta escribible. EL SISTEMA no seguirá enlaces simbólicos durante el escaneo y evitará ciclos. EL SISTEMA no incluirá el destino en el conjunto de origen.
- **RF-4 — Protección de originales.** EN TODO MOMENTO, EL SISTEMA conservará sin cambios los archivos del origen y no moverá ni eliminará archivos.
- **RF-5 — Obtención y precedencia de fecha.** CUANDO un archivo contenga una fecha original válida y completa de captura o grabación, EL SISTEMA la usará para determinar año y mes y comunicará su procedencia. SI la fecha original está ausente, incompleta o es inválida y existe una fecha de modificación válida, ENTONCES EL SISTEMA usará la fecha de modificación completa como último recurso, la marcará como estimada y comunicará este motivo. EL SISTEMA no combinará componentes de distintas fuentes.
- **RF-6 — Interpretación de fecha.** EL SISTEMA usará los componentes de fecha y hora tal como los representa la fuente seleccionada para calcular año, mes y agrupación temporal; no convertirá zonas horarias ni cambiará el día por una conversión. Una fecha sin año válido no determinará un año.
- **RF-7 — Ausencia de fecha o mes.** SI no se puede determinar ningún año, ENTONCES EL SISTEMA asignará el elemento a `SIN_AÑO`. SI el año se conoce, pero no se puede determinar el mes, ENTONCES EL SISTEMA lo asignará a `SIN_MES` dentro de ese año. Los elementos sin fecha completa no participarán en la detección de viajes.
- **RF-8 — Organización por año y mes.** CUANDO EL SISTEMA determine el año y mes de un elemento que no sea una captura de pantalla, EL SISTEMA lo organizará bajo una carpeta de año `AAAA` y una carpeta de mes `MM-Mes` en español, por ejemplo `2026/03-Marzo`. Los nombres de los meses serán `01-Enero`, `02-Febrero`, `03-Marzo`, `04-Abril`, `05-Mayo`, `06-Junio`, `07-Julio`, `08-Agosto`, `09-Septiembre`, `10-Octubre`, `11-Noviembre` y `12-Diciembre`.
- **RF-9 — Detección de viajes.** EL SISTEMA ordenará cronológicamente las fotos y vídeos con fecha completa que no hayan sido identificados como capturas. Empezando por el elemento más antiguo aún no evaluado, EL SISTEMA tomará el intervalo que comienza en su fecha y termina antes de las 168 horas siguientes. SI ese intervalo contiene más de 40 elementos, ENTONCES será un intervalo candidato y se evaluarán todos sus elementos antes de avanzar al primer elemento posterior al intervalo. SI contiene 40 elementos o menos, EL SISTEMA avanzará al siguiente elemento cronológico y repetirá la evaluación. Un intervalo de exactamente 168 horas no cumple el criterio. Así, las ventanas candidatas no se solapan y cada elemento solo puede evaluarse en una.
- **RF-10 — Separación de viajes por baja actividad.** DENTRO de un intervalo candidato, SI dos días naturales consecutivos contienen en conjunto menos de 10 fotos o vídeos, ENTONCES EL SISTEMA separará los elementos anteriores y posteriores a esos dos días en segmentos distintos. Si varios periodos de baja actividad se solapan, EL SISTEMA los tratará como un solo periodo continuo. Los elementos fechados dentro de esos días de baja actividad no se asignarán a ninguno de los segmentos y quedarán directamente en la carpeta del mes. Cada segmento se considerará viaje únicamente si, por sí mismo, contiene más de 40 elementos dentro de un intervalo inferior a 168 horas; los demás elementos quedarán en la carpeta del mes.
- **RF-11 — Ubicación y nombre de viajes.** CUANDO un viaje empiece y termine en meses o años distintos, EL SISTEMA ubicará todos sus elementos bajo el año y mes en que comenzó. EL SISTEMA nombrará los viajes `Viaje 01`, `Viaje 02` y así sucesivamente dentro del mes de inicio. Una vez asignado un nombre a una carpeta de viaje, EL SISTEMA conservará ese nombre en ejecuciones posteriores; un viaje nuevo recibirá el siguiente número no utilizado en ese mes. EL SISTEMA no usará GPS para detectar, separar o nombrar viajes.
- **RF-12 — Elementos que no forman un viaje.** SI un archivo tiene año y mes determinados y no pertenece a un viaje ni es una captura de pantalla, ENTONCES EL SISTEMA lo dejará directamente en la carpeta de su mes.
- **RF-13 — Capturas de pantalla.** CUANDO el nombre del archivo contenga “screenshot” o “captura” como término independiente, sin distinguir mayúsculas y minúsculas, EL SISTEMA lo tratará como captura, lo excluirá del conteo de viajes y lo organizará en una carpeta `Capturas` dentro de su año, sin división por mes. Se considerará término independiente cuando esté separado del resto del nombre por el inicio o final del nombre o por caracteres no alfanuméricos. SI no se conoce el año, ENTONCES EL SISTEMA lo ubicará en `SIN_AÑO/Capturas`.
- **RF-14 — Duplicados exactos.** CUANDO dos o más archivos tengan contenido idéntico, EL SISTEMA conservará una sola copia en todo el destino y conservará intactos todos los originales. Si los duplicados recibirían asignaciones distintas, EL SISTEMA usará la asignación del archivo cuya ruta relativa de origen aparezca primero en orden alfabético, sin distinguir mayúsculas. EL SISTEMA informará las rutas de los duplicados omitidos y la ruta de la copia conservada.
- **RF-15 — Conflicto de nombres.** SI archivos con contenido diferente coinciden en nombre y destino, ENTONCES EL SISTEMA conservará ambos añadiendo al segundo y siguientes un sufijo numérico antes de la extensión, como `foto (2).jpg`, usando el siguiente número libre. No sobrescribirá archivos existentes, tanto si fueron creados por ClasiFoto como si ya estaban en el destino.
- **RF-16 — Errores de lectura o copia.** SI falla la lectura de metadatos pero el archivo se puede copiar, ENTONCES EL SISTEMA notificará y registrará el error, lo clasificará con los demás datos fiables disponibles y copiará su contenido. SI no puede copiarlo, ENTONCES EL SISTEMA registrará y notificará el error, no marcará la copia como completada y continuará con los demás archivos.
- **RF-17 — Reejecución y cambios en el origen.** EL SISTEMA reconocerá un archivo procesado por su ruta relativa dentro del origen y su contenido. CUANDO encuentre en el destino una copia anterior cuyo contenido no ha cambiado, EL SISTEMA la reconocerá y no creará otra copia. SI el contenido del archivo de origen cambió desde la copia anterior, ENTONCES EL SISTEMA conservará intacta la copia existente, no copiará la versión modificada ni creará otra, y notificará el cambio en el resumen de esa ejecución. SI un archivo se renombra o mueve dentro del origen, EL SISTEMA lo tratará como una nueva ruta; si su contenido ya existe en el destino, se aplicará la regla de duplicados exactos. SI un original se elimina del origen, EL SISTEMA no eliminará la copia de destino.
- **RF-18 — Informe de resultado.** CUANDO termine una ejecución, EL SISTEMA mostrará un resumen con el estado general (`completada`, `parcial` o `fallida`), los archivos copiados, ya existentes, omitidos por duplicado, modificados en origen, ignorados por formato no admitido, errores de metadatos, errores de manifiesto y fallidos. EL SISTEMA marcará la ejecución como `fallida` si una validación global impide iniciarla, como `parcial` si al menos un archivo compatible tuvo un error de lectura, copia o persistencia del manifiesto, aunque se lograra copiar mediante datos de fallback, y como `completada` en los demás casos. Para cada archivo compatible informará de su asignación o motivo por el que no se copió; para cada fecha usada indicará si procede de metadatos originales o de la fecha de modificación estimada.
- **RF-19 — Revisión posterior.** CUANDO termine una ejecución, EL SISTEMA permitirá consultar el resultado. La revisión y cualquier corrección manual posterior de los archivos organizados quedan a cargo del usuario y fuera de ClasiFoto en este MVP.
- **RF-20 — Manifiesto local.** CUANDO EL SISTEMA organice el destino por primera vez, creará en la raíz del destino un manifiesto JSON llamado `.clasifoto-manifest.json`. En cada ejecución guardará el origen y la ruta relativa de cada medio procesado, su identidad de contenido, asignación, destino y estado de operación para reconocer reejecuciones, conservar nombres de viajes y notificar cambios en el origen. El manifiesto no contendrá bytes multimedia ni se enviará fuera del equipo. EL SISTEMA actualizará el manifiesto sin sobrescribirlo parcialmente. SI el manifiesto existente no se puede leer o validar, ENTONCES EL SISTEMA rechazará la ejecución antes de copiar y notificará el error, conservando el manifiesto y los archivos existentes.

## Requisitos no funcionales

- El análisis y la organización funcionarán localmente. EL SISTEMA no enviará archivos, miniaturas, coordenadas ni metadatos a servicios externos.
- La operación de organización será una copia. EL SISTEMA no moverá ni eliminará originales.
- EL SISTEMA no sobrescribirá archivos silenciosamente ni declarará una ejecución parcial como completada.
- Un error en un archivo no interrumpirá el procesamiento de los demás.
- Los mensajes dirigidos al usuario y el informe estarán en español.
- EL SISTEMA persistirá localmente el inventario, las clasificaciones y el registro de operaciones en `.clasifoto-manifest.json`, en la raíz del destino, sin guardar contenido binario de fotos o vídeos ni utilizar una base de datos.
- Las pruebas de aceptación usarán archivos sintéticos o fixtures no personales y no dependerán de servicios externos.

## Casos límite

- Exactamente 40 elementos en menos de 168 horas: no se considera viaje.
- Intervalo de exactamente 168 horas: no se considera viaje.
- Dos días naturales consecutivos con exactamente 10 elementos entre ambos: no activan la regla de separación, que requiere menos de 10.
- Elementos fechados en los dos días de baja actividad que separan dos viajes: se quedan en la carpeta del mes y no cuentan para ninguno de esos viajes.
- Segmentos resultantes de una separación que no superan individualmente 40 elementos: quedan en la carpeta del mes, no en un viaje.
- Elementos con fecha parcial o inválida: se usa la fecha de modificación completa si es válida; si no, se aplica `SIN_AÑO` o `SIN_MES` según los componentes válidos que queden disponibles sin mezclar fuentes.
- Captura sin año: se copia bajo `SIN_AÑO/Capturas` y no cuenta para viajes.
- Año conocido sin mes: se copia bajo `AAAA/SIN_MES`.
- Viaje que cruza mes o año: todos sus elementos quedan bajo el año y mes de inicio.
- Duplicados idénticos con nombres o asignaciones distintas: se conserva la copia correspondiente a la primera ruta relativa en orden alfabético y se informa de las demás.
- Nombre coincidente con contenido distinto: se añade el siguiente sufijo numérico libre antes de la extensión.
- Archivo no legible como medio, pero copiable como archivo: se copia y clasifica solo con los datos fiables disponibles; si no hay año se usa `SIN_AÑO`.
- Fallo de copia: se informa el fallo y se continúa; no se considera que ese archivo se haya copiado.
- Origen inexistente o sin permisos, destino existente que no es una carpeta o no permite escritura, carpeta contenedora del destino inexistente o sin permisos, o rutas iguales o anidadas: la ejecución se rechaza antes de copiar y se informa el motivo.
- Destino nuevo con una carpeta contenedora existente y escribible: se crea el destino y continúa la ejecución.
- Primera ejecución en un destino existente sin manifiesto: EL SISTEMA crea el manifiesto y trata los archivos previos del destino como contenido externo, aplicando deduplicación y conflictos de nombres sin sobrescribirlos.
- Manifiesto JSON existente inválido o ilegible: la ejecución se rechaza antes de copiar, sin reemplazar el manifiesto ni archivos existentes.
- Fallo al actualizar el manifiesto durante una ejecución: la operación se registra como parcial en el resultado visible, conserva los originales y no declara como registradas operaciones que no pudieron persistirse.
- Carpeta de origen con cero archivos compatibles: la ejecución termina como completada e informa cero copias y el número de archivos ignorados.
- Un original eliminado del origen después de organizarse: la copia de destino permanece.

## Fuera de alcance

- Vídeos AVI y formatos distintos de JPG/JPEG, PNG, HEIC y MP4.
- Detección de viajes por ubicación, geocodificación o nombres automáticos de ciudades.
- Reconocimiento de imágenes mediante IA, reconocimiento facial o análisis semántico.
- Detección de duplicados visuales cuando el contenido binario no sea idéntico.
- Edición, transcodificación o compresión de archivos multimedia.
- Sincronización en la nube o envío de información a servicios externos.
- Borrado o movimiento de originales.
- Revisión o corrección de asignaciones desde ClasiFoto después de terminar la copia.
- Procesamiento de más de una carpeta de origen o más de una carpeta de destino por ejecución.

## Criterios de finalización

- Cada requisito funcional tiene pruebas automatizadas de aceptación con medios sintéticos o fixtures no personales.
- Las pruebas de aceptación verifican creación, lectura, actualización atómica y rechazo controlado de un manifiesto inválido.
- Las pruebas pertinentes están en verde.
- Una ejecución de principio a fin crea la copia organizada según las reglas descritas y muestra el informe de resultado.
- Los originales permanecen intactos; duplicados, conflictos de nombre, cambios en origen y fallos se gestionan según esta especificación.
- El escaneo no procesa el destino como origen ni sigue enlaces simbólicos.
- La documentación del resultado explica las asignaciones, fechas estimadas, duplicados omitidos, cambios en el origen e incidencias.

## Dudas abiertas

No quedan dudas abiertas en esta versión.

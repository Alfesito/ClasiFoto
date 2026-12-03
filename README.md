# ClasiFoto

ClasiFoto organiza una **copia** de una carpeta de fotos y vídeos en carpetas por año, mes y posibles viajes. Funciona localmente, conserva intactos los originales y presenta un informe con las asignaciones, las fechas utilizadas y los errores.

## Qué organiza

Admite archivos JPG/JPEG, PNG, HEIC y MP4, sin distinguir mayúsculas en las extensiones. Los organiza con estas reglas:

- Fotos y vídeos con fecha: `AAAA/MM-Mes`, por ejemplo `2024/05-Mayo`.
- Capturas cuyo nombre incluya `screenshot` o `captura` como término independiente: `AAAA/Capturas`.
- Sin año identificable: `SIN_AÑO`. Si el archivo es una captura: `SIN_AÑO/Capturas`.
- Con año pero sin mes: `AAAA/SIN_MES`.
- Viajes: más de 40 fotos o vídeos en un periodo inferior a 7 días. Dos días naturales consecutivos con menos de 10 elementos combinados separan viajes; los archivos de esos días se quedan en la carpeta mensual. El viaje se guarda bajo su mes de inicio.

ClasiFoto prioriza la fecha original de captura o grabación de los metadatos. Si falta, está incompleta o es inválida, puede usar la fecha de modificación del archivo como estimación y lo indica en el resultado. No usa GPS para agrupar viajes.

## Requisitos

- Python 3.12 o posterior.
- ExifTool instalado y disponible como `exiftool` en la terminal, para leer metadatos originales. Compruébalo con `exiftool -ver`.
- No se necesitan paquetes Python adicionales para ejecutar la versión actual.

Sin ExifTool, la aplicación puede continuar con la fecha de modificación y los datos disponibles, pero notificará el error y la ejecución puede quedar como parcial.

## Ejecución

Abre Terminal en la carpeta del proyecto:

```bash
cd "/ruta/a/Agrupar-foto"
```

Indica primero la carpeta de origen y luego la de destino:

```bash
PYTHONPATH=src python3 -m clasifoto organize "/ruta/a/tus/fotos" "/ruta/a/Fotos_Clasificadas"
```

Por ejemplo, con las carpetas `fotos` y `Fotos_Clasificadas` dentro de la carpeta del proyecto:

```bash
PYTHONPATH=src python3 -m clasifoto organize "fotos" "Fotos_Clasificadas"
```

El origen y el destino deben ser carpetas distintas y no pueden estar una dentro de la otra. El destino se crea si todavía no existe y su carpeta contenedora sí existe. **La ejecución copia archivos; no hay modo de previsualización.** Para la primera prueba, conviene usar una selección pequeña de fotos y vídeos en una carpeta de origen de prueba y un destino nuevo.

## Resultado e informe

Al terminar, ClasiFoto muestra un informe en español con el estado, los contadores, la asignación y el motivo por archivo, la fuente de las fechas y los errores. También puedes consultar el informe más reciente después:

```bash
PYTHONPATH=src python3 -m clasifoto report "/ruta/a/Fotos_Clasificadas"
```

Los códigos de salida son:

- `0`: ejecución completada.
- `1`: ejecución parcial, por ejemplo si falló la lectura de metadatos o la copia de algún archivo.
- `2`: ejecución fallida o no se pudo consultar el informe.

## Duplicados y ejecuciones posteriores

ClasiFoto compara el contenido de los archivos para encontrar duplicados exactos y mantiene una sola copia en el destino. Si dos archivos distintos tienen el mismo nombre, añade un sufijo como `foto (2).jpg`; no sobrescribe archivos existentes.

En la raíz del destino guarda `.clasifoto-manifest.json`, un manifiesto local con rutas, huellas de contenido, asignaciones y estado de las operaciones; no almacena los bytes de fotos ni vídeos. En ejecuciones posteriores reconoce archivos ya copiados. Si detecta que cambió un archivo de origen, conserva la copia anterior, no copia la versión cambiada y lo notifica. Renombrar un original se considera una ruta nueva; borrar un original no borra su copia.

## Comprobar la fecha de un archivo

Para consultar directamente las etiquetas de fecha que contiene un archivo, sin modificarlo:

```bash
exiftool -G1 -a -s -time:all "/ruta/a/una/foto.jpg"
```

En fotos, revisa `DateTimeOriginal` y otras etiquetas de fecha. En MP4, revisa las etiquetas `QuickTime`, por ejemplo `CreateDate`. El informe de ClasiFoto indica la fuente de la fecha elegida y el motivo de la asignación.

## Privacidad y límites

El análisis y la copia son locales. ClasiFoto no envía fotos, vídeos ni metadatos a servicios externos; no mueve ni elimina los originales. No incluye clasificación por GPS, reconocimiento de personas, IA, edición de medios ni sincronización en la nube. Las correcciones manuales de carpetas después de la ejecución quedan a cargo del usuario.

Si el manifiesto del destino es inválido, ClasiFoto detiene la ejecución antes de copiar y no lo reemplaza automáticamente.

## Desarrollo y pruebas

Desde la raíz del proyecto, ejecuta las pruebas con medios sintéticos:

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

Para consultar los comandos disponibles:

```bash
PYTHONPATH=src python3 -m clasifoto --help
```

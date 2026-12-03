# Constitución — ClasiFoto

Principios innegociables. Toda especificación, plan, implementación y tarea debe cumplirlos.

1. **Simplicidad y dependencias justificadas**: utilizar Python 3.12 o superior, salvo que el entorno del proyecto requiera otra versión. Se permite incorporar dependencias de ejecución cuando aporten una capacidad necesaria y su uso esté justificado. Priorizar la biblioteca estándar y evitar dependencias redundantes o de gran tamaño. Las dependencias de desarrollo deben mantenerse separadas de las de ejecución.

2. **La especificación manda**: ningún comportamiento funcional debe implementarse si no está descrito en la especificación activa. Si falta una decisión que afecte a la clasificación, a la integridad de los archivos, a la privacidad o al comportamiento visible, detener esa parte del trabajo y solicitar aclaración. Para decisiones internas de bajo riesgo, elegir la solución más sencilla y documentarla.

3. **Lógica separada de interfaz e infraestructura**: el núcleo de ClasiFoto debe poder probarse sin Streamlit, CLI, servicios de geolocalización ni acceso a archivos reales del usuario. La interfaz y las integraciones externas serán adaptadores finos. La lógica de clasificación no debe depender de una interfaz concreta.

4. **Protección de los originales y operaciones no destructivas**: los archivos originales son la fuente de verdad y nunca deben modificarse ni eliminarse automáticamente. La operación predeterminada será copiar a un destino organizado. No implementar movimientos, borrados ni sobrescrituras sin autorización explícita, específica y previa del usuario.

5. **Clasificación explicable y prudente**: toda clasificación automática debe basarse en datos disponibles y reglas documentadas. No inventar fechas, coordenadas ni nombres basados en ciudades o lugares. Conservar la procedencia de los metadatos y explicar por qué se asignó un archivo a un año, mes o viaje. Si no puede determinarse un año con las fuentes permitidas, asignar el elemento a `SIN_AÑO`. Se permiten nombres genéricos consecutivos para carpetas de viajes.

6. **Fotografías y vídeos como elementos de primera clase**: ClasiFoto debe contemplar tanto imágenes como vídeos. Los dos tipos de archivo comparten la organización por año, mes y viaje, pero sus metadatos y mecanismos de extracción pueden ser diferentes. No asumir que un vídeo contiene EXIF ni que un MP4 contiene siempre fecha o GPS.

7. **Privacidad y funcionamiento local por defecto**: el análisis, la persistencia y la organización deben funcionar localmente. No enviar archivos multimedia, miniaturas, coordenadas ni metadatos a servicios externos por defecto. Cualquier servicio remoto opcional debe estar documentado, desactivado por defecto cuando corresponda y requerir consentimiento explícito. Enviar únicamente los datos estrictamente necesarios.

8. **Persistencia transparente y trazabilidad**: utilizar un manifiesto JSON local para el inventario, las clasificaciones y el registro de operaciones, salvo que una decisión aprobada en la especificación indique otra cosa. El manifiesto debe poder reconstruirse a partir de los archivos cuando sea viable, no debe contener el contenido multimedia y no debe requerir una base de datos.

9. **Resultado explicable y control del usuario**: al terminar una organización, el usuario debe poder revisar el resultado y entender las asignaciones y errores. Las correcciones posteriores de viajes, nombres y asignaciones quedan a cargo del usuario y fuera de ClasiFoto en el MVP.

10. **Tests como puerta de calidad**: cada cambio debe incluir o actualizar pruebas. No dar por terminada una tarea con pruebas relevantes en rojo. Si una comprobación no puede ejecutarse, indicarlo expresamente y explicar el motivo. Las pruebas deben utilizar archivos sintéticos o fixtures no personales.

11. **Seguridad de rutas y consistencia**: validar rutas de origen y destino, evitar que el destino se procese como origen y prevenir ciclos por enlaces simbólicos. No sobrescribir archivos silenciosamente. Las operaciones parciales deben quedar registradas como parciales o fallidas, nunca como completadas.

12. **Idioma y convenciones**: código, identificadores, nombres de módulos y APIs internas en inglés. Documentación del proyecto, mensajes de interfaz y mensajes dirigidos al usuario en español. Seguir PEP 8, utilizar type hints y preferir `pathlib.Path`.

13. **Evolución incremental**: priorizar un MVP fiable antes que funciones avanzadas. No añadir IA, reconocimiento facial, análisis semántico, sincronización cloud ni procesamiento avanzado que no esté incluido en la especificación activa. Mantener puntos de extensión solo cuando sean útiles y no compliquen el diseño actual.

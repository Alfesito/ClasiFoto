# Tareas de implementación — MVP de ClasiFoto

Las tareas están ordenadas por dependencia y estimadas en 15–25 minutos cada una. Si una tarea excede 30 minutos, se divide antes de continuar. `RF: transversal` identifica trabajo de base que no implementa por sí solo un requisito funcional.

## 1. Preparación y modelo

- [x] **T01 (15 min) — Revisar el proyecto y sus comandos existentes.** RF: transversal. Hecho cuando: se identifican el punto de entrada, el entorno de dependencias y el comando de pruebas, sin modificar archivos multimedia.
- [x] **T02 (20 min) — Crear el esqueleto mínimo de módulos.** RF: transversal. Depende de: T01. Hecho cuando: existen los límites `cli`, `application`, `scanner`, `media`, `metadata`, `classification`, `manifest_store`, `organizer` y `reporting`, sin lógica duplicada entre capas.
- [x] **T03 (20 min) — Preparar fixtures multimedia sintéticos.** RF: RF-1, RF-5, RF-16. Depende de: T01. Hecho cuando: hay muestras sintéticas de formatos admitidos y casos sin metadatos, sin medios personales.
- [x] **T04 (20 min) — Definir el modelo normalizado de elemento y resultado.** RF: RF-5–RF-7, RF-16–RF-20. Depende de: T02. Hecho cuando: el modelo representa tipo, ruta relativa, fecha, fuente, asignación, destino, estado y motivo de error, sin bytes multimedia.

## 2. Escaneo y prevalidación

- [x] **T05 (20 min) — Validar origen y destino.** RF: RF-2, RF-3. Depende de: T02. Hecho cuando: las rutas válidas se aceptan y origen ausente/ilegible, destino no escribible, rutas iguales o anidadas se rechazan con un motivo verificable.
- [x] **T06 (20 min) — Evitar enlaces simbólicos y excluir el destino.** RF: RF-3. Depende de: T05. Hecho cuando: una prueba con enlace simbólico no sigue el enlace y el destino no aparece entre los elementos escaneados.
- [x] **T07 (20 min) — Detectar medios admitidos recursivamente.** RF: RF-1, RF-2. Depende de: T05–T06. Hecho cuando: se encuentran JPG/JPEG, PNG, HEIC y MP4 en subcarpetas, incluyendo extensiones con distintas mayúsculas.
- [x] **T08 (15 min) — Contabilizar formatos ignorados.** RF: RF-1, RF-18. Depende de: T07. Hecho cuando: los formatos no admitidos no se procesan y su cantidad se incluye en el resultado del escaneo.

## 3. Metadatos y fechas

- [x] **T09 (20 min) — Añadir lectura local de metadatos con ExifTool.** RF: RF-5, RF-16. Depende de: T03–T04. Hecho cuando: el adaptador invoca el extractor en modo de lectura, detecta indisponibilidad y devuelve errores controlados.
- [x] **T10 (20 min) — Extraer fechas originales de imágenes.** RF: RF-5, RF-6. Depende de: T09. Hecho cuando: fixtures de imagen devuelven fecha válida y procedencia sin modificar el medio.
- [x] **T11 (20 min) — Extraer fecha de grabación de MP4.** RF: RF-5, RF-6. Depende de: T09. Hecho cuando: fixtures MP4 con fecha devuelven fecha y procedencia QuickTime, y los MP4 sin ella producen ausencia controlada.
- [x] **T12 (20 min) — Normalizar y validar fechas.** RF: RF-5, RF-6. Depende de: T10–T11. Hecho cuando: fechas válidas, parciales, inválidas y sin zona horaria siguen la especificación, sin conversión horaria ni mezcla de fuentes.
- [x] **T13 (20 min) — Aplicar la fecha de modificación como último recurso.** RF: RF-5–RF-7, RF-18. Depende de: T12. Hecho cuando: si la fecha original falta o es incompleta/inválida se usa una fecha de modificación válida, se marca como estimada y se comunica su fuente.
- [x] **T14 (15 min) — Asignar `SIN_AÑO` y `SIN_MES`.** RF: RF-7, RF-18. Depende de: T12–T13. Hecho cuando: los casos sintéticos sin año o sin mes reciben el destino especificado y no participan en viajes.

## 4. Clasificación y destinos

- [x] **T15 (20 min) — Formar rutas anuales y mensuales.** RF: RF-8. Depende de: T14. Hecho cuando: las pruebas verifican `AAAA/MM-Mes` y los doce nombres de mes en español.
- [x] **T16 (20 min) — Reconocer capturas por nombre.** RF: RF-8, RF-13. Depende de: T14–T15. Hecho cuando: términos independientes, mayúsculas, separadores y subcadenas no válidas se clasifican según la regla, con y sin año.
- [x] **T17 (20 min) — Preparar los elementos elegibles para viajes.** RF: RF-9, RF-13. Depende de: T12, T16. Hecho cuando: solo medios con fecha completa que no sean capturas participan y quedan ordenados por fecha y ruta relativa.
- [x] **T18 (25 min) — Detectar ventanas candidatas de viaje.** RF: RF-9. Depende de: T17. Hecho cuando: las pruebas distinguen 40 de 41 elementos, menos de 168 horas de exactamente 168 y ventanas no solapadas.
- [x] **T19 (25 min) — Separar viajes por baja actividad.** RF: RF-10. Depende de: T18. Hecho cuando: dos días naturales consecutivos con menos de 10 elementos combinados separan segmentos, las pausas solapadas se fusionan y los elementos de la pausa quedan en el mes.
- [x] **T20 (20 min) — Validar los segmentos resultantes.** RF: RF-10, RF-12. Depende de: T19. Hecho cuando: solo segmentos con más de 40 elementos en menos de 168 horas son viajes; los demás quedan directamente en su mes.
- [x] **T21 (20 min) — Ubicar y nombrar viajes en una ejecución.** RF: RF-8, RF-11, RF-12. Depende de: T15, T20. Hecho cuando: viajes que cruzan mes/año quedan en el mes/año de inicio, reciben nombre consecutivo dentro del mes y los elementos fuera de viajes quedan directamente en su mes.
- [x] **T22 (15 min) — Registrar la explicación de cada asignación.** RF: RF-5, RF-7–RF-13, RF-18. Depende de: T13–T21. Hecho cuando: cada elemento clasificado lleva motivo legible y procedencia de fecha para el informe.

## 5. Manifiesto JSON

- [x] **T23 (20 min) — Leer y validar el manifiesto.** RF: RF-17, RF-20. Depende de: T04. Hecho cuando: la ausencia se trata como primera ejecución y un manifiesto JSON inválido se rechaza sin reemplazarlo ni iniciar copias.
- [x] **T24 (20 min) — Actualizar el manifiesto de forma atómica.** RF: RF-11, RF-17, RF-18, RF-20. Depende de: T23. Hecho cuando: la actualización completa sustituye el manifiesto y un fallo no deja un JSON truncado presentado como válido.
- [x] **T25 (20 min) — Persistir inventario y ejecuciones sin medios binarios.** RF: RF-11, RF-17, RF-18, RF-20. Depende de: T04, T24. Hecho cuando: el manifiesto contiene origen/ruta relativa, identidad de contenido, asignación, destino, estado y resumen de ejecución, pero ningún byte multimedia.
- [x] **T26 (20 min) — Conservar numeración de viajes entre ejecuciones.** RF: RF-11, RF-20. Depende de: T21, T23–T25. Hecho cuando: se mantienen los nombres guardados y un viaje nuevo recibe el siguiente número no utilizado en su mes de inicio.

## 6. Duplicados y copia

- [x] **T27 (20 min) — Calcular identidad de contenido.** RF: RF-14, RF-17, RF-20. Depende de: T07. Hecho cuando: cada archivo procesable obtiene un hash estable y la igualdad se confirma comparando bytes antes de declararlo duplicado.
- [x] **T28 (20 min) — Elegir representante determinista de duplicados.** RF: RF-14. Depende de: T16, T20, T27. Hecho cuando: duplicados con rutas o asignaciones distintas conservan solo el representante cuya ruta relativa va primero alfabéticamente, sin distinguir mayúsculas.
- [x] **T29 (20 min) — Resolver colisiones de nombres.** RF: RF-15. Depende de: T15, T21, T28. Hecho cuando: contenido diferente con el mismo nombre conserva ambos archivos usando el siguiente sufijo numérico libre antes de la extensión.
- [x] **T30 (25 min) — Copiar sin alterar originales ni sobrescribir destino.** RF: RF-2–RF-4, RF-15. Depende de: T05–T08, T29. Hecho cuando: una prueba de integración verifica contenido copiado, originales intactos, publicación solo en ruta libre y ausencia de sobrescritura.
- [x] **T31 (20 min) — Registrar errores y fallos parciales de copia.** RF: RF-4, RF-16, RF-18. Depende de: T30. Hecho cuando: fallos de lectura/copia se registran por archivo, el lote continúa y ninguna copia fallida aparece como completada.
- [x] **T32 (20 min) — Deduplicar contra todo el destino.** RF: RF-14, RF-15, RF-17. Depende de: T23–T31. Hecho cuando: la ejecución no crea una segunda copia idéntica en ninguna carpeta del destino y respeta conflictos de contenido distinto.

## 7. Reejecución y resultado

- [x] **T33 (20 min) — Reconocer archivos sin cambios entre ejecuciones.** RF: RF-11, RF-17, RF-20. Depende de: T25–T26, T30–T32. Hecho cuando: misma ruta relativa y mismo contenido se reconocen desde el manifiesto, mantienen el número de viaje y no crean otra copia.
- [x] **T34 (20 min) — Notificar cambios, renombres y desapariciones del origen.** RF: RF-17, RF-18, RF-20. Depende de: T33. Hecho cuando: el contenido modificado conserva la copia anterior y se informa; el renombrado se trata como nueva ruta; la desaparición no borra el destino.
- [x] **T35 (20 min) — Construir el informe de ejecución en español.** RF: RF-1, RF-5, RF-7, RF-11, RF-13–RF-20. Depende de: T08, T22, T25, T31–T34. Hecho cuando: aparecen contadores, asignación/motivo por archivo compatible, fuente de fecha, cambios, errores y estado correcto.
- [x] **T36 (20 min) — Conectar la CLI con la ejecución completa.** RF: RF-2, RF-3, RF-18, RF-19. Depende de: T05–T08, T22–T26, T29–T35. Hecho cuando: el usuario indica origen y destino, ejecuta el flujo y consulta el resumen, sin reglas de clasificación dentro de la CLI.
- [x] **T37 (15 min) — Verificar ejecución local y consulta posterior.** RF: RF-18–RF-20. Depende de: T35–T36. Hecho cuando: el resultado se consulta después de la ejecución y las pruebas confirman que ningún archivo o metadato sale del equipo.

## 8. Verificación integral

- [x] **T38 (25 min) — Ejecutar pruebas de aceptación por requisito.** RF: RF-1–RF-20. Depende de: T01–T37. Hecho cuando: existe al menos una prueba de aceptación por cada RF y todas las pertinentes están en verde.
- [x] **T39 (20 min) — Completar pruebas de casos límite e integridad.** RF: RF-1–RF-20. Depende de: T38. Hecho cuando: se verifican rutas inválidas, enlaces simbólicos, umbrales exactos, fallos parciales, duplicados, colisiones, manifiesto inválido y originales intactos con fixtures sintéticos.
- [x] **T40 (15 min) — Revisar trazabilidad final.** RF: RF-1–RF-20. Depende de: T38–T39. Hecho cuando: cada RF aparece asociado a una tarea, una prueba de aceptación y evidencia de cumplimiento sin comportamiento fuera de la especificación.

## Evidencia de aceptación por requisito

Pruebas ejecutadas con `PYTHONPATH=src python3 -m unittest discover -s tests -v`; todas finalizaron correctamente. Los medios se crean sintéticamente en directorios temporales.

| RF | Pruebas de aceptación y evidencia |
|---|---|
| RF-1 | `test_scans_extensions_recursively_and_counts_unsupported_case_insensitively`, `test_empty_compatible_scan_completes_and_counts_ignored` |
| RF-2 | `test_end_to_end_copy_preserves_originals_and_reports_assignments`, `test_cli_organize_and_report_commands` |
| RF-3 | `test_rejects_equal_or_nested_paths_and_bad_source`, `test_rejects_symlink_source`, `test_scanner_does_not_follow_symlink_directories_or_files`, `test_scanner_excludes_destination_subtree_when_called_directly` |
| RF-4 | `test_end_to_end_copy_preserves_originals_and_reports_assignments`, `test_rename_and_source_deletion_never_remove_existing_destination` |
| RF-5 | `test_image_date_and_mtime_fallback`, `test_mp4_uses_quicktime_creation_date`, `test_conflicting_original_dates_are_reported_and_fallback_used` |
| RF-6 | `test_parses_date_and_preserves_displayed_wall_time` |
| RF-7 | `test_month_names_and_unknown_date_buckets`, `test_partial_year_routes_to_sin_mes`, `test_partial_year_hint_is_used_only_when_mtime_is_unavailable` |
| RF-8 | `test_destination_paths_for_month_screenshot_and_unknown_date`, `test_month_names_and_unknown_date_buckets` |
| RF-9 | `test_exact_trip_threshold_and_window_boundary` |
| RF-10 | `test_two_low_activity_days_split_two_qualifying_trips`, `test_ten_across_two_days_does_not_split_and_cross_month_uses_start_month`, `test_overlapping_quiet_periods_merge_into_one_pause`, `test_segments_not_individually_over_threshold_stay_in_month` |
| RF-11 | `test_ten_across_two_days_does_not_split_and_cross_month_uses_start_month`, `test_cross_year_trip_uses_start_year`, `test_previous_trip_name_is_preserved`, `test_new_trip_gets_next_number_and_keeps_previous_folder_name` |
| RF-12 | `test_exact_trip_threshold_and_window_boundary`, `test_segments_not_individually_over_threshold_stay_in_month` |
| RF-13 | `test_screenshot_tokens_are_case_insensitive_and_not_substrings`, `test_destination_paths_for_month_screenshot_and_unknown_date` |
| RF-14 | `test_source_duplicates_create_one_copy`, `test_exact_duplicate_representative_is_alphabetical`, `test_external_exact_duplicate_is_reused_and_manifest_has_no_media_bytes` |
| RF-15 | `test_copy_does_not_overwrite_and_uses_next_suffix`, `test_different_contents_with_same_name_get_suffix` |
| RF-16 | `test_metadata_error_continues_using_filesystem_date_and_marks_partial`, `test_metadata_error_on_duplicate_is_reported_as_partial`, `test_copy_failure_is_recorded_and_later_files_continue` |
| RF-17 | `test_rerun_skips_same_files_and_report_command_can_read_latest_run`, `test_changed_source_keeps_previous_copy_and_notifies_without_error_status`, `test_rename_and_source_deletion_never_remove_existing_destination` |
| RF-18 | `test_end_to_end_copy_preserves_originals_and_reports_assignments`, `test_metadata_error_continues_using_filesystem_date_and_marks_partial`, `test_copy_failure_is_recorded_and_later_files_continue`, `test_cli_returns_failure_code_for_invalid_paths_and_report_errors` |
| RF-19 | `test_cli_organize_and_report_commands`, `test_rerun_skips_same_files_and_report_command_can_read_latest_run` |
| RF-20 | `test_missing_manifest_is_first_run_and_round_trips_atomically`, `test_invalid_manifest_is_rejected_without_replacement`, `test_manifest_replace_failure_keeps_previous_bytes`, `test_external_exact_duplicate_is_reused_and_manifest_has_no_media_bytes` |

La revisión de privacidad confirmó que la extracción se realiza mediante ExifTool local y que la aplicación no incluye clientes HTTP ni llamadas de red. La CLI se comprobó con `PYTHONPATH=src python3 -m clasifoto --help`; `python3 -m compileall -q src tests` también finalizó correctamente.

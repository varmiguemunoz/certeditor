# certeditor

## 1. Preparar el proyecto

- [x] Agregar dependencias al `.toml`: `textual`, `pymupdf`

## 2. Guardar y leer el usuario

- [x] Escribir la prueba de `get_user` (sin usuario devuelve `None`)
- [x] Escribir la prueba de `save_user` (guarda, y guardar de nuevo actualiza)
- [x] Implementar `get_user`
- [x] Implementar `save_user`

## 3. Guardar y leer la carpeta

- [x] Escribir la prueba de `get_files_path` (sin carpeta devuelve `None`)
- [x] Escribir la prueba de `save_files_path` (guarda, y guardar de nuevo reemplaza)
- [x] Implementar `get_files_path`
- [x] Implementar `save_files_path`

## 4. Listar los PDFs de una carpeta

- [x] Escribir la prueba de `list_pdfs` (solo devuelve `.pdf`)
- [x] Implementar `list_pdfs`

## 5. Encontrar la posición del nombre en el PDF

- [x] Crear un PDF de muestra dentro de la prueba
- [x] Escribir la prueba de `find_text_positions` (devuelve página y posición)
- [x] Implementar `find_text_positions`

## 6. Generar el PDF modificado

- [x] Escribir la prueba de `generate_modified_pdf` (crea archivo nuevo, el original queda igual, el texto nuevo aparece)
- [x] Implementar `generate_modified_pdf`
- [ ] Probar con un certificado real y revisar cómo se ve

## 7. Arrancar la app

- [x] Crear la app Textual con tema, header y footer
- [x] Al iniciar, leer la base de datos y decidir la primera pantalla
- [x] Escribir la prueba: sin usuario abre la pantalla de nombre

## 8. Pantalla de nombre

- [x] Campo de texto para el nombre
- [x] Enter guarda con `save_user` y pasa a la pantalla de carpeta
- [x] No avanzar si el nombre está vacío

## 9. Pantalla de carpeta

- [x] Mensaje en el header: para qué se elige la carpeta
- [x] Árbol que muestra solo carpetas, desde la carpeta personal
- [x] Barra de búsqueda que filtra por nombre
- [x] Al elegir una carpeta, guardar con `save_files_path` y pasar a la lista de PDFs

## 10. Pantalla de PDFs

- [x] Listar los PDFs de la carpeta guardada
- [x] Seleccionar un solo PDF con Enter
- [x] Leerlo, modificarlo con el nombre del usuario y generar el PDF nuevo
- [x] Mostrar aviso con la ruta del archivo generado
- [x] Manejar carpeta sin PDFs o carpeta que ya no existe

## 11. Pantalla de settings

- [x] Atajo visible en el footer para abrirla
- [x] Campo para cambiar el nombre
- [x] Opción para cambiar la carpeta
- [x] Guardar y volver a la pantalla anterior

## 12. Cierre

- [x] Pruebas de interfaz: primer arranque y arranque con datos guardados
- [ ] Revisar pruebas, tipos y código sin uso
- [x] Dejar el comando `certeditor` funcionando desde el `.toml`

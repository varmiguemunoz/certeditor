# certeditor

## 1. Preparar el proyecto

- [ ] Agregar dependencias al `.toml`: `textual`, `pymupdf`

## 2. Guardar y leer el usuario

- [ ] Escribir la prueba de `get_user` (sin usuario devuelve `None`)
- [ ] Escribir la prueba de `save_user` (guarda, y guardar de nuevo actualiza)
- [ ] Implementar `get_user`
- [ ] Implementar `save_user`

## 3. Guardar y leer la carpeta

- [ ] Escribir la prueba de `get_files_path` (sin carpeta devuelve `None`)
- [ ] Escribir la prueba de `save_files_path` (guarda, y guardar de nuevo reemplaza)
- [ ] Implementar `get_files_path`
- [ ] Implementar `save_files_path`

## 4. Listar los PDFs de una carpeta

- [ ] Escribir la prueba de `list_pdfs` (solo devuelve `.pdf`)
- [ ] Implementar `list_pdfs`

## 5. Encontrar la posición del nombre en el PDF

- [ ] Crear un PDF de muestra dentro de la prueba
- [ ] Escribir la prueba de `find_text_positions` (devuelve página y posición)
- [ ] Implementar `find_text_positions`

## 6. Generar el PDF modificado

- [ ] Escribir la prueba de `generate_modified_pdf` (crea archivo nuevo, el original queda igual, el texto nuevo aparece)
- [ ] Implementar `generate_modified_pdf`
- [ ] Probar con un certificado real y revisar cómo se ve

## 7. Arrancar la app

- [ ] Crear la app Textual con tema, header y footer
- [ ] Al iniciar, leer la base de datos y decidir la primera pantalla
- [ ] Escribir la prueba: sin usuario abre la pantalla de nombre

## 8. Pantalla de nombre

- [ ] Campo de texto para el nombre
- [ ] Enter guarda con `save_user` y pasa a la pantalla de carpeta
- [ ] No avanzar si el nombre está vacío

## 9. Pantalla de carpeta

- [ ] Mensaje en el header: para qué se elige la carpeta
- [ ] Árbol que muestra solo carpetas, desde la carpeta personal
- [ ] Barra de búsqueda que filtra por nombre
- [ ] Al elegir una carpeta, guardar con `save_files_path` y pasar a la lista de PDFs

## 10. Pantalla de PDFs

- [ ] Listar los PDFs de la carpeta guardada
- [ ] Seleccionar un solo PDF con Enter
- [ ] Leerlo, modificarlo con el nombre del usuario y generar el PDF nuevo
- [ ] Mostrar aviso con la ruta del archivo generado
- [ ] Manejar carpeta sin PDFs o carpeta que ya no existe

## 11. Pantalla de settings

- [ ] Atajo visible en el footer para abrirla
- [ ] Campo para cambiar el nombre
- [ ] Opción para cambiar la carpeta
- [ ] Guardar y volver a la pantalla anterior

## 12. Cierre

- [ ] Pruebas de interfaz: primer arranque y arranque con datos guardados
- [ ] Revisar pruebas, tipos y código sin uso
- [ ] Dejar el comando `certeditor` funcionando desde el `.toml`

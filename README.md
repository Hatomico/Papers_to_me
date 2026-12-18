# Mesa de Inspección Burocrática

![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python&logoColor=white)
![Pygame CE](https://img.shields.io/badge/Pygame--CE-2.5.0%2B-green)
![License](https://img.shields.io/badge/License-MIT-yellow.svg)
![Status](https://img.shields.io/badge/Status-Activo-success)

Panel de tareas y escritorio interactivo de escritorio inspirado en la estética y tactilidad de **Papers, Please**. Diseñado en Python con `pygame-ce` bajo una arquitectura modular, permite organizar notas, carpetas, calendarios, imágenes, accesos a documentos, tachuelas con hilos y clips de papel sobre una mesa de trabajo con persistencia automática.

---

## Características principales

- **Notas editables (`NOTA` y `CHICA`)**: Cuatro colores disponibles (*Amarillo*, *Rosado*, *Verde* y *Blanco*), edición directa con doble clic, formato de texto enriquecido (`Ctrl+B` negrita, `Ctrl+H` resaltado, `Ctrl+T` tachado), soporte de portapapeles (`Ctrl+C`, `Ctrl+X`, `Ctrl+V`) y filas con marcadores circulares de estado o `X`.
- **Carpetas amarillas**: Permiten agrupar documentos en el escritorio y cuentan con pestaña editable mediante doble clic.
- **Calendario interactivo**: Vista mensual donde puedes marcar o desmarcar días con una `X` haciendo clic.
- **Tachuelas e hilos**: Fija cualquier documento al escritorio para evitar moverlo por accidente y conecta tachuelas entre sí con hilos para trazar relaciones.
- **Clips de papel**: Une múltiples documentos para arrastrarlos como un solo bloque conservando su orden de capas.
- **Arrastrar y soltar (*Drag & Drop*)**:
  - **Imágenes** (`.png`, `.jpg`, `.jpeg`, `.bmp`, `.gif`, `.webp`): se incorporan a la mesa como tarjetas visuales (copiándose localmente en `imagenes_mesa/` si está habilitado en `config.py`).
  - **Documentos y tickets** (`.xlsx`, `.xls`, `.pptx`, `.ppt`, `.docx`, `.doc`, `.pdf`): se muestran como tickets en la mesa.
- **Gabinete de archivos e incinerador**: Gabinete lateral para archivar elementos y papelera/incinerador en la barra superior para eliminar documentos, tachuelas o clips arrastrándolos encima.
- **Escritorio desplazable**: Superficie de trabajo con el doble de altura que la ventana visible (`1100x720`), navegable con la rueda del ratón.

---

## Estructura del proyecto

```text
mesa_inspeccion/
├── main.py                  # Punto de entrada, bucle principal y despacho de eventos
├── config.py                # Constantes globales, rutas, paleta de colores y tiempos
├── controlador.py           # Lógica de interacción (ratón, teclado, arrastre y acciones)
├── mesa.py                  # Estado del escritorio: documentos, capas, grupos y cámara
├── storage.py               # Serialización JSON, guardado atómico, respaldo y autoguardado
├── clipboard.py             # Gestión del portapapeles del sistema
├── fonts.py                 # Carga y caché de fuentes tipográficas
├── ejecutar.bat             # Lanzador rápido para Windows
├── requirements.txt         # Dependencias del proyecto
├── LICENSE                  # Licencia MIT
├── models/                  # Modelos de datos y renderizado de cada elemento
│   ├── base.py              # Clase base Documento y utilidades de geometría
│   ├── carpeta_amarilla.py  # Carpeta contenedora con pestaña editable
│   ├── clip_papel.py        # Unión de documentos en grupo
│   ├── documento_calendario.py # Calendario mensual interactivo
│   ├── documento_editable.py   # Notas grandes y chicas con texto enriquecido
│   ├── documento_imagen.py  # Tarjetas de imagen arrastradas a la mesa
│   ├── documento_ticket.py  # Tickets para archivos Office y PDF
│   ├── gabinete.py          # Gabinete lateral de archivos
│   ├── layout_texto.py      # Maquetación y ajuste de líneas de texto
│   ├── registro.py          # Registro de tipos para deserialización
│   ├── segmento_texto.py    # Segmentos con formato (negrita, resaltado, tachado)
│   └── tachuela.py          # Tachuelas e hilos conectores
└── ui/                      # Componentes de interfaz de usuario
    ├── barra_superior.py    # Cabecera de la garita con botones y menús desplegables
    ├── botones.py           # Botones simples y desplegables
    ├── efectos.py           # Sombras y efectos visuales
    ├── garita.py            # Renderizado del escritorio y fondo de la garita
    └── papelera.py          # Incinerador en la barra superior
```

---

## Requisitos e instalación

### Requisitos previos
- **Python 3.10** o superior.
- Sistema operativo Windows (recomendado; compatible con `ejecutar.bat`).

### Instalación paso a paso

1. Clona el repositorio y entra en la carpeta del proyecto:
   ```bash
   git clone https://github.com/<tu-usuario>/mesa_inspeccion.git
   cd mesa_inspeccion
   ```

2. *(Opcional pero recomendado)* Crea y activa un entorno virtual:
   ```bash
   python -m venv .venv
   .venv\Scripts\activate
   ```

3. Instala las dependencias:
   ```bash
   pip install -r requirements.txt
   ```

### Ejecución

- **Desde terminal**:
  ```bash
  python main.py
  ```
- **En Windows (acceso directo)**:
  Haz doble clic en `ejecutar.bat`.

---

## Uso y persistencia de datos

### Controles rápidos
- **Doble clic en nota**: entrar en modo edición.
- **Enter en título**: añadir/gestionar filas.
- **Doble clic en pestaña de carpeta**: editar el nombre de la carpeta.
- **Clic en día del calendario**: marcar o desmarcar con `X`.
- **`Ctrl+C` / `Ctrl+X` / `Ctrl+V`**: copiar, cortar y pegar texto.
- **`Ctrl+B` / `Ctrl+H` / `Ctrl+T`**: aplicar negrita, resaltado o tachado.
- **Rueda del ratón**: desplazar el escritorio verticalmente.

### Persistencia local
La aplicación guarda automáticamente el estado completo del escritorio cada 3 segundos (así como al perder el foco o cerrar la ventana) mediante escritura atómica en **`estado_mesa.json`**, generando además copias de seguridad periódicas en **`estado_mesa.json.bak`**. Las imágenes arrastradas se almacenan localmente en **`imagenes_mesa/`**.

> **Nota:** Estos archivos de estado e imágenes locales se generan automáticamente en tu equipo y están excluidos del repositorio mediante `.gitignore` para proteger tu información personal.

---

## Capturas de pantalla

<!-- Agrega tus capturas en la carpeta docs/ y descomenta la línea inferior -->
<!-- ![Mesa de Inspección Burocrática](docs/captura.png) -->

*Próximamente: capturas de pantalla del escritorio en funcionamiento.*

---

## Licencia

Este proyecto está bajo la licencia **MIT**. Consulta el archivo [LICENSE](LICENSE) para más detalles.

**Autor:** Carlos (2026)

# Changelog

Este archivo sigue el formato de [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) y el proyecto usa [versionado semántico](https://semver.org/lang/es/).

## [Unreleased]

## [0.3.0] - 2026-12-25

Tarjetas de Anki por curso y sesiones de estudio que avanzan y se pueden continuar.

### Added

- Exportación a Anki, con un mazo por curso: todos los patrones como pregunta y respuesta, con la pepa, la trampa y los avisos de cada clave. Primero salen los que más se repiten.
- App: una sesión o un simulacro sin terminar se puede continuar desde Hoy, en el mismo equipo. En los simulacros con tiempo, el reloj se detiene al salir.
- App, simulacro: cantidad de tarjetas a elección, además de 10, 20, 50 y 100.

### Fixed

- App: el contador avanza con cada tarjeta respondida. Antes, al fallarlas, se quedaba en 0 y se repetían siempre las mismas 5. Ahora lo fallado vuelve una sola vez, al final de la sesión.

## [0.2.0] - 2026-12-25

EsSalud completo: las 17 áreas del examen y una app para practicar con el avance guardado en la nube.

### Added

- Pediatría (268 patrones).
- Las demás especialidades del examen: 14 áreas nuevas y 892 patrones.
- Las preguntas de Ginecología que faltaban (73 patrones más). En total son 17 áreas, 1767 patrones y 301 fijas, y ninguna pregunta queda sin patrón.
- App: repaso de las tarjetas falladas, y estudio por área o por tema con un toque.
- «Qué marcar» en las claves dudosas: cómo elegir según las opciones o el origen de cada clave.
- Trampas en las 158 fijas que no tenían, con un aviso mientras nadie las revise.
- App, guardado automático del avance por correo, con un Worker de Cloudflare detrás de Access, para seguir en cualquier equipo.
- App, «Mi avance»: fecha del examen con meta diaria, historial de simulacros con las áreas por reforzar, y copia del avance para guardarla, enviarla o recuperarla en otro equipo. Al recuperar, queda lo más reciente de cada tarjeta.
- App, «Practicar»: exámenes por año y simulacros con o sin tiempo, por tipo (mezcla, típico o atípico), con tarjetas nuevas, al azar o ya vistas, y filtros por área, tema y año. Incluye la búsqueda, y permite practicar lo encontrado.
- Una guía puede reunir varias especialidades pequeñas (`incluye` en la configuración).
- Hoja de Word solo con las fijas: los patrones que cayeron en 2 exámenes o más.

### Changed

- App, tarjeta: los títulos son «Fórmula», «Respuesta» y «Trampa» (antes, «No confundir»).
- App más sencilla: se abre en «Hoy», con un solo botón para empezar. Salen primero los repasos, luego las fijas y después el resto.
- App: los botones de respuesta quedan fijos abajo; los años, el código y «Corregir» pasan a «Ver detalles».
- App: «atrás» en el teléfono vuelve a la pantalla anterior.
- La búsqueda muestra hasta 50 patrones a la vez.
- La guía distingue las preguntas sin patrón de las que ya están en un patrón de otra especialidad.

### Fixed

- Un patrón ya no dice «clave resuelta con IA» si una pregunta suelta traía la clave de su fuente.
- Las notas ya no cambian «pH» por «PH».

## [0.1.0] - 2026-12-24

Primera versión: piloto con el examen de internado de EsSalud.

### Added

- Cruce de fuentes que detecta preguntas repetidas con otra redacción y alinea los años.
- Guía en Markdown con patrones «pistas → respuesta», número mínimo de exámenes y avisos de clave dudosa.
- Revisión obligatoria de la evidencia en los patrones que se repiten.
- App de estudio en una sola página, que funciona sin internet, con repaso espaciado, búsqueda y revisión.
- Varias especialidades: Ginecología y Obstetricia (239 patrones) y Cirugía (295 patrones).
- Nota «Guía actual» cuando una guía clínica vigente difiere de la clave del examen.
- Exportación a Word para que otra persona revise los patrones.
- Datos inventados de demostración y pruebas automáticas.

Las preguntas, los patrones reales y las guías completas no se incluyen en el repositorio.

[Unreleased]: https://github.com/zumaetaadriel2/patrones-ia/compare/v0.3.0...develop
[0.3.0]: https://github.com/zumaetaadriel2/patrones-ia/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/zumaetaadriel2/patrones-ia/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/zumaetaadriel2/patrones-ia/releases/tag/v0.1.0

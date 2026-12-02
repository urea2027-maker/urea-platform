# Arquitectura

## Estructura

```
urea-platform/
├── front/                 → submodule → urea-front
├── back/                  → submodule → urea-back
├── scripts/
│   ├── sync.sh            # pull de ambos submodules a su rama main
│   ├── build.sh           # compila back y luego front
│   └── status.sh          # git status resumido de ambos
├── Makefile               # make sync | build | build-front | build-back | status
├── .github/workflows/
│   └── build.yml          # checkout con submodules: recursive + build de ambos
├── docs/                  # arquitectura y contratos front/back
├── .gitignore
└── README.md
```

## Por qué submodules

El requisito es tener un único punto de entrada **sin perder la independencia** de `urea-front` y `urea-back`: cada uno conserva su historial, su CI y recibe push por separado. El paraguas solo guarda un puntero (commit SHA) a cada uno.

| Opción        | Historial original | Push independiente a los repos originales | Fija versiones compatibles | Coste |
| ------------- | ------------------ | ----------------------------------------- | -------------------------- | ----- |
| **Submodules** | Intacto            | Sí, desde `front/` y `back/`              | Sí (SHA en el paraguas)    | Detached HEAD y `git add front back` para fijar versión |
| Subtree       | Se copia/mezcla en el paraguas | Posible, pero con `git subtree push` (lento, propenso a errores) | Implícito | Dos fuentes de verdad; historial duplicado |
| Monorepo      | Hay que migrarlo (o perderlo) | No: los repos originales dejarían de existir | Trivial | Migración, permisos y CI unificados; rompe el requisito |

Submodules es la única opción que cumple a la vez «sin migrar historial» y «los repos originales siguen vivos».

## Versionado

`.gitmodules` fija `branch = main` para ambos, lo que permite `git submodule update --remote`. El commit **realmente** usado por el paraguas es el SHA registrado en su índice; solo cambia cuando se hace `git add front back` + commit.

## CI

`build.yml` hace checkout con `submodules: recursive`, de modo que compila exactamente los commits fijados. Los submodules usan URLs HTTPS públicas; si alguno pasara a ser privado, `actions/checkout` necesitaría un token (`token:`) con acceso a ese repo.

## Contratos front/back

_Pendiente._ Cuando se defina el backend, documentar aquí:

- API (REST/GraphQL/otros), base URL por entorno y esquema (p. ej. OpenAPI).
- Autenticación y manejo de errores.
- Versión mínima compatible de cada lado (el SHA fijado en el paraguas es la fuente de verdad).

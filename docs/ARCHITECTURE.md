# Arquitectura

## Estructura

```
urea-platform/
├── front/                 → submodule → urea-front
├── back/                  → submodule → urea-back (Go, Lambda, DynamoDB)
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

- `back/api/openapi.yaml` es la fuente del contrato REST; Go genera tipos y handlers desde ese
  archivo. El contrato de diseño del front está en `front/specs/005-backend-contract/`.
- El front configura la URL con `VITE_API_URL`. El backend verifica tokens Cognito y obtiene de
  ellos usuario, rol y empresa; el cliente no manda la empresa para escoger un tenant.
- DynamoDB bajo demanda implementa `store.Store`; las reglas de negocio viven en `internal/service`
  y las pruebas de contrato permiten añadir otro adaptador relacional cuando el producto lo necesite.
- En una tabla, `pk = C#<company>` aísla datos de flota; `sk` distingue conductores, vehículos,
  viajes y órdenes. Telemetría usa `TEL#<company>#<driver>` y TTL de 7 días. El índice local `lsi1`
  consulta órdenes por conductor. Cambios de claves deben conservar los patrones de acceso y las
  pruebas de drift entre Go y CDK.
- La infraestructura CDK aplica concurrencia Lambda por defecto de 5, throttling de API, límites
  de capacidad DynamoDB, IAM de mínimo privilegio, bucket S3 privado, recuperación a punto en el
  tiempo, alarmas y presupuesto de alerta. El budget no es un tope de gasto. El runbook está en
  `back/docs/runbook.md`.

El SHA que fija el paraguas es la versión compatible del front/back; cada submodule conserva su CI.

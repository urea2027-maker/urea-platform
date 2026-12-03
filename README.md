# urea-platform

Repositorio paraguas de la plataforma Urea. Es el **único punto de entrada** para trabajar con:

| Carpeta  | Repo original                                                    | Tecnología                                   |
| -------- | ---------------------------------------------------------------- | -------------------------------------------- |
| `front/` | [urea-front](https://github.com/urea2027-maker/urea-front)       | React 19 + Vite + TypeScript + Capacitor (Node >= 22) |
| `back/`  | [urea-back](https://github.com/urea2027-maker/urea-back)         | Go + AWS Lambda, API Gateway HTTP, DynamoDB, Cognito y S3 |

Cada carpeta es un **git submodule**: los repos originales siguen existiendo y recibiendo push de forma independiente. Este repo solo fija **qué commit de cada uno forma una versión compatible**.

## Clonar

```bash
git clone --recurse-submodules https://github.com/urea2027-maker/urea-platform.git
cd urea-platform
make sync   # deja front/ y back/ en la rama main
```

Si ya clonaste sin `--recurse-submodules`: `make init`.

## Flujo diario

1. **Sincronizar**: `make sync` (trae `main` de ambos submodules).
2. **Trabajar** dentro de `front/` o `back/`: ramas, commits y push como en cualquier repo normal.
   ```bash
   cd front
   git checkout -b mi-cambio
   # ...editar...
   git commit -am "feat: algo" && git push
   ```
3. **Fijar la versión** (cuando el cambio ya está en `main` del repo original): vuelve al paraguas y registra el nuevo commit.
   ```bash
   cd ..
   git add front back
   git commit -m "chore: bump front/back"
   git push
   ```

## Comandos (Makefile)

| Comando            | Qué hace                                                        |
| ------------------ | --------------------------------------------------------------- |
| `make init`        | `git submodule update --init --recursive` + `make sync`         |
| `make sync`        | `checkout main` + `pull --ff-only` en ambos submodules          |
| `make build`       | Compila back y luego front                                      |
| `make build-front` | `npm ci && npm run build` en `front/`                           |
| `make build-back`  | Compila `back/` (avisa y continúa si aún no hay build)          |
| `make status`      | `git status -sb` y último commit de paraguas, front y back      |

Los scripts viven en `scripts/` y se pueden ejecutar directamente con Git Bash (`bash scripts/sync.sh`) si no tienes `make`.

## ⚠️ Detached HEAD

Tras `git clone --recurse-submodules` o `git submodule update`, cada submodule queda en **detached HEAD** en el commit que fija el paraguas. Si haces commits ahí, **no pertenecen a ninguna rama** y es fácil perderlos.

- Antes de trabajar, ejecuta `make sync` (o `git checkout main` dentro del submodule).
- `make sync` no toca submodules con cambios sin commitear: te avisa.
- Haz siempre push desde dentro de `front/` o `back/` **antes** de hacer `git add front back` en el paraguas; si no, el paraguas apuntará a un commit que nadie más puede descargar.

## CI

`.github/workflows/build.yml` compila el front y prueba/compila el back en cada push y pull request a `main`.
El despliegue del back es manual desde su workflow `Deploy`; no se crean recursos AWS con un push.

Más detalle en [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) y en el [runbook del back](back/docs/runbook.md).

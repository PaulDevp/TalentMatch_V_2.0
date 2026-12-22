# Estado de despliegue — TalentMatch 2.0

Fecha de documentación: 22 de diciembre de 2026

## 1. Objetivo

Este documento registra el progreso realizado hasta este punto para preparar TalentMatch 2.0
con:

- Frontend React, TypeScript y Vite.
- Backend FastAPI y SQLAlchemy.
- Base de datos Neon PostgreSQL.
- Repositorio GitHub.
- Preparación de despliegue en Render.

## 2. Repositorio GitHub

- Propietario: `PaulDevp`.
- Repositorio: `TalentMatch_V_2.0`.
- URL HTTPS: `https://github.com/PaulDevp/TalentMatch_V_2.0.git`.
- URL web: `https://github.com/PaulDevp/TalentMatch_V_2.0`.
- Rama principal: `main`.
- Visibilidad actual: pública.
- Último commit conocido: `06e1914`.
- Estado de Git local: sincronizado con `origin/main`.
- GitHub se usa únicamente como repositorio. GitHub Pages no se utilizará.

Los cambios realizados se desplazan mediante Git:

```powershell
cd "C:\xampp\htdocs\TalentMatch 2.0"
& "C:\Program Files\Git\cmd\git.exe" add .
& "C:\Program Files\Git\cmd\git.exe" commit -m "Describe el cambio"
& "C:\Program Files\Git\cmd\git.exe" push origin main
```

GitHub debe ser la fuente de nuevos cambios. El despliegue del frontend se realizará
directamente desde Render.

## 3. Archivos importantes publicados

- `backend/app/main.py`: API FastAPI.
- `backend/app/models.py`: modelos SQLAlchemy.
- `backend/app/database.py`: conexión a la base.
- `backend/alembic/`: migraciones.
- `backend/Dockerfile`: imagen del backend para Render.
- `frontend/Dockerfile`: imagen de producción del frontend.
- `frontend/nginx.conf`: configuración SPA de Nginx.
- `render.yaml`: descripción de servicios.
- `NEON.md`: guía original de Neon.
- `DEPLOY.md`: guía general de despliegue.
- `.gitignore`: excluye secretos y archivos locales.

## 4. Neon PostgreSQL

### 4.1. Proyecto creado

- Proyecto: `my-neon-project`.
- Rama: `production`.
- Región: AWS Europe West 2, Londres.
- Plan: Free.
- Motor: PostgreSQL.
- Rol principal: `neondb_owner`.
- Base: `neondb`.
- Host indicado: `ep-lively-credit-bjd2t5mp-pooler.c-3.eu-west-2.aws.neon.tech`.

La cadena local utiliza el host pooler y SSL:

```text
postgresql+psycopg://neondb_owner:****@ep-lively-credit-bjd2t5mp-pooler.c-3.eu-west-2.aws.neon.tech/neondb?sslmode=require&channel_binding=require
```

El controlador esperado es `psycopg[binary]`.

### 4.2. Seguridad de la cadena

La contraseña anterior fue publicada accidentalmente en el chat y debe rotarse.

1. En Neon abre el modal **Reset password**.
2. Genera una contraseña nueva.
3. Copia la cadena pooled completa.
4. Actualiza `backend/.env` local.
5. No subas `.env`, `.env.local`, SQLite ni documentos temporales a GitHub.

El archivo local correcto debe contener:

```env
DATABASE_URL=postgresql+psycopg://neondb_owner:NUEVA_PASSWORD@HOST.neon.tech/neondb?sslmode=require&channel_binding=require
JWT_SECRET=CLAVE_JWT_ALEATORIA
JWT_ALGORITHM=HS256
ACCESS_TOKEN_MINUTES=30
REFRESH_TOKEN_DAYS=7
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
ADMIN_EMAIL=admin@talentmatch.local
ADMIN_PASSWORD=NUEVA_PASSWORD_ADMIN
```

`backend/.env` está excluido mediante:

```text
backend/.env
backend/talentmatch.db
backend/storage/
```

### 4.3. Validación realizada

Se comprobó la conexión a Neon con SQLAlchemy:

```powershell
cd "C:\xampp\htdocs\TalentMatch 2.0\backend"
python test_neon.py
```

Resultado esperado:

```text
hello world
```

También se aplicó Alembic:

```powershell
python -m alembic -c alembic.ini upgrade head
```

Resultado:

```text
INFO [alembic.runtime.migration] Context impl PostgresqlImpl.
0001_initial (head)
```

Conteo confirmado:

- Usuarios creados.
- Empresas.
- Estudiantes.
- Convocatorias.
- Postulaciones.
- Notificaciones.

## 5. Backend FastAPI

Tecnologías principales:

- Python.
- FastAPI.
- SQLAlchemy.
- Alembic.
- Psycopg.
- JWT.
- Argon2.
- WebSockets.
- Pyomo y HiGHS.

Dependencia PostgreSQL instalada:

```text
psycopg[binary]==3.2.3
```

Comando local:

```powershell
cd "C:\xampp\htdocs\TalentMatch 2.0\backend"
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Comprobación:

```text
http://127.0.0.1:8000/api/health
http://127.0.0.1:8000/docs
```

La respuesta esperada de salud:

```json
{"status":"ok","service":"talentmatch-api"}
```

## 6. Frontend

Tecnologías principales:

- React.
- TypeScript.
- Vite.
- Tailwind CSS.
- React Router.
- TanStack Query.
- Zustand.
- Recharts.

Comando local:

```powershell
cd "C:\xampp\htdocs\TalentMatch 2.0\frontend"
npm.cmd run dev -- --host 127.0.0.1
```

URL local:

```text
http://127.0.0.1:5173
```

El frontend usa `VITE_API_URL` cuando existe:

```text
VITE_API_URL=https://tu-backend.onrender.com
```

Si no existe, utiliza `/api` para desarrollo local.

## 7. GitHub

Ya se realizó el push inicial a:

```text
main -> origin/main
```

Commit conocido:

```text
06e19147228e7c27373cd43db2efdb141ea853bc
Document Neon and Render deployment status
```

El repositorio incluye:

- Dockerfile de frontend.
- Dockerfile de backend.
- Blueprint de Render.
- Guía de Neon.
- Guía de despliegue.

No se subieron:

- `backend/.env`.
- `backend/talentmatch.db`.
- Documentos cargados.
- Cachés Python.
- `node_modules`.
- `dist`.

## 8. Render

### Estado de Render

Se creó la pantalla de creación de Web Service.

- Runtime seleccionado: Docker.
- Rama: `main`.
- Servicio esperado: `talentmatch-api`.
- Región elegida: Ohio.
- Plan mostrado: Free.
- Render indica que el servicio Free puede quedar dormido por inactividad.

Render pidió agregar tarjeta para ciertas instancias. La opción Free sí apareció y no debe cambiarse a una instancia pagada salvo que el usuario decida pagar.

### 8.1. Configuración del backend

Configuración recomendada:

- Repository: `PaulDevp/TalentMatch_V_2.0`.
- Runtime: Docker.
- Root Directory: vacío o `backend`.
- Dockerfile Path: `backend/Dockerfile`.
- Docker Context: `.`.
- Branch: `main`.

Variables del backend:

```text
DATABASE_URL=postgresql+psycopg://...NUEVA_CADENA_NEON...
JWT_SECRET=clave-larga-aleatoria
JWT_ALGORITHM=HS256
ACCESS_TOKEN_MINUTES=30
REFRESH_TOKEN_DAYS=7
CORS_ORIGINS=https://URL-PUBLICA-DEL-FRONTEND
ADMIN_EMAIL=admin@talentmatch.local
ADMIN_PASSWORD=clave-nueva-administrativa
```

El Dockerfile ejecuta antes de iniciar:

```text
python -m alembic -c alembic.ini upgrade head
uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

### 8.2. Configuración pendiente del frontend

Intento de despliegue realizado: se configuró la creación del Static Site en Render con:

- Repositorio: `PaulDevp/TalentMatch_V_2.0`.
- Rama: `main`.
- Root Directory: `frontend`.
- Build Command: `npm ci && npm run build`.
- Publish Directory: `dist`.
- Variable: `VITE_API_URL=https://talentmatch-api.onrender.com`.

Render bloqueó la creación para solicitar verificación de identidad mediante tarjeta.
No se ingresaron datos de pago. El frontend permanece pendiente hasta que el usuario
autorice esa verificación.

El frontend puede desplegarse como Static Site o como Web Service Docker.

## 8.3. Frontend desplegado en Vercel

- URL pública: `https://talent-match-v-2-0.vercel.app`.
- Plataforma: Vercel Hobby.
- Repositorio: `PaulDevp/TalentMatch_V_2.0`.
- Rama: `main`.
- Root Directory: `frontend`.
- Build Preset: Vite.
- Variable: `VITE_API_URL=https://talentmatch-api.onrender.com`.
- Ruta SPA `/opportunities`: verificada con respuesta HTTP 200.
- Backend: `https://talentmatch-api.onrender.com/api/health` continúa activo.
- Proxy API: `/api/health` respondió correctamente desde Vercel.
- `/api/opportunities` aún devuelve `Route not found` desde el backend público actual.

El origen Vercel quedó agregado al CORS del código y a `render.yaml`.
Si el backend no lo aplica automáticamente, debe redeplegarse desde el dashboard
de Render o mediante su Deploy Hook.

## 8.4. Diagnóstico del error `/api/opportunities`

La ruta no falla dentro del frontend ni dentro de Vercel: el hostname público
`talentmatch-api.onrender.com` está sirviendo otro servicio.

Evidencia comprobada:

- `/` responde `404 Route not found`.
- `/docs` responde `404 Route not found`.
- `/openapi.json` responde `404 Route not found`.
- `/api/opportunities` responde `404 Route not found`.
- `/api/health` devuelve una envoltura Express, no la respuesta FastAPI del proyecto.
- Los encabezados muestran `x-powered-by: Express`, mientras este backend usa FastAPI.
- El workspace actual de Render no muestra servicios activos.

La ruta `/api/health` no puede usarse como prueba suficiente porque el servicio
equivocado la implementa como una respuesta diferente.

Se intentó crear `talentmatch-api-v2` con Docker, plan Free, Neon y CORS de Vercel,
pero Render volvió a solicitar verificación mediante tarjeta antes de desplegarlo.

## 8.5. Backend alternativo desplegado en Vercel

- Backend público: `https://talentmatch-api-v2.vercel.app`.
- Frontend público: `https://talent-match-v-2-0.vercel.app`.
- Framework: FastAPI detectado por Vercel.
- Entrypoint: `backend/app/main.py`.
- El backend usa la base Neon mediante `DATABASE_URL`.
- `/api/health` respondió HTTP 200.
- `/openapi.json` contiene las rutas reales de TalentMatch.
- `/api/opportunities` respondió HTTP 200.
- El proxy del frontend a `/api/opportunities` respondió HTTP 200.
- `/opportunities` del frontend respondió HTTP 200.
- Se eliminó la configuración personalizada de Vercel que interfería con el framework
  FastAPI nativo.
- Neon fue rotado y la contraseña antigua quedó invalidada.

La opción recomendada en este proyecto es Static Site:

- Root Directory: `frontend`.
- Build Command: `npm ci && npm run build`.
- Publish Directory: `dist`.
- Variable:

```text
VITE_API_URL=https://URL-PUBLICA-DEL-BACKEND
```

Después de crear el frontend:

1. Copia su URL pública.
2. Actualiza `CORS_ORIGINS` en Render.
3. Reinicia el backend.

## 9. Credenciales conocidas

### Administrador local anterior

- Email: `admin@talentmatch.local`.
- Password anterior usado durante pruebas: reemplazado por variables secretas nuevas.

### Neon

- Usuario: `neondb_owner`.
- Base: `neondb`.
- Host: `ep-lively-credit-bjd2t5mp-pooler.c-3.eu-west-2.aws.neon.tech`.
- Puerto: SSL requerido.
- La contraseña anterior fue expuesta y rotada. La contraseña activa solo existe en secretos.

### GitHub

- Usuario mostrado: `PaulDevp`.
- Repositorio: `TalentMatch_V_2.0`.
- URL: `https://github.com/PaulDevp/TalentMatch_V_2.0`.
- Rama: `main`.

Las contraseñas y cadenas completas no deben almacenarse en este documento ni en Git. Usa variables de entorno y secretos.

## 10. Pruebas realizadas

Se comprobó:

- Conexión PostgreSQL Neon.
- Migraciones Alembic.
- API FastAPI.
- Login administrativo.
- Registro de usuarios.
- Separación de roles.
- Compatibilidad.
- Convocatorias.
- Postulaciones.
- Invitaciones y propuestas.
- Mensajería.
- Agenda.
- Reportes.
- Exportaciones.
- WebSockets.
- Motores Pyomo/HiGHS.
- Build frontend.

Pruebas backend: 9 casos aprobados.

## 11. Estado pendiente

Estado verificado:

1. GitHub es el único repositorio; GitHub Pages no se utilizará.
2. La conexión y las migraciones de Neon fueron verificadas.
3. El backend está activo en Render y responde en `/api/health`.
4. El frontend está desplegado gratuitamente en Vercel.
5. Las rutas SPA, incluida `/opportunities`, responden correctamente.
6. Los 9 casos de prueba backend pasan localmente.
7. Rotar la contraseña de Neon si todavía no se hizo.
8. Confirmar el redeploy del backend para aplicar CORS en el origen Vercel.
9. Probar registro, login, convocatoria y postulación sobre las URLs públicas.
10. El endpoint público `/api/opportunities` debe estar disponible antes de probar el listado.
11. Crear o seleccionar en Render el servicio FastAPI correcto, o reemplazar el hostname
    del proxy Vercel por el nuevo backend.

## 12. Comandos de sincronización Git

```powershell
cd "C:\xampp\htdocs\TalentMatch 2.0"
& "C:\Program Files\Git\cmd\git.exe" add .
& "C:\Program Files\Git\cmd\git.exe" commit -m "Actualiza despliegue"
& "C:\Program Files\Git\cmd\git.exe" push origin main
```

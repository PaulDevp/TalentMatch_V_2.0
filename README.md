# TalentMatch 2.0

Plataforma web de conexión entre estudiantes universitarios y empresas.

## Ejecución local

1. Levanta la infraestructura:
   ```powershell
   docker compose up --build
   ```
2. Abre `http://localhost:5173`.
3. API disponible en `http://localhost:8000/api/health`.

Sin Docker, ejecuta el frontend con `npm run dev` dentro de `frontend` y el backend con:
```powershell
cd backend
python -m uvicorn app.main:app --reload
```

## Pruebas
```powershell
cd backend
python -m pytest -q
```

## Estado actual
- Identidad visual pública, navegación por roles y temas claro/oscuro.
- Registro e inicio de sesión con Argon2 y JWT.
- Rotación básica de refresh tokens almacenados.
- Convocatorias públicas, creación restringida a empresas verificadas y postulaciones restringidas por rol.
- Perfil estudiantil editable y datos persistidos en SQLite/MySQL.
- Invitaciones, propuestas, estados de postulación y retiro por el estudiante.
- Talent discovery limitado por carrera, universidad, promedio y ubicación.
- Mensajes protegidos por relación legítima y notificaciones persistidas.
- Agenda básica, reportes ciudadanos y resolución administrativa.
- Verificación empresarial auditada por el rol administrador.
- Resumen administrativo conectado a datos reales.
- Servicio Pyomo con HiGHS 1.16 operativo y asignaciones óptimas de recomendación sin persistencia automática.
- WebSocket autenticado para mensajería y entregas en tiempo real.
- Carga segura de PDF/JPG/PNG y descarga controlada por propietario o administrador.
- Exportaciones CSV y PDF de postulaciones y XLSX de reportes administrativos.
- Migraciones Alembic iniciales y perfiles empresariales editables.
- Recuperación de contraseña con tokens de servidor con vencimiento y uso único.
- Pruebas de permisos entre estudiante, empresa y administrador.
- Perfiles académicos con formación, experiencia, proyectos, certificaciones e idiomas.
- Conversaciones persistidas con mensajes no leídos y respuestas de agenda.
- Historial de estados de postulaciones.
- Auditoría administrativa, suspensión/reactivación y acciones de moderación.
- Limitación de solicitudes en autenticación y configuración administrativa persistida.
- Documentos protegidos y analítica empresarial con exportación CSV.
- Cálculo transparente de compatibilidad con criterios y resultados explicables.
- Auditoría básica de registro, inicio de sesión y creación/postulación.
- Docker Compose con MySQL 8, API y frontend.

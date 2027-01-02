# Guía Práctica de ANDROMEDA OS (Edición Clientes v2.1.4)

> **Tu centro de mando de IA autónoma, local y en la nube 24/7.**  
> Esta guía está escrita para que **cualquier persona** —desde quien instala la app por primera vez sin saber programar hasta equipos técnicos y agencias— saque el 100 % de provecho de **ANDROMEDA OS**, las **55 herramientas del Guía Maestro**, los **9 comandos Power Slash**, los laboratorios científicos y de ciberseguridad defensiva, la nube 24/7 en 1 clic y la app móvil por voz.

---

## Índice General

1. [Inicio Rápido & Onboarding Completo](#1-inicio-rápido--onboarding-completo)
2. [Guía Maestro Omni (55 Herramientas), Mascota Flotante e Idiomas](#2-guía-maestro-omni-55-herramientas-mascota-flotante-e-idiomas)
3. [Los 9 Comandos Power Slash (2–3 ejemplos por comando)](#3-los-9-comandos-power-slash)
4. [Orquestación Multi-Agente Avanzada](#4-orquestación-multi-agente-avanzada)
5. [Empresas Autónomas, Bots & Skills Hub](#5-empresas-autónomas-bots--skills-hub)
6. [Research & Investigation Lab (Ciencia e I+D Global)](#6-research--investigation-lab-ciencia-e-id-global)
7. [Cybersecurity & Hacking Lab + Heretic + Seguridad AppSec (SAST)](#7-cybersecurity--hacking-lab--heretic--seguridad-appsec-sast)
8. [Modelos IA, Navegador de Agentes & Conectores](#8-modelos-ia-navegador-de-agentes--conectores)
9. [Automatizaciones 24/7 & Control de Escritorio](#9-automatizaciones-247--control-de-escritorio)
10. [Estrategia, Contenido & Gateway Omnicanal](#10-estrategia-contenido--gateway-omnicanal)
11. [Suite Enterprise, Memoria & Settings](#11-suite-enterprise-memoria--settings)
12. [5 Flujos Maestros End-to-End, Tabla Índice de las 55 Herramientas y FAQ](#12-5-flujos-maestros-end-to-end-tabla-índice-de-las-55-herramientas-y-faq)

> [!TIP]
> **¿Cómo leer esta guía?** Cada función incluye **qué hace**, **dónde encontrarla en la app**, **pasos exactos** y **ejemplos reales listos para copiar y pegar** junto con el resultado esperado. Los precios en texto están expresados en dólares estadounidenses (USD).

---

## 1. Inicio Rápido & Onboarding Completo

### 1.1 ¿Qué es ANDROMEDA OS?

**ANDROMEDA OS** es un sistema operativo de agentes de inteligencia artificial diseñado para funcionar **tanto en tu computadora** (Windows, macOS o Linux) **como en la nube 24/7**, con control total desde tu teléfono móvil por voz.

En lugar de saltar entre 10 suscripciones sueltas (chatbots, scrapers, editores de código, programadores de tareas, generadores de video, bóvedas de contraseñas), ANDROMEDA OS reúne en una sola interfaz:

- **Guía Maestro Omni** con **55 herramientas** ejecutables en lenguaje natural o voz.
- **9 comandos Power Slash** (`/grill-me`, `/plan`, `/boost`, `/goal`, `/teamwork`, `/schedule`, `/learn`, `/compact`, `/swarm-scale`).
- **Ahorro de tokens con motor Rust (`lean-ctx`)** que comprime el contexto entre un **60 % y 95 %**.
- **Blood Browser** (~29 MB de RAM, sin Chromium pesado) para investigar y extraer datos de la web a máxima velocidad.
- **Modelos gratuitos y locales** (`FreeLLMAPI Auto-Free` de `0 MB`, **Ollama** local `$0`, y conexión a **vLLM 0.36.0** o modelos masivos MoE como `Ling-3.3-flash`).
- **Laboratorios especializados**: **Research & Investigation** (ciencia e I+D global multi-país) y **Cybersecurity & Hacking** (uso ético/defensivo autorizado + AppSec SAST).
- **Suite Enterprise lista para agencias**: Vault AES-256, Finanzas ROI & P&L, Knowledge Graph compartido, Audit Trail, Memoria Episódica FTS5 con exportador RL y sub-licencias multi-tenant.

```mermaid
flowchart LR
    U["Tú (Escritorio / Móvil PWA / Voz)"] --> G["Guía Maestro Omni + 9 Slash Commands"]
    G --> E["Motor Rust (lean-ctx) + Smart Router"]
    E --> M["Modelos IA (Free 0 MB / Ollama / vLLM / API)"]
    E --> T["55 Herramientas (Labs, Bots, Blood Browser, Video, Vault)"]
    T --> C["Local en tu PC o Cloud 24/7 (Auto-Sleep / Auto-Wake)"]
```

---

### 1.2 Comparativa de Planes

Consulta siempre el detalle vigente en **https://andromeda-os.com**.

| Característica | Community (Open Core) | Pro (Desktop + Sync) | Cloud Hosted 24/7 | Agency Multi-Tenant |
| :--- | :---: | :---: | :---: | :---: |
| **Precio mensual** | **\$0** | **\$29/mes** | **\$79/mes** | **\$199/mes** |
| **Precio pago anual** | **\$0** | **\$24/mes** | **\$65/mes** | **\$165/mes** |
| **Instaladores 3 SO (`.exe`, `.dmg`, `.AppImage`)** | Sí | Sí | Sí | Sí |
| **Motor Rust + `lean-ctx` (60–95 % ahorro)** | Sí | Sí | Sí | Sí |
| **Plugins & Skills (`/` y `@`)** | Sí | Sí | Sí | Sí |
| **Ollama local (`$0`) y BYOK (tus API keys)** | Sí | Sí | Sí | Sí |
| **Asientos de dispositivos incluidos** | **1** | **2** | **3** | **5** (+ **2** por cliente) |
| **Super Empresas autónomas** | 1 | Ilimitadas + auto-refresco | Ilimitadas + auto-refresco | Ilimitadas + multi-cliente |
| **Research Lab & Cyber Lab autorizado** | Básico | Completo | Completo | Completo |
| **Setup Auto HITL, Vault AES-256, AppSec, ROI** | — | Sí | Sí | Sí |
| **Instancia Cloud 24/7 aislada (Sandstorm Auto-Sleep/Wake)** | — | — | **1 incluida** | **3 incluidas** (extra **\$29/mes**) |
| **Gateway Omnicanal (WhatsApp, Telegram, Discord, Slack)** | — | — | Sí | Sí |
| **App Móvil PWA HTTPS + Voz + QR** | Local/LAN | Local/LAN | Cloud 24/7 | Cloud 24/7 |
| **Sub-licencias aisladas (`ANDR-CLIENT-...`)** | — | — | — | **Hasta 25 clientes** |
| **White-Label, Audit Trail exportable, RBAC y KG compartido** | — | — | — | Sí |
| **Andromeda Hub Marketplace (Rev-Share)** | Descarga | Descarga/Uso | Descarga/Uso | **80/20** |

> [!NOTE]
> Las licencias **`PRO`**, **`CLOUD`** y **`AGENCY`** controlan el número máximo de dispositivos activos desde tu **Portal de Cliente**. Si compras una computadora nueva, solo revoca el equipo antiguo en `/portal` y libera el asiento al instante.

---

### 1.3 Cómo comprar en `https://andromeda-os.com`

1. Entra a **https://andromeda-os.com**.
2. Si quieres cambiar el idioma de la web, usa el selector **ES / EN** en la esquina superior derecha.
3. En la sección de planes, elige **Mensual** o **Anual** (ahorro inmediato en `PRO`, `CLOUD` y `AGENCY`).
4. Pulsa el botón del plan que prefieras: **Obtener Licencia Pro**, **Lanzar Cloud 24/7** o **Plan Agency** (para `COMMUNITY $0`, pulsa **Descargar Gratis** y ve directo a `/download`).
5. Ingresa tu **correo electrónico** (es fundamental que sea real: allí recibirás tu licencia y el enlace seguro al portal) y completa el pago seguro con Stripe Checkout.
6. Al finalizar, serás redirigido automáticamente a `https://andromeda-os.com/portal?stripe=success...`, donde tu licencia queda aprovisionada de forma idempotente en segundos.

---

### 1.4 Qué recibes por correo y cómo usar el Portal (`/portal`)

Al confirmar tu compra recibes **dos correos clave** (revisa Spam o Promociones si no aparecen en 2 minutos):

- **Correo de bienvenida con tu clave criptográfica**, con formato:
  ```text
  ANDR-PLAN-TUEMPRESA-FIRMA10HEX
  ```
  Ejemplos ilustrativos de formato (no son claves reales): `ANDR-PRO-ACME-A1B2C3D4E5`, `ANDR-CLOUD-ACME-F6E5D4C3B2`, `ANDR-AGENCY-ACME-1234567890` o sub-licencias `ANDR-CLIENT-CLIENTE1-0987654321`.
- **Enlace mágico de acceso directo (Portal Magic Link)** a **https://andromeda-os.com/portal**. No necesitas recordar contraseñas.

#### ¿Qué puedes hacer dentro de `https://andromeda-os.com/portal`?

1. **Ver tu plan y estado** (`active`), fecha y enlaces directos de descarga.
2. **Solicitar un nuevo Magic Link** si cerraste sesión: escribe tu correo de compra y recibirás un enlace fresco al instante.
3. **Gestionar asientos de dispositivos**: revisa cuántos equipos tienes activos (por ejemplo `1 / 2 asientos usados` en `PRO`) y revoca un equipo viejo para liberar un asiento.
4. **Administrar tu instancia Cloud 24/7** (planes `CLOUD` y `AGENCY`): ver estado (`online` / `sleeping`), reiniciar en 1 clic y consultar backups.
5. **Emitir sub-licencias para clientes** (solo plan `AGENCY`): crea hasta **25 claves aisladas** `ANDR-CLIENT-...`, cada una con hasta **2 asientos**, y suspéndelas o reactívalas cuando quieras.

---

### 1.5 Instalación en Windows (`.exe`), macOS (`.dmg`) y Linux (`.AppImage`)

Puedes descargar siempre la última versión estable (`v2.1.4`) en **https://andromeda-os.com/download**.

#### A. Windows (`.exe` — `ANDROMEDA-OS-Setup-2.1.4.exe`)

1. Ve a **https://andromeda-os.com/download** y descarga **ANDROMEDA OS Setup (`.exe`)**.
2. Haz doble clic en `ANDROMEDA-OS-Setup-2.1.4.exe`.
3. **Nota amigable sobre Windows SmartScreen**: si ves una ventana azul que dice *"Windows protegió su PC — Editor desconocido"*, es completamente normal en instaladores independientes recién publicados mientras Windows acumula reputación de descargas.
   - Haz clic en **Más información**.
   - Haz clic en **Ejecutar de todas formas**.
4. Sigue el asistente de instalación y abre **ANDROMEDA OS** desde el escritorio o menú Inicio.
5. **Verificación rápida**: al abrir la app verás la barra superior con `ANDROMEDA OS` · `Rust + lean-ctx + Blood Browser`, el selector de idioma (`ES/EN/PT/FR/DE/ZH/JA`) y el botón `Móvil QR`.

#### B. macOS (`.dmg` — `ANDROMEDA-OS-2.1.4.dmg`)

1. Descarga **ANDROMEDA OS (`.dmg`)** desde **https://andromeda-os.com/download**.
2. Abre el archivo `.dmg` y arrastra el ícono **ANDROMEDA OS** a tu carpeta **Aplicaciones**.
3. Si macOS Gatekeeper bloquea la primera apertura (por ser una app descargada fuera de App Store):
   - Haz clic derecho en **ANDROMEDA OS** dentro de **Aplicaciones** → **Abrir** → confirma **Abrir**.
   - O ve a **Ajustes del Sistema → Privacidad y seguridad** → **Abrir de todos modos**.
4. En equipos con Apple Silicon o Intel, si deseas quitar el atributo de cuarentena manualmente desde Terminal:
   ```bash
   xattr -dr com.apple.quarantine "/Applications/ANDROMEDA OS.app"
   ```

#### C. Linux (`.AppImage` — `ANDROMEDA-OS-2.1.4.AppImage`)

1. Descarga **ANDROMEDA OS (`.AppImage`)** desde **https://andromeda-os.com/download**.
2. Dale permiso de ejecución y ábrelo desde tu terminal (o clic derecho → *Propiedades* → *Permitir ejecutar como programa*):
   ```bash
   chmod +x ANDROMEDA-OS-2.1.4.AppImage
   ./ANDROMEDA-OS-2.1.4.AppImage
   ```
3. Si tu distribución (por ejemplo Ubuntu 24.04) pide `libfuse2`, instálalo con `sudo apt install -y libfuse2t64` (o usa `--appimage-extract-and-run`).

---

### 1.6 Activación de Licencia y Control de Asientos

1. Abre **ANDROMEDA OS**.
2. Abre el panel de herramientas de Andromeda y ve a la pestaña **Enterprise & Plan** → sub-pestaña **🔑 Mi Plan / Licencia**.
3. Pega tu clave exacta con formato `ANDR-PLAN-TENANT-FIRMA` (sin espacios al inicio ni al final).
4. Pulsa **Activar Licencia**.
5. El sistema valida la firma criptográfica HMAC, vincula el identificador único de tu dispositivo y te muestra el plan activo y los asientos consumidos (por ejemplo `1/2` en `PRO`, `1/3` en `CLOUD`, `1/5` en `AGENCY`).

**Si alcanzas el límite de asientos (`seatLimitReached`):**
- Entra a **https://andromeda-os.com/portal**, busca tu equipo antiguo en la lista de dispositivos y revócalo.
- Vuelve a tu nueva computadora y pulsa **Activar Licencia** otra vez.

---

### 1.7 Cloud 24/7 en 1 Clic (Sandstorm Auto-Sleep / Auto-Wake)

El plan **Cloud Hosted 24/7 (`$79/mes`)** y **Agency (`$199/mes`)** te permiten ejecutar ANDROMEDA OS **las 24 horas aunque tu laptop esté apagada**, sin configurar servidores, Docker ni SSH.

**¿Cómo funciona el ahorro inteligente Sandstorm Auto-Sleep / Auto-Wake?**
- Cada instancia de cliente corre aislada (con límite de memoria `1536M` en nodos compartidos systemd/cgroups o `4096M` en servidor dedicado `cx22` de 2 vCPU, con puerto asignado automáticamente).
- Cuando tu instancia no recibe tráfico durante el periodo de inactividad (por defecto **30 minutos**), **Sandstorm Auto-Sleep** la suspende liberando RAM y preservando intactos tus archivos, memoria, bots y tareas.
- Al llegar una nueva petición (desde tu app de escritorio, tu móvil PWA o un mensaje de Telegram/WhatsApp), **Auto-Wake** la despierta bajo demanda y retoma al instante.

**Pasos exactos para conectar tu escritorio a Cloud 24/7:**
1. En la app de escritorio, abre **Enterprise & Plan** → **🔑 Mi Plan / Licencia** (o **Migrar / Cron / Remoto**), donde aparece la tarjeta **Modo Cloud 24/7 (1-Clic, sin VPS ni SSH)**.
2. Pega tu clave `ANDR-CLOUD-...` o `ANDR-AGENCY-...`.
3. Pulsa el botón de conexión Cloud. Tu escritorio se enlaza con tu backend HTTPS 24/7.
4. Para regresar a ejecutar todo de forma 100 % local en tu PC cuando quieras, pulsa **Volver a Local**.

> [!NOTE]
> El entorno local de tu PC y tu nodo Cloud 24/7 pueden alternarse en 1 clic sin perder licencias. Además, desde **https://andromeda-os.com/portal** puedes ver el estado (`running` / `sleeping`), forzar un reinicio o revisar tus copias de seguridad.

---

### 1.8 App Móvil PWA + Voz (`https://app.andromeda-os.com/mobile`)

Controla tus agentes, bots y laboratorios desde el celular con **voz en vivo** (`faster-whisper` para transcripción STT + `edge-tts` neural gratuito `$0` en español, inglés y más idiomas) y respuestas en streaming SSE.

**Pasos exactos para vincular tu teléfono:**
1. En la barra superior de ANDROMEDA OS, haz clic en el botón **Móvil QR** (también disponible en la tarjeta **App Móvil PWA (iOS & Android)**).
2. Verás el **código QR** y la URL de acceso (**https://app.andromeda-os.com/mobile** para Cloud, o tu URL segura LAN/Tailscale en modo local). Pulsa **Actualizar enlace móvil** si cambiaste de red.
3. Escanea el QR con la cámara de tu teléfono o abre el enlace directamente en **Safari (iOS)** o **Chrome (Android)**.
4. **Instalar en pantalla de inicio**:
   - **iOS (iPhone / iPad)**: en Safari, toca el botón **Compartir** (cuadro con flecha hacia arriba) → **Agregar a pantalla de inicio** → **Agregar**.
   - **Android**: en Chrome, toca el menú **⋮** → **Instalar aplicación** o **Agregar a pantalla de inicio**.
5. **Probar comandos de voz**: toca el ícono del micrófono, dicta una instrucción (por ejemplo: *"Muéstrame el resumen financiero de hoy y el estado de mis tareas cron"*) y escucha la respuesta con voz neural gratuita (`Salomé`, `Gonzalo`, `Dalia`, `Álvaro`, `Andrew`, `Aria`, etc.).

**Ejemplos rápidos de uso móvil:**
- *"¿Cuál es el estado de mi enjambre y qué tareas programadas corren hoy?"* → Ejecuta consulta y te lee el resumen.
- *"Busca 3 repositorios públicos de OWASP en GitHub y guarda el hallazgo en mi memoria."* → Invoca `cyber_search_repos` + memoria desde tu bolsillo.
- *"Cambia el idioma del sistema a inglés."* → Invoca `set_language` (`en`).

---

## 2. Guía Maestro Omni (55 Herramientas), Mascota Flotante e Idiomas

### 2.1 ¿Qué es el Guía Maestro Omni?

La pestaña **Guía Maestro** es el cerebro orquestador conversacional de ANDROMEDA OS. En vez de recordar qué pestaña abre cada función, le describes tu objetivo **en español natural (o por voz)** y el Guía Maestro selecciona, encadena y ejecuta automáticamente las herramientas adecuadas de entre las **55 herramientas integradas** en 8 categorías:

- **Navegación & Ciencia** (5 herramientas)
- **Ciberseguridad & AppSec** (5 herramientas)
- **Empresas & Bots** (5 herramientas)
- **Modelos & MCP** (4 herramientas)
- **Automatización** (11 herramientas)
- **Estrategia & Contenido** (6 herramientas)
- **Enterprise & Memoria** (10 herramientas)
- **Power Workflows** (5 herramientas)

**Dónde encontrarlo:** Primera pestaña del panel ANDROMEDA OS (**Guía Maestro**).

**Pasos exactos:**
1. Abre **Guía Maestro**.
2. Escribe tu solicitud (o usa el micrófono de voz) en lenguaje natural.
3. Revisa el plan de pasos propuesto por el asistente.
4. Ejecuta **un paso a la vez** (`Ejecutar paso`) o **todo el flujo en cadena** (`Ejecutar todo`).
5. Si quieres empezar una misión nueva limpia, usa el botón de reinicio de conversación.

---

### 2.2 Barra de Idiomas Global en 1 Clic (`ES / EN / PT / FR / DE / ZH / JA`)

**Qué hace:** Cambia el idioma **de toda la interfaz y del backend** (respuestas, prompts, laboratorios, skills generadas, reportes y traducciones automáticas) en un solo clic.  
**Dónde encontrarlo:** Esquina superior derecha de la barra **`ANDROMEDA OS`** (`Global Language` / `Change full harness language`).  
**Idiomas soportados:** Español (`es`), English (`en`), Português (`pt`), Français (`fr`), Deutsch (`de`), 中文 (`zh`), 日本語 (`ja`).

También puedes cambiarlo pidiéndolo en el chat (usa la herramienta `set_language`):
```text
Cambia el idioma global de todo el sistema a japonés (ja).
```

---

### 2.3 Mascota Flotante (`Andromeda Virtual Assistant`)

**Qué hace:** Es un compañero flotante siempre visible sobre tus ventanas que te permite lanzar consultas rápidas, recibir avisos de tareas en segundo plano o abrir el Guía Maestro sin cambiar de pantalla.  
**Dónde encontrarlo:** Esquina inferior de la interfaz de ANDROMEDA OS (`Andromeda Virtual Assistant`).  
**Controles:**
- **Clic en la burbuja:** despliega el cuadro de consulta rápida.
- **Minimize:** recoge la burbuja para despejar la pantalla mientras trabajas.
- **Close:** oculta la mascota temporalmente (puedes reactivarla desde la barra o Settings).

---

### 2.4 Tres Ejemplos Reales Encadenados en Guía Maestro

#### Ejemplo 1 — De investigación de mercado a presentación ejecutiva y alerta por Telegram
```text
Investiga las tendencias 2026 de clínicas dentales con agendamiento por IA en español e inglés, convoca un debate del consejo de monetización sobre una oferta de $499/mes, genera una presentación ejecutiva de Andromeda Slides y envía el resumen ejecutivo por Telegram.
```
**Qué encadena y qué esperar:**
1. `web_research` → Recopila fuentes multilingües con Blood Browser y limpia archivos temporales.
2. `council_debate` (preset `monetizacion`) → 3 expertos definen pricing, entrega y objeciones financieras.
3. `generate_slides` → Crea un deck HTML navegable listo para proyectar o enviar a un cliente.
4. `gateway_send` → Despacha el resumen a tu canal de Telegram configurado.

#### Ejemplo 2 — Auditoría técnica completa de un proyecto y registro de seguridad
```text
Audita este snippet de API buscando vulnerabilidades OWASP Top 10, guarda la política de corrección como lección en el Shared Knowledge Graph, registra el evento en el Audit Trail y programa un cron diario a las 09:00 para revisar la salud del sistema.
```
**Qué encadena y qué esperar:**
1. `security_audit` → Reporta hallazgos (SQLi, XSS, secretos hardcodeados, IDOR) con severidad y parche recomendado.
2. `kg_add` → Publica la lección para que todos los agentes del equipo la consulten en el futuro.
3. `audit_log` → Deja traza inmutable de la revisión.
4. `cron_schedule` → Crea la tarea recurrente 24/7.

#### Ejemplo 3 — Estudio científico global convertido en video educativo
```text
Inicia un Research Lab de baterías de estado sólido sodio-ion consultando arXiv y OpenAlex, guarda los hallazgos clave en mi memoria RAG local, crea un paquete viral de YouTube con guion y miniatura y renderiza un video MP4 corto con voz neural gratuita.
```
**Qué encadena y qué esperar:**
1. `research_lab_start` → Genera equipo científico + matriz de papers reales con DOI/arXiv.
2. `rag_memory` → Indexa los resultados para futuras preguntas con citas.
3. `video_youtube_script` → Entrega títulos con alto CTR, guion estructurado y prompt de miniatura.
4. `video_render_mp4` → Produce un archivo `.mp4` real con voz neural `edge-tts` (`$0`) y FFmpeg.

---

## 3. Los 9 Comandos Power Slash

**Dónde encontrarlos:** En la barra **`Power Slash Commands`** justo encima o dentro del chat (`AndromedaSlashBar`), o escribiéndolos directamente al inicio de tu mensaje en **Guía Maestro**.

| Comando | Etiqueta | Herramienta / Motor | Ideal para |
| :--- | :--- | :--- | :--- |
| `/grill-me` | Entrevistarme | `slash_grill_me` | Alinear requisitos antes de construir |
| `/plan` | Plan Editable | `slash_plan` | Diseñar pasos revisables antes de ejecutar |
| `/boost` | Solve-Verify-Fix | `slash_boost` | Resolver, verificar con adversario y corregir |
| `/goal` | Misión Autónoma | `slash_goal` | Objetivos persistentes de largo aliento (SQLite WAL) |
| `/teamwork` | Equipo Swarm | `org_create` / `org_run_project` | Repartir trabajo entre especialistas en paralelo |
| `/schedule` | Programar Cron | `cron_schedule` | Automatizaciones recurrentes 24/7 |
| `/learn` | Aprender Skill | `learn_skills` | Convertir lecciones o reglas en `SKILL.md` |
| `/compact` | Compactar | `episodic_memory_export` | Resumir sesión a Memoria Episódica FTS5 |
| `/swarm-scale` | Enjambre 6 Etapas | `massive_swarm_scale` | Orquestación masiva sin trabajo duplicado |

---

### 3.1 `/grill-me` — Entrevistarme antes de construir

- **Qué hace:** Antes de adivinar y construir algo equivocado, te hace **4 preguntas clave** para despejar ambigüedades técnicas o de negocio. Cuando respondes, sintetiza un **brief arquitectónico** claro.
- **Dónde encontrarlo:** Botón **`/grill-me`** en `Power Slash Commands` o escribiéndolo en **Guía Maestro**.
- **Pasos exactos:** (1) Escribe `/grill-me <tu idea>`. (2) Responde las 4 preguntas numeradas. (3) Recibe el brief listo para pasar a `/plan` o `/boost`.

**Ejemplos reales:**
1. **SaaS B2B de logística:**
   ```text
   /grill-me crear SaaS B2B de logística en LATAM
   ```
   *Resultado esperado:* 4 preguntas concretas sobre tipo de flota/clientes, integraciones (ERP/WhatsApp/GPS), modelo de cobro y cumplimiento fiscal, listas para responder y sintetizar el brief.
2. **Automatización clínica:**
   ```text
   /grill-me diseñar asistente de reservas por WhatsApp para clínica odontológica con 3 sedes
   ```
   *Resultado esperado:* 4 preguntas sobre sistema de agenda actual, manejo de cancelaciones/señas, consentimiento de datos y horarios de atención humana.
3. **E-commerce internacional:**
   ```text
   /grill-me lanzar tienda de suplementos DTC vendiendo en México, Colombia y EE. UU.
   ```
   *Resultado esperado:* 4 preguntas sobre pasarelas de pago, logística/aduanas, cumplimiento sanitario (FDA/COFEPRIS/INVIMA) y canales de adquisición.

---

### 3.2 `/plan` — Plan Editable pendiente de aprobación

- **Qué hace:** Diseña un **plan paso a paso estructurado** que queda pendiente de tu aprobación **antes** de tocar archivos, ejecutar comandos o gastar recursos.
- **Dónde encontrarlo:** Botón **`/plan`** en `Power Slash Commands` o en **Guía Maestro**.
- **Pasos exactos:** (1) Escribe `/plan <objetivo>`. (2) Revisa fases, entregables, riesgos y criterios de éxito. (3) Edita cualquier paso que quieras ajustar. (4) Aprueba para pasar a ejecución.

**Ejemplos reales:**
1. **Ventas automatizadas Shopify:**
   ```text
   /plan automatizar ventas de mi tienda Shopify con recuperación de carrito y seguimiento post-compra
   ```
   *Resultado esperado:* Plan en fases (auditoría de catálogo, webhooks, secuencias WhatsApp/email, métricas de conversión y pruebas sin riesgo).
2. **Migración de servidor:**
   ```text
   /plan migrar una API Node.js con PostgreSQL a un VPS hardened con SSL y backups diarios automáticos
   ```
   *Resultado esperado:* Checklist secuencial con backups previos, configuración de firewall, migración en ventana de bajo tráfico y plan de rollback.
3. **Lanzamiento educativo:**
   ```text
   /plan crear y lanzar un curso online de IA aplicada en 14 días con embudo orgánico
   ```
   *Resultado esperado:* Plan diario por entregables (currículo, página de captura, 5 videos cortos, secuencia de correo y día de apertura).

---

### 3.3 `/boost` — Ciclo Solve → Verify → Fix

- **Qué hace:** Ejecuta un ciclo riguroso **Resolver → Verificar independientemente (con crítico adversarial) → Corregir**, entregando una **puntuación de calidad (score)** y los defectos detectados/subsanados.
- **Dónde encontrarlo:** Botón **`/boost`** en `Power Slash Commands` o en **Guía Maestro**.
- **Pasos exactos:** (1) Escribe `/boost <problema complejo>`. (2) Espera la primera solución. (3) Revisa las críticas del verificador adversarial y la corrección final con score.

**Ejemplos reales:**
1. **Arquitectura de seguridad multi-tenant:**
   ```text
   /boost diseñar arquitectura zero-trust multi-tenant con SQLite WAL y aislamiento por cliente
   ```
   *Resultado esperado:* Propuesta inicial, auditoría adversarial (puntos de fuga de datos, contención de escritura WAL, validación de cabeceras) y arquitectura corregida con score final.
2. **Estrategia de precios sin fuga de margen:**
   ```text
   /boost estructurar pricing escalonado para agencia de IA considerando costos de LLM, soporte y churn
   ```
   *Resultado esperado:* Tabla de márgenes unitarios, detección de planes no rentables bajo uso intensivo y ajuste con límites claros.
3. **Resiliencia de pagos con webhooks:**
   ```text
   /boost diseñar flujo idempotente de Stripe webhooks que soporte reintentos, duplicados y reembolsos parciales
   ```
   *Resultado esperado:* Diseño con tabla de eventos procesados, verificación HMAC, manejo de carreras concurrentes y verificación de bordes.

---

### 3.4 `/goal` — Misión Autónoma Persistente

- **Qué hace:** Crea un **objetivo de largo aliento** almacenado de forma persistente en **SQLite WAL** (sobrevive reinicios de la app o suspensiones Cloud Auto-Sleep). Puedes avanzar paso a paso, consultar el estado o eliminarlo al terminar.
- **Dónde encontrarlo:** Botón **`/goal`** en `Power Slash Commands` o en **Guía Maestro**.
- **Pasos exactos:** (1) Crea la misión con `/goal <objetivo>`. (2) Avanza iteraciones pidiendo *"avanza un paso en mi goal"*. (3) Consulta progreso y resultados acumulados. (4) Cierra o elimina la misión completada.

**Ejemplos reales:**
1. **Adquisición B2B:**
   ```text
   /goal investigar 5 estrategias de adquisición B2B en SaaS y crear un playbook ejecutable
   ```
   *Resultado esperado:* Registro persistente en SQLite WAL con hitos secuenciales que el sistema va completando uno por uno.
2. **Monitoreo competitivo semanal:**
   ```text
   /goal analizar semanalmente precios y nuevas funciones de 4 competidores y proponer diferenciadores
   ```
   *Resultado esperado:* Misión viva ideal para Cloud 24/7 con checklist de competidores y comparativa acumulativa.
3. **Preparación de cumplimiento:**
   ```text
   /goal construir documentación de políticas de privacidad, términos y matriz de riesgos para lanzamiento en Europa y LATAM
   ```
   *Resultado esperado:* Misión dividida en entregables verificables hasta completar el dossier legal-técnico.

---

### 3.5 `/teamwork` — Equipo Especialista en Paralelo (Org & Swarm)

- **Qué hace:** Lanza **varios roles especialistas trabajando en paralelo** sobre un mismo proyecto mediante el motor **Org & Swarm**, consolidando sus reportes en una entrega unificada.
- **Dónde encontrarlo:** Botón **`/teamwork`** en `Power Slash Commands` o en **Guía Maestro**.
- **Pasos exactos:** (1) Escribe `/teamwork <proyecto>`. (2) El sistema asigna roles (ej. Estratega, Arquitecto, Marketing, QA). (3) Recibe el trabajo paralelo y el resumen consolidado.

**Ejemplos reales:**
1. **Lanzamiento de app móvil:**
   ```text
   /teamwork diseñar lanzamiento de app móvil con IA incluyendo producto, copy, pricing y QA
   ```
   *Resultado esperado:* Plan multi-disciplinario con aportes diferenciados de cada rol y síntesis final coordinada.
2. **Rebranding de negocio local:**
   ```text
   /teamwork renovar marca, embudo web y scripts de WhatsApp para clínica estética de alto valor
   ```
   *Resultado esperado:* Mensajes clave, arquitectura de landing, guiones de cierre y checklist de confianza clínica.
3. **Sprint de producto SaaS:**
   ```text
   /teamwork auditar módulo de facturación, proponer tests de regresión y redactar guía para usuarios
   ```
   *Resultado esperado:* Reportes paralelos de ingeniería, QA y documentación consolidados.

---

### 3.6 `/schedule` — Programar Tarea Automática 24/7 (Cron)

- **Qué hace:** Crea una **tarea recurrente automática** (por intervalo de minutos/horas o diaria) que se ejecuta 24/7 sin que tengas que recordarla.
- **Dónde encontrarlo:** Botón **`/schedule`** en `Power Slash Commands`, en **Guía Maestro**, o gestionada visualmente en la pestaña **Migrar / Cron / Remoto**.
- **Pasos exactos:** (1) Escribe `/schedule <frecuencia> <tarea>`. (2) Confirma que quedó listada en tus tareas programadas. (3) Puedes probarla inmediatamente con *Ejecutar ahora* o eliminarla cuando no la necesites.

**Ejemplos reales:**
1. **Salud del sistema cada hora:**
   ```text
   /schedule cada 60 min revisar métricas y salud del sistema
   ```
   *Resultado esperado:* Job Cron creado en estado activo con próxima hora de ejecución visible.
2. **Briefing ejecutivo matutino:**
   ```text
   /schedule diario 08:30 resumir novedades de IA y enviar briefing por Telegram
   ```
   *Resultado esperado:* Tarea diaria que genera el resumen y lo despacha por el gateway configurado.
3. **Revisión de finanzas semanal:**
   ```text
   /schedule cada 168 horas generar resumen financiero ROI y P&L de la semana
   ```
   *Resultado esperado:* Job semanal que consolida ingresos, costos y margen neto.

---

### 3.7 `/learn` — Convertir Lecciones en `SKILL.md` Permanente

- **Qué hace:** Captura una corrección, regla de negocio, procedimiento interno o URL y la guarda como una **`SKILL.md` reutilizable permanente** para que los agentes nunca vuelvan a cometer el mismo error.
- **Dónde encontrarlo:** Botón **`/learn`** en `Power Slash Commands`, en **Guía Maestro** o en la pestaña **Aprendizaje Skills**.
- **Pasos exactos:** (1) Escribe `/learn <regla o lección>`. (2) Verifica que la skill quedó guardada en tu biblioteca local. (3) Reutilízala o inyéctala en tus bots y proyectos futuros.

**Ejemplos reales:**
1. **Regla de seguridad en webhooks:**
   ```text
   /learn siempre validar entradas HMAC antes de procesar webhooks de Stripe o GitHub
   ```
   *Resultado esperado:* Archivo `SKILL.md` generado con título, disparadores, pasos obligatorios y antipatrones a evitar.
2. **Estándar de tono de marca:**
   ```text
   /learn responder siempre a clientes en español neutro, máximo 4 líneas, sin tecnicismos y terminando con una sola pregunta clara
   ```
   *Resultado esperado:* Skill de estilo lista para inyectar en bots de ventas y soporte.
3. **Checklist de despliegue:**
   ```text
   /learn antes de publicar cualquier actualización correr backup SQLite, validar tests y verificar endpoint /health
   ```
   *Resultado esperado:* Skill operativa reutilizable antes de cada release.

---

### 3.8 `/compact` — Compactar Contexto a Memoria Episódica

- **Qué hace:** Resume y comprime el historial de tu sesión actual dentro de la **Memoria Episódica FTS5**, liberando ventana de contexto y ahorrando tokens sin perder decisiones ni aprendizajes clave.
- **Dónde encontrarlo:** Botón **`/compact`** en `Power Slash Commands` o escribiéndolo en **Guía Maestro**.
- **Pasos exactos:** (1) Cuando una conversación sea larga, escribe `/compact`. (2) El sistema destila decisiones, pendientes y lecciones en un episodio buscable por palabras clave (FTS5). (3) Sigue trabajando con una sesión ligera y rápida.

**Ejemplos reales:**
1. **Compactado estándar en sesión larga:**
   ```text
   /compact
   ```
   *Resultado esperado:* Resumen estructurado guardado en Memoria Episódica con ID verificable y confirmación de compresión.
2. **Compactado después de un cierre de proyecto:**
   ```text
   /compact guardar decisiones finales de pricing y migración de base de datos
   ```
   *Resultado esperado:* Episodio etiquetado listo para recuperar semanas después desde **RAG & Router** → **Memoria Episódica & Exportador RL**.
3. **Compactado previo a exportar datos de entrenamiento:**
   *Flujo:* tras varias sesiones compactadas, abre `Memoria Episódica` y exporta tus mejores trayectorias en `Atropos RL (.jsonl)`, `ShareGPT (.jsonl)` u `OpenAI FT (.jsonl)`.

---

### 3.9 `/swarm-scale` — Enjambre Masivo de 6 Etapas

- **Qué hace:** Lanza el harness masivo de **6 etapas** con **5 tablas SQL**, **cola de tareas atómica**, **work stealing** (si un agente se atrasa o expira su *lease*, otro toma el relevo automáticamente), **Git Worktrees aislados** opcionales, verificación combinada y **Grader** de calidad — **cero trabajo duplicado**.
- **Dónde encontrarlo:** Botón **`/swarm-scale`** en `Power Slash Commands`, en **Guía Maestro**, o en la tarjeta **Massive Swarm · 6 Etapas (0 trabajo duplicado)** dentro de **Org & Swarm**.
- **Pasos exactos:** (1) Define `crews` (1–60) y `helpers` por crew (1–16) más tu objetivo. (2) Opcionalmente indica ruta de repositorio Git y comando verificador. (3) Supervisa el avance en vivo (etapas, claims, leases, resultado del grader). (4) Detén o elimina la corrida al concluir.

**Ejemplos reales:**
1. **Arquitectura y pruebas de billing SaaS:**
   ```text
   /swarm-scale crews=2 helpers=2 diseñar arquitectura y tests de billing SaaS
   ```
   *Resultado esperado:* Corrida registrada con 2 crews × 2 helpers, cola atómica en SQL, tareas asignadas sin colisiones y reporte final calificado por el Grader.
2. **Auditoría masiva de documentación y seguridad:**
   ```text
   /swarm-scale crews=3 helpers=2 auditar API REST, detectar endpoints sin autenticación y redactar checklist de mitigación
   ```
   *Resultado esperado:* Trabajo dividido por bloques funcionales, consolidado en el verificador final con 0 duplicados.
3. **Refactorización en inglés con worktrees reales:**
   ```text
   /swarm-scale crews=2 helpers=2 design modular Python CLI with unit tests and README
   ```
   *Resultado esperado:* Aislamiento paralelo por rama/worktree (si proporcionas ruta Git), ejecución de pruebas (`unittest`) y puntuación final.

---
## 4. Orquestación Multi-Agente Avanzada

Cuando un solo agente no basta —ya sea porque necesitas construir varios módulos a la vez, probar ideas en ramas Git separadas o iterar hasta mejorar una métrica real—, ANDROMEDA OS te ofrece **4 motores profesionales de orquestación**.

---

### 4.1 Enjambre Masivo de 6 Etapas (`massive_swarm_scale`)

- **Qué hace:** Coordina equipos grandes de agentes con **garantía de cero trabajo duplicado**:
  1. **Etapa 1 — Planificación y descomposición** en **5 tablas SQL**.
  2. **Etapa 2 — Cola atómica con *lease*** (ningún par de agentes puede tomar la misma tarea a la vez).
  3. **Etapa 3 — Ejecución paralela por Crews & Helpers** (hasta `1–60` crews y `1–16` helpers por crew).
  4. **Etapa 4 — Work stealing automático** (si un *lease* expira por bloqueo o lentitud, otro helper reclama la tarea).
  5. **Etapa 5 — Git Worktrees opcionales + verificación combinada** (puedes indicar un comando de test como `python -m unittest`).
  6. **Etapa 6 — Grader independiente** que evalúa la entrega final.
- **Dónde encontrarlo:** Pestaña **Org & Swarm** → tarjeta **Massive Swarm · 6 Etapas (0 trabajo duplicado)**, o mediante `/swarm-scale` / herramienta `massive_swarm_scale`.
- **Pasos exactos:**
  1. Abre **Org & Swarm** y ubica **Massive Swarm · 6 Etapas (0 trabajo duplicado)**.
  2. Configura **Modelo Líder**, **Modelo Helper** (`auto` o el modelo que prefieras), **Crews (1–60)** y **Helpers / Crew (1–16)**.
  3. (Opcional) Escribe la **ruta de un repositorio Git** para aislar cada helper en su propio Git Worktree.
  4. (Opcional) Escribe un **comando verificador** (por ejemplo `python -m unittest discover -s tests` o `pytest -q`).
  5. Describe la misión y lánzala. Usa **Actualizar** para ver progreso o **Stop** para detener.

**Ejemplos reales:**
1. **Refactorización de módulo de pagos con tests automáticos:**
   - *Campos:* `Crews: 2`, `Helpers / Crew: 2`, *Verificador:* `python -m unittest`, *Objetivo:*
   ```text
   Modularizar el flujo de suscripciones en pagos, webhooks e invoices con pruebas unitarias de idempotencia y documentación.
   ```
   *Resultado esperado:* Tareas atómicas repartidas entre helpers, rama aislada por helper, tests verificados y veredicto del Grader.
2. **Investigación y benchmark de 6 competidores sin traslapes:**
   - *Campos:* `Crews: 3`, `Helpers / Crew: 2`, *Objetivo:*
   ```text
   Analizar precios, límites, canales de soporte y debilidades de 6 herramientas SaaS de automatización CRM y consolidar matriz comparativa.
   ```
   *Resultado esperado:* Cada competidor procesado una sola vez y un dossier comparativo unificado.
3. **Lanzamiento desde Guía Maestro:**
   ```text
   Lanza massive_swarm_scale con crews=2 y helpers=2 para diseñar un plan de migración de base de datos sin downtime y su checklist de rollback.
   ```
   *Resultado esperado:* ID de corrida creada, estado consultable y posibilidad de requeue/stop/delete.

---

### 4.2 Org & Swarm (`org_create` y `org_run_project`)

- **Qué hace:** Organiza tus agentes como un **organigrama empresarial real** (grupos con CEO, Devs, Marketing, QA, Finanzas) y ejecuta proyectos multi-agente en paralelo con **cola persistente SQLite**.
- **Dónde encontrarlo:** Pestaña **Org & Swarm** (o mediante `/teamwork` y herramientas `org_create` / `org_run_project`).
- **Pasos exactos:**
  1. Abre **Org & Swarm**.
  2. Crea un grupo (o usa uno existente) definiendo nombre, misión y lista de roles especialistas.
  3. Escribe el objetivo del proyecto.
  4. (Opcional) Activa la opción de **Git Worktrees** si los agentes van a modificar código en un repositorio real.
  5. Ejecuta el proyecto y revisa el estado de la cola y la síntesis final del líder/CEO.

**Ejemplos reales:**
1. **Crear un equipo de agencia digital (`org_create`):**
   ```text
   Usa org_create para crear el grupo "Agencia Growth LATAM" con roles: Estratega de Oferta, Copywriter Direct-Response, Especialista en Embudos y Auditor QA.
   ```
   *Resultado esperado:* Grupo persistente listo para reutilizar en múltiples clientes.
2. **Ejecutar proyecto de lanzamiento (`org_run_project`):**
   ```text
   Ejecuta en Org & Swarm con el grupo "Agencia Growth LATAM" el proyecto: lanzar campaña de captación de 20 clínicas dentales con presupuesto de $1,500/mes.
   ```
   *Resultado esperado:* Tareas distribuidas en cola SQLite, entregas por rol y resumen ejecutivo consolidado.
3. **Desarrollo paralelo con repositorios aislados:**
   ```text
   Ejecuta en Org & Swarm con useWorktrees=True: agregar endpoint de métricas, crear pruebas automatizadas y actualizar README del proyecto.
   ```
   *Resultado esperado:* Cada agente trabaja en su copia aislada sin pisar archivos de los demás.

---

### 4.3 Git Worktrees Paralelos (`git_worktrees_create`)

- **Qué hace:** Permite que varios agentes (backend, frontend, QA, documentación) editen **el mismo repositorio Git al mismo tiempo**, cada uno en su **propia carpeta y rama aislada**, para revisar diferencias (**Diff**) y fusionar (**Merge**) sin corrupción ni sobrescrituras.
- **Dónde encontrarlo:** Pestaña **Org & Swarm** → tarjeta **Aislar cada agente en su propio Git Worktree paralelo**, o mediante `git_worktrees_create`.
- **Pasos exactos:**
  1. Ingresa la **Ruta del repo Git**.
  2. Escribe los **Roles** separados por coma (ej. `backend, frontend, qa`).
  3. Crea los worktrees paralelos.
  4. Pulsa **Listar** para ver rutas y ramas activas.
  5. Al terminar, usa **Diff** para inspeccionar cambios exactos y **Merge** para fusionar limpiamente (si hay conflicto, ANDROMEDA lo detecta y lo detiene de forma segura sin dañar tu rama principal).

**Ejemplos reales:**
1. **Equipo web clásico:**
   - *Roles:* `backend, frontend, qa`
   ```text
   Crea Git worktrees paralelos en mi repositorio local para los roles backend, frontend y qa.
   ```
   *Resultado esperado:* 3 worktrees aislados creados con ramas propias listos para desarrollo concurrente.
2. **Auditoría + documentación sin tocar `main`:**
   - *Roles:* `security-audit, docs`
   ```text
   Aísla los roles security-audit y docs en Git worktrees para revisar vulnerabilidades y actualizar la guía de despliegue.
   ```
   *Resultado esperado:* Cambios revisables con **Diff** antes de hacer **Merge**.
3. **Limpieza segura al terminar el sprint:**
   ```text
   Lista mis Git worktrees activos y dime cuáles tienen cambios pendientes antes de eliminarlos.
   ```
   *Resultado esperado:* Inventario claro de ramas y estado para evitar perder trabajo.

---

### 4.4 Karpathy Ratchet Loop (`karpathy_loop`)

- **Qué hace:** Aplica el ciclo evolutivo de mejora continua (*proponer → medir contra métrica objetiva → **KEEP** si mejora, **ROLLBACK** si empeora*). Inspirado en bucles de experimentación disciplinada, evita regresiones porque solo conserva los cambios que **demuestran mejora real**.
- **Dónde encontrarlo:** Pestaña **Karpathy Loop** (o herramienta `karpathy_loop`).
- **Pasos exactos:**
  1. Abre **Karpathy Loop**.
  2. Describe la tarea o archivo/hipótesis a optimizar y la métrica de evaluación.
  3. Define el número de iteraciones.
  4. Lanza el loop y revisa el historial de decisiones (**KEEP** / **ROLLBACK**) y el score por iteración.

**Ejemplos reales:**
1. **Optimización de copy y conversión:**
   ```text
   Ejecuta un karpathy_loop de 4 iteraciones para mejorar la claridad, propuesta de valor y llamado a la acción de una landing de SaaS B2B de contabilidad.
   ```
   *Resultado esperado:* Registro paso a paso de variantes; las que suben la puntuación se marcan **KEEP** y las más débiles se descartan con **ROLLBACK**.
2. **Mejora de rendimiento o legibilidad de código:**
   ```text
   Ejecuta karpathy_loop para reducir la complejidad y mejorar la cobertura de casos borde en mi función validadora de facturas.
   ```
   *Resultado esperado:* Versión final estrictamente igual o superior a la línea base medida.
3. **Refinamiento de prompt de agente de soporte:**
   ```text
   Usa karpathy_loop para optimizar el system prompt de un bot de reservas reduciendo ambigüedad y evitando respuestas mayores a 3 frases.
   ```
   *Resultado esperado:* Historial comparativo de cada versión guardada para auditoría futura.

---

## 5. Empresas Autónomas, Bots & Skills Hub

### 5.1 Creador Super Empresa (`super_company`)

- **Qué hace:** Construye desde cero una **Super Empresa autónoma completa**: realiza investigación web multilingüe (ES/EN/ZH-Baidu/FR/DE/JA/PT), genera **skills operativas**, crea el organigrama y prompts de agentes especializados, y permite programar **auto-refresco** periódico (para que la empresa se mantenga actualizada sola con tendencias y competidores).
- **Dónde encontrarlo:** Pestaña **Creador Super Empresa** (o herramienta `super_company`).
- **Pasos exactos:**
  1. Abre **Creador Super Empresa**.
  2. Define el nombre del negocio/nicho, público objetivo y país o idioma principal.
  3. Activa la investigación multilingüe si quieres captar mejores prácticas globales (EE. UU., Europa, China/Asia).
  4. Lanza la construcción y espera el progreso en vivo.
  5. Configura el **auto-refresco** (por ejemplo cada 7 días) o pulsa *Refrescar ahora* cuando quieras actualizar el dossier y las skills.

**Ejemplos reales:**
1. **Clínica dental o estética con IA:**
   ```text
   Construye una Super Empresa llamada "Clinica Nova" especializada en odontología estética con captación digital, seguimiento por WhatsApp, protocolos de retención y automatización administrativa.
   ```
   *Resultado esperado:* Estructura de departamentos/bots, skills investigadas multilingüemente y calendario de auto-mejora listo.
2. **Academia online de programación e IA:**
   ```text
   Crea una Super Empresa para una academia online de programación e IA enfocada en hispanohablantes con adquisición orgánica, soporte estudiantil y retención mensual.
   ```
   *Resultado esperado:* Organigrama de roles (contenido, ventas, tutor IA, soporte, finanzas) + `SKILL.md` generadas.
3. **Agencia de logística e-commerce automatizada:**
   ```text
   Construye una Super Empresa de logística automatizada para tiendas e-commerce con control de aduanas, alertas SLA y atención al cliente omnicanal.
   ```
   *Resultado esperado:* Playbooks, bots y skills especializadas, con archivos temporales de descarga eliminados automáticamente.

---

### 5.2 Creador Bots (`architect_company` y `bot_deploy`)

- **Qué hace:** Diseña el **organigrama de bots especialistas** con sus instrucciones, responsabilidades y herramientas (`architect_company`) y luego **escribe y despliega los bots directamente en tu workspace local** (`bot_deploy`) para usarlos en el acto.
- **Dónde encontrarlo:** Pestaña **Creador Bots** (o herramientas `architect_company` y `bot_deploy`).
- **Pasos exactos:**
  1. Abre **Creador Bots**.
  2. Describe tu negocio u objetivo para diseñar la arquitectura de bots (`architect_company`).
  3. Revisa y ajusta el nombre y prompt de cada bot especialista.
  4. Pulsa desplegar (`bot_deploy`) para guardar los archivos en tu workspace local y activarlos.

**Ejemplos reales:**
1. **Equipo comercial de inmobiliaria:**
   ```text
   Usa architect_company para diseñar 4 bots para una inmobiliaria: calificador de leads, curador de propiedades, agendador de visitas y seguimiento post-visita.
   ```
   *Resultado esperado:* Especificación clara de cada bot con prompts listos para desplegar.
2. **Desplegar bot de soporte SaaS:**
   ```text
   Despliega con bot_deploy un bot llamado "soporte-nivel-1" que responda dudas de facturación, guíe activaciones de licencia y escale casos complejos a humano.
   ```
   *Resultado esperado:* Bot creado en tu workspace local y visible en la lista de bots activos.
3. **Equipo de contenidos para YouTube:**
   ```text
   Diseña y despliega un equipo de 3 bots: investigador de tendencias, guionista de retención y editor de títulos/miniaturas.
   ```
   *Resultado esperado:* 3 archivos de bot desplegados y listos para invocarse en cadena.

---

### 5.3 Investigar Web Multilingüe (`web_research`)

- **Qué hace:** Investiga cualquier tema en **7 idiomas y motores regionales**: **Español (ES)**, **Inglés (EN)**, **Chino (ZH · Baidu)**, **Francés (FR)**, **Alemán (DE)**, **Japonés (JA)** y **Portugués (PT)**, combinando **Blood Browser**, Wikipedia, YouTube y PDFs. Al finalizar realiza **auto-limpieza** de temporales para no llenar tu disco.
- **Dónde encontrarlo:** Pestaña **Investigar Web** (o herramienta `web_research`).
- **Pasos exactos:**
  1. Abre **Investigar Web**.
  2. Escribe tu consulta o tema.
  3. Selecciona los idiomas/fuentes deseadas (incluye Baidu/ZH si buscas innovación manufacturera o tecnológica asiática).
  4. Ejecuta y recibe un dossier traducido y sintetizado en tu idioma global (opcionalmente convertido a `SKILL.md`).

**Ejemplos reales:**
1. **Tendencias de robótica industrial (Asia + Occidente):**
   ```text
   Investiga con web_research en ES, EN, ZH y JA los avances 2026 en brazos robóticos colaborativos de bajo costo para pymes.
   ```
   *Resultado esperado:* Síntesis cruzada con fuentes de fabricantes y papers chinos, japoneses, europeos y estadounidenses, sin basura residual en disco.
2. **Regulación de facturas electrónicas:**
   ```text
   Investiga con web_research en ES y PT los requisitos vigentes de facturación electrónica para software SaaS en México, Colombia y Brasil.
   ```
   *Resultado esperado:* Comparativa práctica por país con enlaces a fuentes oficiales.
3. **Análisis de competencia para producto físico:**
   ```text
   Investiga con web_research en EN, DE y FR las marcas líderes de filtros de agua residenciales de ósmosis inversa, rangos de precio y quejas frecuentes en reseñas.
   ```
   *Resultado esperado:* Lista de brechas de mercado y oportunidades de diferenciación.

---

### 5.4 Aprendizaje Skills (`learn_skills`)

- **Qué hace:** Convierte cualquier **texto, manual, SOP, corrección o URL pública** en una **`SKILL.md` reutilizable** que puedes inyectar en cualquier agente o bot.
- **Dónde encontrarlo:** Pestaña **Aprendizaje Skills**, comando **`/learn`**, o herramienta `learn_skills`.
- **Pasos exactos:**
  1. Abre **Aprendizaje Skills**.
  2. Pega un texto, procedimiento interno o URL.
  3. Indica el nombre sugerido (opcional) y pulsa aprender.
  4. Verifica la nueva `SKILL.md` en tu biblioteca de skills aprendidas e inyéctala en tus bots.

**Ejemplos reales:**
1. **Convertir un documento de preguntas frecuentes:**
   ```text
   Usa learn_skills para convertir nuestra política de reembolsos de 14 días (sin preguntas si el consumo es menor al 20 %) en una SKILL.md de soporte.
   ```
   *Resultado esperado:* Skill estructurada con reglas de elegibilidad y plantilla de respuesta empática.
2. **Aprender de una URL de documentación técnica:**
   ```text
   Aprende una skill desde la documentación oficial de webhooks de mi pasarela de pago resumiendo verificación de firma y códigos HTTP.
   ```
   *Resultado esperado:* `SKILL.md` compacta lista para que los bots de desarrollo no olviden las validaciones.
3. **Estandarizar prospección comercial:**
   ```text
   Convierte en SKILL.md nuestro guion de 3 pasos para calificación de clientes B2B por teléfono (problema actual, impacto mensual, decisión en 7 días).
   ```
   *Resultado esperado:* Skill comercial reutilizable por cualquier agente de ventas.

---

### 5.5 Plugins & Skills Hub (`hub_plugins_skills`)

- **Qué hace:** Es tu tienda y catálogo interno (**Andromeda Hub · Plugins & Skills por Categoría**) con **6 categorías** (*Desarrollo Web & Landing*, *Marketing & Ventas*, *Automatización & APIs*, *Seguridad & Auditoría*, *Finanzas & Operaciones*, *Productividad & Sistema*). Permite **listar, buscar, instalar, desinstalar, publicar** tus propios plugins/skills e **invocarlos al instante con `/` y `@`**.
- **Dónde encontrarlo:** Pestaña **Gateway & Hub** → sección **Andromeda Hub · Plugins & Skills por Categoría** (o herramienta `hub_plugins_skills`).
- **Pasos exactos:**
  1. Abre **Gateway & Hub** y navega por el catálogo o usa el buscador (`Buscar por nombre, categoría, /comando o @tag...`).
  2. Filtra por categoría (o elige *Todas las categorías*).
  3. Pulsa **Instalar** en cualquier plugin o skill disponible (por ejemplo `/andromeda-commerce-licenses`, `/growth-100k-users`, `/hormozi-marketing-team`, `/motionsites-web-builder`).
  4. Prueba la invocación en **Probar invocación en Bots:** (ej. `Usa /web-builder y @hormozi para mejorar mi landing`) y pulsa **Probar / y @**.
  5. Para compartir o monetizar tus creaciones (en plan **Agency**, *Rev-Share 80/20*), usa el formulario de publicación del Hub.

**Ejemplos reales:**
1. **Combinar skill de diseño web + marketing:**
   ```text
   Usa /motionsites-web-builder y @hormozi-marketing-team para diseñar el hero, oferta irresistible y garantía de mi página de captura.
   ```
   *Resultado esperado:* El resolver `/` y `@` inyecta ambas skills en tu prompt antes de generar la respuesta.
2. **Publicar tu propia skill en el Hub:**
   ```text
   Publica en el Andromeda Hub un plugin llamado "Checklist SEO Local" en la categoría Marketing & Ventas con el comando /seo-local.
   ```
   *Resultado esperado:* Ítem registrado con comandos `/seo-local` y `@seo-local` disponibles para instalar y resolver.
3. **Consultar qué plugins tienes instalados:**
   ```text
   Lista con hub_plugins_skills todos los plugins instalados en la categoría Finanzas & Operaciones.
   ```
   *Resultado esperado:* Listado limpio con slug, versión, descripción y disparadores `/` y `@` (por ejemplo `/andromeda-commerce-licenses`, alias `/commerce` y `/licenses`).

---

## 6. Research & Investigation Lab (Ciencia e I+D Global)

> [!IMPORTANT]
> **Para CUALQUIER disciplina científica o técnica — no solo medicina.**  
> El Research Lab consulta simultáneamente bases académicas y técnicas reales de **China, Asia, Europa y América** (**PubMed**, **arXiv**, **OpenAlex**, **Europe PMC**, **ClinicalTrials.gov** y **Crossref**), además de búsqueda web multilingüe (`ES/EN/ZH-Baidu/FR/DE/JA/PT`) con **Blood Browser JS**. Crea **equipos científicos especializados** (no organigramas comerciales), **traduce y sintetiza los hallazgos**, evoluciona por iteraciones (**v1 → v2 → v3…**) y **borra automáticamente todos los archivos temporales descargados** al terminar.

### Los 7 Presets Reales Disponibles

| ID de Preset | Nombre | Fuentes Reales |
| :--- | :--- | :--- |
| `custom-any-topic` | **Tema Libre — Cualquier Disciplina o Industria** | OpenAlex, arXiv, Crossref, PubMed, Europe PMC, Web multilingüe |
| `oncology-medicine` | Oncología, Curas y Biomedicina | PubMed, ClinicalTrials, OpenAlex, Europe PMC, arXiv, Web |
| `molecular-pharma` | Diseño Molecular y Farmacología | PubMed, ClinicalTrials, OpenAlex, Europe PMC, Crossref, arXiv |
| `planetary-astro` | Ciencia Planetaria y Astrofísica | arXiv, OpenAlex, Crossref, Web multilingüe |
| `engineering-tech` | Ingeniería Avanzada y Robótica | arXiv, OpenAlex, Crossref, Web multilingüe |
| `materials-energy` | Materiales y Energía Limpia | arXiv, OpenAlex, Crossref, Web multilingüe |
| `neuro-ai-longevity` | Neurociencia, Longevidad e IA | PubMed, ClinicalTrials, OpenAlex, Europe PMC, arXiv, Web |

### Cómo funciona paso a paso (3 herramientas: `research_lab_start`, `research_lab_evolve`, `research_lab_deploy`)

- **Dónde encontrarlo:** Pestaña **Research & Investigation**.
- **Pasos exactos:**
  1. Elige un preset (o `custom-any-topic` para cualquier disciplina: derecho, economía, agronomía, energía, astrofísica, materiales, IA, biomedicina…).
  2. Escribe tu tema de investigación y, si lo deseas, un nombre para tu Lab.
  3. Elige el **idioma destino de traducción y skills**, la **cantidad de investigadores** y las fuentes/regiones (`Baidu (CN)`, `Blood Browser JS`).
  4. Configura la **Auto-vigilancia**: `24h`, `72h`, `7 días` o `Solo manual`.
  5. Inicia el Lab (`research_lab_start`) y revisa el **Dossier Científico Traducido & Matriz Multi-País**.
  6. Cuando quieras profundizar brechas abiertas o nuevas hipótesis, ejecuta **Evolucionar** (`research_lab_evolve` → v2, v3…).
  7. Pulsa **Desplegar Equipo Científico** (`research_lab_deploy`) para guardar los bots especialistas del laboratorio en tu workspace.

### Tres Ejemplos Completos de Principio a Fin

#### Ejemplo 1 — Energía y Materiales: Baterías de estado sólido sodio-ion
- *Preset:* `materials-energy`
- *Auto-vigilancia:* `7 días`
- *Paso 1 (Iniciar — `research_lab_start`):*
  ```text
  Inicia un Research Lab con el preset materials-energy sobre: "solid-state sodium-ion batteries electrolytes dendrite suppression 2025-2026" traducido al español.
  ```
  *Qué esperar:* Dossier con papers reales de `arXiv`, `OpenAlex` y `Crossref`, comparativa de avances en China, Europa y EE. UU., tabla de materiales/electrolitos sólidos, DOI/arXiv verificables y limpieza automática de descargas.
- *Paso 2 (Evolucionar — `research_lab_evolve`):*
  ```text
  Evoluciona mi Research Lab de baterías sodio-ion a v2 enfocándote en costos de manufactura por kWh y escalabilidad industrial frente al litio-ferrofosfato (LFP).
  ```
  *Qué esperar:* Nueva iteración v2 que cruza las brechas detectadas en v1.
- *Paso 3 (Desplegar — `research_lab_deploy`):*
  ```text
  Despliega el equipo científico del Research Lab de baterías sodio-ion en mi workspace.
  ```
  *Qué esperar:* Bots especialistas listos (`LEAD-RESEARCHER`, `DATA-ANALYST`, `VERIFICATION-AUDITOR`, etc.).

#### Ejemplo 2 — Astrofísica: Biofirmas atmosféricas en exoplanetas
- *Preset:* `planetary-astro`
- *Auto-vigilancia:* `7 días`
- *Prompt:*
  ```text
  Crea un Research Lab (preset planetary-astro) sobre "biofirmas atmosféricas en exoplanetas rocosos detectables con JWST (metano, fosfina, sulfuro de dimetilo y falsos positivos abióticos)".
  ```
  *Qué esperar:* Síntesis de literatura reciente de `arXiv`, `OpenAlex` y `Crossref` diferenciando señales confirmadas de posibles falsos positivos fotoquímicos, con citas trazables. Luego evoluciona a v2 comparando telescopios de próxima generación (ELT, HWO).

#### Ejemplo 3 — Biomedicina: Ensayos clínicos y biomarcadores en inmunoterapia
- *Preset:* `oncology-medicine`
- *Auto-vigilancia:* `72h`
- *Prompt:*
  ```text
  Inicia un Research Lab (preset oncology-medicine) sobre "biomarcadores predictivos y ensayos clínicos fase II/III de inmunoterapia combinada y CAR-T en tumores sólidos (Asia, Europa y América)".
  ```
  *Qué esperar:* Cruce de ensayos registrados en `ClinicalTrials.gov` con artículos de `PubMed`, `Europe PMC` y `OpenAlex`, matriz multi-país y verificación de PMID/DOI. Despliega el equipo científico para seguimiento periódico cada 72 horas.

> [!NOTE]
> El Research Lab es una herramienta de **síntesis de literatura e investigación**. No sustituye asesoría médica, legal ni certificación industrial profesional; siempre verifica los DOI/PMID/arXiv originales citados en tu dossier.

---

## 7. Cybersecurity & Hacking Lab + Heretic + Seguridad AppSec (SAST)

> [!CAUTION]
> **Uso ético, defensivo y estrictamente autorizado.**  
> Las herramientas de ciberseguridad de ANDROMEDA OS están diseñadas exclusivamente para **auditoría defensiva, AppSec, revisión de código propio, laboratorios CTF/educativos y pruebas sobre activos donde tengas permiso explícito por escrito**. La plataforma incluye una compuerta ética activa que **rechaza automáticamente** solicitudes ofensivas no autorizadas (`HTTP 400`).

### 7.1 Búsqueda e ingesta segura de repositorios GitHub (`cyber_search_repos` y `cyber_ingest_repo`)

- **Qué hace:** Busca repositorios públicos de ciberseguridad en GitHub (`cyber_search_repos`), clona temporalmente el repo elegido, sintetiza su conocimiento en una **`SKILL.md`** usando **Ollama local Uncensored/abierto** (sin rechazos falsos ante términos técnicos legítimos de AppSec) y **borra automáticamente el clon temporal** al terminar (`cyber_ingest_repo`).
- **Enrutador Dual Inteligente:**
  - *Tareas básicas / resúmenes:* LLM estándar (`FreeLLMAPI` / `DeepSeek`).
  - *Repos GitHub de ciberseguridad:* Ollama local abierto/uncensored instalado en tu equipo.
- **Dónde encontrarlo:** Pestaña **Cybersecurity & Hacking** → **Repositorios Públicos de Ciberseguridad (GitHub → Skill + Auto-Borrado)**.
- **Pasos exactos:**
  1. Asegúrate de tener un modelo local uncensored instalado (pulsa **Detectar Ollama** o ve a **Ir a OpenModel & Ollama**).
  2. Busca un tema (ej. `owasp`, `docker hardening`, `sast`) y pulsa **Buscar GitHub**.
  3. Elige un repositorio (`owner/repo` o URL completa de GitHub).
  4. Pulsa **Aprender**; ANDROMEDA clona, sintetiza `SKILL.md` y borra el clon temporal automáticamente.

**Ejemplos reales:**
1. **Buscar checklists OWASP:**
   ```text
   Usa cyber_search_repos para buscar repositorios públicos sobre "owasp api security checklist".
   ```
   *Resultado esperado:* Lista de repos públicos con estrellas, descripción y URL.
2. **Ingerir repo de endurecimiento de contenedores:**
   ```text
   Usa cyber_ingest_repo con un repositorio público de "docker hardening" para convertir sus controles en una SKILL.md defensiva y confirmar que el clon temporal fue eliminado.
   ```
   *Resultado esperado:* `SKILL.md` creada en tu biblioteca y cero carpetas temporales residuales.
3. **Crear guía interna desde repo SAST:**
   ```text
   Busca repositorios de "semgrep rules owasp" e ingiere las reglas principales en una skill reutilizable para revisiones de pull requests.
   ```
   *Resultado esperado:* Reglas SAST resumidas en formato `SKILL.md` para tu equipo de desarrollo.

---

### 7.2 Equipos Defensivos / Red-Blue Autorizados (`cyber_team_start` y `cyber_team_deploy`)

- **Qué hace:** Crea un equipo especializado de ciberseguridad defensiva, AppSec o ejercicio Red-Blue **bajo alcance autorizado** (`cyber_team_start`) y despliega sus bots en tu workspace (`cyber_team_deploy`).
- **Dónde encontrarlo:** Pestaña **Cybersecurity & Hacking** → **Constructor de Equipos de Ciberseguridad**.
- **Pasos exactos:**
  1. Escribe la **Misión defensiva / auditoría** y un nombre de equipo opcional.
  2. Marca la casilla de confirmación: **Confirmo alcance autorizado**.
  3. Lanza la creación del equipo y luego despliégalo en tu workspace.

**Ejemplos reales:**
1. **Auditoría AppSec de plataforma SaaS propia:**
   ```text
   Crea un equipo defensivo autorizado (cyber_team_start) para auditar autenticación JWT, aislamiento multi-tenant y manejo de webhooks de mi API propia.
   ```
   *Resultado esperado:* Equipo de especialistas (Threat Modeler, AppSec Reviewer, Blue Team Hardener) listo para desplegar.
2. **Ejercicio tabletop de respuesta a incidentes:**
   ```text
   Crea y despliega un equipo Red-Blue autorizado para diseñar un simulacro de respuesta ante fuga de una API key en repositorio Git.
   ```
   *Resultado esperado:* Plan de detección, rotación, contención y post-mortem en bots locales.

---

### 7.3 Planes Heretic según tu Hardware (GPU / RAM)

- **Qué hace:** Analiza automáticamente la **RAM total/disponible, CPU y GPU (VRAM)** de tu equipo y te recomienda el modelo pre-abliterado / uncensored óptimo en Ollama (estilo Heretic) para no saturar tu computadora, junto con **4 presets de comportamiento**: `default`, `noslop`, `terse` y `nosyco`.
- **Dónde encontrarlo:** Pestaña **Cybersecurity & Hacking** (panel de modelo local y planificador Heretic).

| Modelo (Ollama) | Tamaño | RAM mínima | RAM recomendada | Mejor uso |
| :--- | :---: | :---: | :---: | :--- |
| **Qwen 2.5 Abliterate 3B** | 2.0 GB | 4 GB | 6 GB | Reconocimiento rápido, checklists OWASP y VPS CPU (2–4 vCPU) |
| **Qwen 2.5 Abliterate 7B** | 4.7 GB | 8 GB | 12 GB | Auditoría de código, AppSec SAST y laboratorios en VPS 16–24 GB |
| **DeepSeek R1 Abliterated 8B** | 4.9 GB | 10 GB | 14 GB | Razonamiento paso a paso en modelado de amenazas y red-team defensivo |
| **Dolphin Llama 3 8B (Uncensored)** | 4.7 GB | 10 GB | 14 GB | Asistente red-team bilingüe ES/EN para repositorios autorizados |
| **Qwen 2.5 Abliterate 14B** | 9.0 GB | 18 GB | 24 GB | Análisis binario/API complejo en estaciones 24–32 GB o GPU |
| **Qwen 2.5 Abliterate 32B** | 20.0 GB | 36 GB | 48 GB | Servidores GPU / 64 GB RAM dedicados |

**Ejemplos reales:**
1. **Plan para laptop o VPS de 16–24 GB sin GPU:**
   - *Recomendación automática:* **Qwen 2.5 Abliterate 7B** o **Dolphin Llama 3 8B** en Ollama (preset `terse` para respuestas directas sin relleno o `noslop` para auditorías técnicas limpias).
2. **Plan para estación de trabajo con GPU dedicada o 48+ GB RAM:**
   - *Recomendación automática:* **Qwen 2.5 Abliterate 14B / 32B** con preset `nosyco` (crítica objetiva sin halagos innecesarios).

---

### 7.4 Auditoría AppSec / SAST — OWASP Top 10 (`security_audit`)

- **Qué hace:** Ejecuta análisis estático defensivo (**SAST**) sobre fragmentos de código o proyectos para detectar vulnerabilidades críticas: **inyección SQL (SQLi)**, **XSS**, **secretos/claves hardcodeadas**, **IDOR**, comandos inseguros y malas prácticas **OWASP Top 10**.
- **Dónde encontrarlo:** Pestaña **Seguridad AppSec** (o herramienta `security_audit`).
- **Pasos exactos:**
  1. Abre **Seguridad AppSec**.
  2. Pega el fragmento de código (o indica la ruta local del proyecto autorizado).
  3. Ejecuta la auditoría.
  4. Revisa cada hallazgo con severidad, línea exacta y corrección sugerida, y vuelve a correr tras aplicar el parche.

**Ejemplos reales:**
1. **Detectar SQLi y secreto expuesto en endpoint Python:**
   ```text
   Ejecuta security_audit sobre este código:
   API_KEY = "<SECRETO_DE_PRUEBA>"
   cursor.execute(f"SELECT * FROM users WHERE email = '{email}'")
   ```
   *Resultado esperado:* Alerta crítica de **SQL Injection** (recomienda consulta parametrizada `?` / `%s`) y alerta de **secreto hardcodeado** (recomienda variable de entorno o Andromeda Vault AES-256).
2. **Detectar XSS en plantilla web:**
   ```text
   Audita con security_audit esta línea:
   element.innerHTML = "<div>Hola " + userInput + "</div>";
   ```
   *Resultado esperado:* Hallazgo de **Cross-Site Scripting (XSS)** con corrección usando `textContent` o escape HTML seguro.
3. **Detectar fallo IDOR en API multi-tenant:**
   ```text
   Audita con security_audit un endpoint GET /invoices/{id} que consulta la base de datos solo por id sin comprobar el tenant_id del usuario autenticado.
   ```
   *Resultado esperado:* Alerta **IDOR / Broken Access Control** con ejemplo de consulta filtrada por `tenant_id` autenticado.

---
## 8. Modelos IA, Navegador de Agentes & Conectores

### 8.1 OpenModel & Ollama + `Ling-3.3-flash` + Remote `vLLM 0.36.0` + `FreeLLMAPI Auto-Free` (`openmodel_manage`)

- **Qué hace:** Centraliza **todos tus modelos de IA** en un solo panel con **streaming SSE token a token**, detector automático de compatibilidad de RAM/CPU/GPU/disco, **caché semántico** y `keep_alive="30m"`:
  - **`FreeLLMAPI Auto-Free Router` (`freellmapi/auto-free` — `$0 · 0 MB`):** listo al instante sin descargar nada ni gastar RAM local (enruta automáticamente entre routers gratuitos y fallback a Ollama local).
  - **Modelos Cloud Free `0 MB`:** `opencode/iceman-free`, `opencode/mimo-v2.6-flash-free`, `opencode/muse-ember-1.1-free`, etc.
  - **Ollama Local (`$0`):** privacidad total offline en tu equipo (por ejemplo `qwen2.5-coder:7b`, `huihui_ai/qwen2.5-abliterate:3b/7b`, `dolphin-llama3:8b`).
  - **`Ling-3.3-flash` (`560B MoE · 25B activos · 1M ctx · MIT`):** como un modelo de 560B requiere ~320 GB local, ANDROMEDA te permite usarlo vía **OpenRouter** o conectándolo a tu propio servidor GPU remoto.
  - **Servidor `vLLM 0.36.0` Remoto:** conecta tu GPU remota o cluster corporativo compatible tanto con **OpenAI (`/v1/chat/completions`)** como con **Anthropic (`/v1/messages`)**. Incluye protección SSRF para bloquear direcciones internas no seguras.
  - **Proveedores opcionales BYOK:** Groq (`Llama 3.3 70B`), Cerebras, GitHub Models (`GPT-4o mini`), Mistral, DeepSeek (`V3/V4` y `R1`), OpenRouter (`Claude 3.5 Sonnet`, `GPT-4o mini`).
- **Dónde encontrarlo:** Pestaña **OpenModel & Ollama** (o herramienta `openmodel_manage`).
- **Pasos exactos:**
  1. Abre **OpenModel & Ollama** y revisa las tarjetas **RAM del Equipo**, **CPU / GPU**, **Disco Libre** y **Ollama Local**.
  2. Selecciona `freellmapi/auto-free` (`LISTO · 0 MB`) para empezar gratis al instante, o instala/descarga un modelo Ollama compatible (`✅ Compatible con tu PC`).
  3. Para GPU remota, en la sección **`Servidor vLLM 0.36.0 Remoto & Cloud MoE (Ling-3.3-flash)`** introduce la URL (ej. `http://tu-gpu:8000`), elige el protocolo (`OpenAI /v1/chat/completions` o `Anthropic /v1/messages`), agrega tu API Key opcional y conéctalo.
  4. Prueba la velocidad en **Chat Streaming en Vivo (SSE)** y usa **Limpiar caché** cuando desees reiniciar el caché semántico.

**Ejemplos reales:**
1. **Activar router gratuito sin descargar nada:**
   ```text
   Usa openmodel_manage para seleccionar freellmapi/auto-free y probar una respuesta rápida.
   ```
   *Resultado esperado:* Modelo activo confirmado (`0 MB`), respuesta en streaming SSE sin consumir RAM local.
2. **Precalentar Ollama local para programar offline:**
   ```text
   Usa openmodel_manage para hacer prewarm del modelo ollama/qwen2.5-coder:7b y verificar latencia.
   ```
   *Resultado esperado:* Modelo cargado en memoria (`keep_alive="30m"`) listo para respuestas instantáneas sin costo por token.
3. **Conectar tu servidor `vLLM 0.36.0` privado (protocolo Anthropic `/v1/messages`):**
   - Pega tu endpoint remoto `https://tu-gpu.ejemplo.com` en el panel `vLLM 0.36.0`, selecciona **`Anthropic /v1/messages`**, agrega la clave si aplica y pulsa conectar (y **Desconectar vLLM** cuando termines).

---

### 8.2 Ahorro de Tokens `lean-ctx` (Rust, 60–95 %) (`token_saver_status`)

- **Qué hace:** Motor nativo en **Rust** que intercepta y comprime el contexto redundante de herramientas y archivos antes de enviarlo al modelo, logrando ahorros típicos de **60 % a 95 % en tokens** y reduciendo costos y latencia.
- **Dónde encontrarlo:** Indicador **`Rust + lean-ctx`** en la barra superior, y detalle completo con herramienta `token_saver_status`.
- **Ejemplos reales:**
  1. ```text
     Consulta token_saver_status para ver la versión instalada de lean-ctx y cuántos tokens hemos ahorrado hasta ahora.
     ```
     *Resultado esperado:* Versión (`lean-ctx`), estado de hooks/MCP y conteo real de llamadas y tokens ahorrados.
  2. ```text
     Antes de correr mi enjambre de 6 etapas, revisa token_saver_status para confirmar que el modo steering de ahorro de tokens está activo.
     ```
     *Resultado esperado:* Confirmación de `shadow_mode: steering` y salud del doctor.

---

### 8.3 Blood Browser (~29 MB RAM) + Proxy BYO HTTP/SOCKS5 (`blood_browser` y `browser_use_run`)

- **Qué hace:** Navegador *headless* ultra-ligero escrito en Blood (**sin Chromium pesado**, ~26 MB en disco y ~29 MB RAM — **34× menos RAM** que Chrome tradicional). Extrae **`markdown`**, **`html`**, **`links`**, **`tables`**, **`extract`**, **`eval`**, **`screenshot`** y **`pdf`**. Incluye soporte para **Proxy BYO opcional (`http://` o `socks5://host:puerto`)**, daemon CDP (`:9222`), y registro como herramienta MCP (`andromeda_blood_browse`) / skill `/blood-browser`.  
  Además, **`browser_use_run`** permite navegación autónoma guiada por objetivo con *fallback* instantáneo a Blood Browser si la página lo requiere.
- **Dónde encontrarlo:** Pestaña **Blood Browser** (o herramientas `blood_browser` y `browser_use_run`).
- **Pasos exactos:**
  1. Abre **Blood Browser** y verifica **Estado Binario**, **Servidor CDP/HTTP**, **Conector MCP** y **Skill Global**.
  2. (Opcional) Pulsa **Iniciar Daemon CDP (:9222)** y **Registrar MCP & Skill /blood-browser** para que tus agentes (OpenCode 2, Claude Code, Codex, Super Empresas, Labs) lo compartan.
  3. (Opcional) Configura tu propio proxy en el campo **BYO Proxy opcional** (`http://usuario:clave@host:puerto` o `socks5://host:puerto`, sin intermediarios de terceros).
  4. En **Probar Extracción / Navegación en Vivo**, escribe una URL (ej. `https://example.com`), elige la acción (`markdown`, `links`, `tables`, `eval`, `screenshot`, `pdf`) y ejecuta.

**Ejemplos reales:**
1. **Extraer tablas limpias de precios en Markdown:**
   ```text
   Usa blood_browser para abrir https://andromeda-os.com y extraer el contenido principal en markdown y sus links.
   ```
   *Resultado esperado:* Texto limpio sin anuncios ni scripts basura, consumiendo ~29 MB de RAM.
2. **Evaluar expresión JavaScript o generar captura/PDF:**
   ```text
   Usa blood_browser en https://example.com con acción eval ("document.title") y toma un screenshot de verificación.
   ```
   *Resultado esperado:* Título exacto retornado y captura lista para inspección.
3. **Navegación autónoma con fallback instantáneo:**
   ```text
   Usa browser_use_run para visitar https://example.com, identificar el propósito principal de la página y resumir sus secciones clave.
   ```
   *Resultado esperado:* Resumen estructurado garantizado gracias al fallback a Blood Browser.

---

### 8.4 MCP & APIs + OpenAI Gateway (`/v1/chat/completions`) (`mcp_connectors`)

- **Qué hace:** Funciona en **doble vía** (estilo Claude Desktop):
  1. **Como cliente:** conecta ANDROMEDA OS a cualquier **servidor MCP** (`stdio` local o `HTTP JSON-RPC`) o **API REST**, e invoca sus herramientas con **`@slug`** o **`/mcp slug.tool`**. Incluso puede importar configuraciones existentes de Claude Desktop.
  2. **Como servidor y Gateway OpenAI-compatible:** expone tu Harness en `/mcp` (JSON-RPC) y en **`/v1/chat/completions`** + **`/v1/models`** protegido por **API Keys** propias que creas y revocas en 1 clic — ideal para conectar **Claude Desktop, Cursor, n8n, Make o scripts Python**.
- **Dónde encontrarlo:** Pestaña **MCP & APIs** (o herramienta `mcp_connectors`).
- **Pasos exactos:**
  1. Abre **MCP & APIs**.
  2. Para agregar un MCP: elige **HTTP JSON-RPC** (nombre + URL como `http://127.0.0.1:4849/mcp`) o **stdio (local)** (nombre + comando `python3`/`npx` + argumentos).
  3. Para agregar una API REST: escribe nombre, URL base (ej. `https://api.ejemplo.com`), token/key (opcional) y endpoint (ej. `/items/{id}`).
  4. Para conectar apps externas (**Cursor, n8n, Python**): genera una API Key en el panel y apunta tu cliente a `http://<TU_HOST>:4849/v1` con esa clave.

**Ejemplos reales:**
1. **Conectar desde Python (OpenAI SDK):**
   ```python
   from openai import OpenAI

   client = OpenAI(
       base_url="http://127.0.0.1:4849/v1",
       api_key="<TU_API_KEY_DE_ANDROMEDA>"
   )
   resp = client.chat.completions.create(
       model="freellmapi/auto-free",
       messages=[{"role": "user", "content": "Resume 3 ventajas de Blood Browser"}]
   )
   print(resp.choices[0].message.content)
   ```
   *Resultado esperado:* Respuesta estándar compatible con OpenAI (soporta también `stream=True` por SSE).
2. **Conectar Cursor o n8n:**
   - **Base URL:** `http://127.0.0.1:4849/v1` (o la URL HTTPS de tu instancia Cloud 24/7).
   - **API Key:** clave generada en **MCP & APIs** (puedes revocarla en cualquier momento y devolverá `HTTP 401` inmediatamente).
   - **Modelos:** consulta `/v1/models` para listar los disponibles.
3. **Registrar e invocar un conector REST con `@slug`:**
   ```text
   Usa mcp_connectors para registrar un conector llamado "github-public-api" apuntando a https://api.github.com con el endpoint get_repo (/repos/{owner}/{repo}) y pruébalo.
   ```
   *Resultado esperado:* Conector probado, guardado en logs e invocable como `/mcp github-public-api.get_repo` o `@github-public-api`.

---

## 9. Automatizaciones 24/7 & Control de Escritorio

### 9.1 Cron 24/7 (`cron_schedule`)

- **Qué hace:** Programa, lista, ejecuta al instante (`run-now`) o elimina tareas automáticas recurrentes (por intervalo o diarias). Perfecto en conjunto con **Cloud Hosted 24/7** para trabajar mientras duermes.
- **Dónde encontrarlo:** Pestaña **Migrar / Cron / Remoto**, comando **`/schedule`**, o herramienta `cron_schedule`.
- **Pasos exactos:** (1) Define nombre, frecuencia (minutos/horas o diaria) y prompt/acción. (2) Guarda. (3) Usa *Ejecutar ahora* para validar que funciona antes de dejarlo corriendo solo.

**Ejemplos reales:**
1. **Monitor de salud cada hora:** `/schedule cada 60 min revisar métricas y salud del sistema`.
2. **Reporte financiero diario:**
   ```text
   Usa cron_schedule para programar todos los días a las 19:00 un resumen de ingresos y costos del día y enviarlo por Telegram.
   ```
3. **Auditoría de vencimientos de tareas:**
   ```text
   Lista mis tareas cron activas, ejecuta ahora la de salud del sistema y confirma su resultado.
   ```

---

### 9.2 Setup Auto HITL (`setup_plan` y `setup_start_hitl`)

- **Qué hace:** Cuando lanzas un proyecto nuevo (por ejemplo una tienda e-commerce o SaaS), **`setup_plan`** genera un **checklist técnico dinámico** de todas las cuentas, APIs y pasarelas necesarias (usando el catálogo real: **Shopify**, **Meta Business Suite**, **Instagram**, **TikTok Ads**, **Stripe**, **Klaviyo**, **Cloudflare**, **GitHub**, **OpenRouter**, **DeepSeek**). Luego **`setup_start_hitl`** guía la configuración paso a paso con **pausas Human-in-the-Loop (HITL)** cada vez que se requiere tu contraseña, 2FA, verificación SMS o tarjeta bancaria — **nunca adivina ni se salta pasos sensibles**.
- **Dónde encontrarlo:** Pestaña **Automatización Setup** (o herramientas `setup_plan` y `setup_start_hitl`).
- **Pasos exactos:** (1) Indica tu tipo de proyecto para generar el checklist (`setup_plan`). (2) Inicia la sesión HITL (`setup_start_hitl`). (3) Completa manualmente cada login/verificación en la pausa y pulsa **Reanudar**.

**Ejemplos reales:**
1. **Checklist para tienda Shopify con ads:**
   ```text
   Usa setup_plan para generar el checklist completo de cuentas para lanzar una tienda Shopify con Meta Ads, Instagram, Klaviyo y Stripe.
   ```
   *Resultado esperado:* Lista ordenada con URLs oficiales de registro, dependencias y datos que necesitarás guardar en Vault AES-256.
2. **Checklist para lanzar micro-SaaS IA:**
   ```text
   Usa setup_plan para un micro-SaaS B2B usando GitHub, Cloudflare, Stripe, OpenRouter y DeepSeek, e inicia la sesión guiada con setup_start_hitl.
   ```
   *Resultado esperado:* Sesión HITL en curso que avanza cuenta por cuenta y se detiene para tu confirmación en pasos críticos.

---

### 9.3 Freefall + HITL (`freefall_automate`)

- **Qué hace:** Coordina automatizaciones de escritorio y flujos asistidos en **Windows/Linux** con control **Human-in-the-Loop** (`status`, `hitl_status`, `hitl_resume`). Si el flujo llega a una pantalla sensible (login, pago, aprobación final o verificación humana), se pausa de forma segura y espera tu confirmación explícita para continuar.
- **Dónde encontrarlo:** Pestaña **Freefall + HITL** (o herramienta `freefall_automate`).
- **Pasos exactos:** (1) Abre **Freefall + HITL**. (2) Consulta el estado del coordinador. (3) Cuando una tarea entre en pausa HITL, revisa qué solicita y pulsa **Reanudar** tras aprobar o completar el paso.

**Ejemplos reales:**
1. ```text
   Revisa con freefall_automate (acción status) si hay alguna automatización de escritorio activa o pausada.
   ```
2. ```text
   Consulta hitl_status y, si la pausa de aprobación del reporte mensual está resuelta, ejecuta hitl_resume.
   ```

---

### 9.4 Macros & Skills (`macro_record`)

- **Qué hace:** Graba secuencias de pasos y flujos repetitivos (`start`, `stop`, `status`) para convertirlos en **macros reutilizables** y derivarlos a skills automatizadas.
- **Dónde encontrarlo:** Pestaña **Macros & Skills** (o herramienta `macro_record`).
- **Pasos exactos:** (1) Pulsa iniciar grabación (`start`) con un nombre claro. (2) Ejecuta los pasos del flujo que repites a diario. (3) Pulsa detener (`stop`). (4) Revisa el registro guardado para convertirlo en skill o repetirlo.

**Ejemplos reales:**
1. **Rutina semanal de facturación:**
   ```text
   Inicia una macro con macro_record llamada "cierre-semanal-roi" para capturar los pasos de consulta financiera y envío de reporte.
   ```
2. **Flujo de revisión de tickets:**
   ```text
   Consulta el estado de mi macro actual y detenla cuando haya completado el registro del flujo de soporte.
   ```

---

### 9.5 Playbooks & Sandbox (`playbooks_sandbox`)

- **Qué hace:** Ejecuta recetas preconstruidas (**Playbooks**) en 1 clic y te da un **Sandbox local aislado** para probar código, experimentos o scripts sin arriesgar tu sistema principal.
- **Playbooks incluidos de fábrica:**
  1. **`saas-mvp-council`** — *Lanzamiento SaaS IA (Consejo + Monetización)*: diseña un SaaS vendible en 7 días.
  2. **`org-app-factory`** — *Fábrica de App Completa*: coordina CEO + Devs + Marketing + Auditor.
  3. **`rag-knowledge-brief`** — *Briefing Inteligente desde tu Memoria RAG Local*: responde con citas exactas de tus archivos.
  4. **`system-health-audit`** — *Auditoría Completa de Salud + Watchdog + Costos*: revisa disco, RAM, DBs, watchdog y ahorro.
- **Dónde encontrarlo:** Pestaña **Playbooks & Sandbox** (o herramienta `playbooks_sandbox`).

**Ejemplos reales:**
1. **Ejecutar auditoría completa de salud:**
   ```text
   Ejecuta el playbook system-health-audit con playbooks_sandbox y dime si hay alertas de memoria o disco.
   ```
2. **Diseñar un SaaS en 7 días:**
   ```text
   Lanza el playbook saas-mvp-council aplicado a un micro-SaaS de agendamiento IA para estudios jurídicos cobrando $199/mes.
   ```
3. **Probar un script en Sandbox aislado:**
   ```text
   Abre un sandbox local con playbooks_sandbox, lista los sandboxes activos y detén el sandbox al terminar la prueba.
   ```

---

## 10. Estrategia, Contenido & Gateway Omnicanal

### 10.1 Consejo Multi-LLM — Los 6 Presets Reales (`council_debate`)

- **Qué hace:** Convoca un **debate estructurado entre 3 expertos con perspectivas opuestas** (incluyendo siempre un crítico escéptico o auditor de riesgos) para darte una decisión mucho más sólida que un solo prompt normal.
- **Dónde encontrarlo:** Pestaña **Consejo Multi-LLM** (o herramienta `council_debate`).

| ID Preset | Etiqueta | Los 3 Roles del Consejo |
| :--- | :--- | :--- |
| `monetizacion` | **💰 Monetización** | Monetization Strategist · Product & Delivery Architect · Skeptical CFO / QA Critic |
| `programacion` | **💻 Programación** | Principal Systems Architect · Security & QA Reviewer · Pragmatic Implementation Lead |
| `investigacion` | **🔬 Investigación** | Lead Market & Tech Researcher · Fact-Checker & Data Analyst · Strategic Synthesizer |
| `growth` | **📈 Growth & Marketing** | Viral Content & Hook Strategist · Direct-Response Copywriter · Growth & Funnel Analyst |
| `automatizacion` | **🤖 Automatización** | Agentic Workflow Architect · Integration & Reliability Engineer · Cost & Latency Optimizer |
| `redteam` | **⚖️ Red Team / Auditoría** | Adversarial Red Teamer · Risk & Compliance Analyst · Resilience Planner |

**Ejemplos reales:**
1. **Validar una oferta High-Ticket (`monetizacion`):**
   ```text
   Convoca al Consejo Multi-LLM (preset monetizacion) para evaluar vender implementación de agentes IA a clínicas por $1,500 setup + $499/mes.
   ```
   *Resultado esperado:* Debate de los 3 roles, objeciones del CFO escéptico y plan recomendado con unit economics.
2. **Estrés-test antes de lanzar (`redteam`):**
   ```text
   Ejecuta council_debate con preset redteam sobre nuestro plan de dar acceso multi-tenant a 25 agencias clientes en un solo servidor.
   ```
   *Resultado esperado:* Puntos únicos de fallo, riesgos legales/seguridad y plan de mitigación priorizado.
3. **Diseñar embudo viral (`growth`):**
   ```text
   Ejecuta council_debate con preset growth para conseguir los primeros 100 usuarios pagos de ANDROMEDA OS usando YouTube corto y demos reales en español.
   ```
   *Resultado esperado:* 3 ganchos virales, estructura de copy y embudo de conversión medible.

---

### 10.2 Canvas & Plugins Creator (`creator_plugin`)

- **Qué hace:** Crea e instala al instante **micro-plugins o widgets interactivos HTML/CSS/JS** dentro del Canvas de ANDROMEDA OS — sin necesitar compilar proyectos externos.
- **Dónde encontrarlo:** Pestaña **Canvas & Plugins** (o herramienta `creator_plugin`).
- **Pasos exactos:** (1) Describe la herramienta visual que quieres. (2) Genera e instala el plugin. (3) Ábrelo en tu Canvas o compártelo/descárgalo.

**Ejemplos reales:**
1. **Calculadora de ROI para agencias:**
   ```text
   Usa creator_plugin para construir una calculadora interactiva de presupuesto y ROI mensual para agencias (clientes, precio mensual, costo LLM y margen neto en tiempo real).
   ```
2. **Tablero Pomodoro con checklist de tareas:**
   ```text
   Crea con creator_plugin un widget interactivo de temporizador Pomodoro 25/5 con lista de prioridades del día guardada en navegador.
   ```
3. **Conversor rápido de precios mensual vs. anual:**
   ```text
   Construye un micro-plugin comparador de planes Community ($0), Pro ($29), Cloud ($79) y Agency ($199) con ahorro anual automático.
   ```

---

### 10.3 Andromeda Slides (`generate_slides`)

- **Qué hace:** Genera **presentaciones ejecutivas navegables** listas para exponer a clientes, socios o inversionistas.
- **Dónde encontrarlo:** Pestaña **Canvas & Plugins** / **Guía Maestro** (herramienta `generate_slides`).

**Ejemplos reales:**
1. **Pitch deck para clínica:**
   ```text
   Genera una presentación de Andromeda Slides (generate_slides) de 8 diapositivas proponiendo automatización de agendas por WhatsApp IA para Clinica Nova.
   ```
2. **Resumen trimestral de resultados:**
   ```text
   Usa generate_slides para crear una presentación ejecutiva resumiendo crecimiento de clientes, costos operativos y hoja de ruta Q2.
   ```

---

### 10.4 Video & YouTube Studio (`video_youtube_script` y `video_render_mp4`)

- **Qué hace:** Flujo completo de producción de video sin pagar editores externos:
  - **`video_youtube_script`:** crea el paquete viral de YouTube (títulos de alto CTR, gancho, guion completo e idea de miniatura).
  - **`video_render_mp4`:** sintetiza **voz neural gratuita (`edge-tts` — `$0`)** en español o inglés (`es-CO-SalomeNeural`, `es-CO-GonzaloNeural`, `es-MX-DaliaNeural`, `es-ES-AlvaroNeural`, `en-US-AndrewNeural`, `en-US-AriaNeural`, etc.) y **renderiza un archivo `.mp4` real con FFmpeg** listo para subir.
- **Dónde encontrarlo:** Pestaña **Video & YouTube** (o herramientas `video_youtube_script` y `video_render_mp4`).
- **Pasos exactos:** (1) Escribe el tema y duración. (2) Genera el guion y títulos (`video_youtube_script`). (3) Elige la voz neural y renderiza el `.mp4` (`video_render_mp4`). (4) Descarga tu video.

**Ejemplos reales:**
1. **Paquete viral para YouTube:**
   ```text
   Usa video_youtube_script para crear un paquete viral de YouTube sobre "Cómo automatizar tu negocio con agentes IA locales por $0/mes".
   ```
   *Resultado esperado:* Varios títulos magnéticos, guion cronometrado y concepto de miniatura.
2. **Renderizar video MP4 corto con voz neural en español:**
   ```text
   Usa video_render_mp4 con la voz es-CO-SalomeNeural para renderizar un video corto de 30 segundos explicando qué es Blood Browser y por qué ahorra 34x RAM.
   ```
   *Resultado esperado:* Archivo `.mp4` descargable con audio neural claro y contenedor `MP4` válido.
3. **Demo internacional en inglés:**
   ```text
   Genera el guion y renderiza con es/en (voz en-US-AndrewNeural) un reel de 45 segundos presentando Research Lab para equipos de I+D.
   ```

---

### 10.5 Gateway Omnicanal (`gateway_send` — WhatsApp, Telegram, Discord, Slack)

- **Qué hace:** Conecta ANDROMEDA OS con tus canales de mensajería (**WhatsApp**, **Telegram**, **Discord**, **Slack**) para enviar alertas, reportes diarios y recibir instrucciones remotas desde el chat que ya usas.
- **Dónde encontrarlo:** Pestaña **Gateway & Hub** (o herramienta `gateway_send`).
- **Pasos exactos:** (1) Configura tu canal/token/webhook de WhatsApp, Telegram, Discord o Slack en **Gateway & Hub** (guarda credenciales sensibles en **Vault AES-256**). (2) Envía un mensaje de prueba. (3) Conéctalo con tus tareas **`/schedule`** o bots de soporte.

**Ejemplos reales:**
1. **Alerta operativa por Telegram:**
   ```text
   Usa gateway_send para enviar un mensaje de prueba a Telegram: "✅ ANDROMEDA OS operativo — reporte diario listo".
   ```
2. **Notificación de ventas a Slack:**
   ```text
   Envía vía gateway_send a Slack el resumen: "Nueva licencia PRO activada hoy. Revisa el dashboard ROI".
   ```
3. **Aviso de monitoreo a Discord:**
   ```text
   Envía por gateway_send a Discord la alerta de que el Research Lab v2 terminó de actualizar su dossier semanal.
   ```

---
## 11. Suite Enterprise, Memoria & Settings

### 11.1 Memoria Episódica FTS5 + Exportador RL (`episodic_memory_export`)

- **Qué hace:** Almacena decisiones, soluciones y aprendizajes de tus sesiones en un índice ultrarrápido **SQLite FTS5** (búsqueda de texto completo). Además permite **exportar trayectorias en formato `.jsonl`** para entrenar o afinar tus propios modelos en 3 formatos estándar: **`Atropos RL (.jsonl)`**, **`ShareGPT (.jsonl)`** y **`OpenAI FT (.jsonl)`**.
- **Dónde encontrarlo:** Pestaña **RAG & Router** → tarjeta **Memoria Episódica & Exportador RL (Atropos / ShareGPT)**, comando **`/compact`**, o herramienta `episodic_memory_export`.
- **Pasos exactos:** (1) Compacta sesiones con `/compact` (o registra episodios automáticamente). (2) Escribe palabras clave en `Buscar lecciones y recuerdos (FTS5)...` y pulsa **Buscar**. (3) Cuando quieras entrenar o respaldar, pulsa el botón del formato deseado (`Atropos RL (.jsonl)`, `ShareGPT (.jsonl)` u `OpenAI FT (.jsonl)`).

**Ejemplos reales:**
1. **Recuperar una decisión pasada:**
   ```text
   Usa episodic_memory_export para buscar recuerdos FTS5 sobre "migración webhook stripe idempotencia".
   ```
   *Resultado esperado:* Episodios relevantes con fecha, contexto y lección aprendida.
2. **Exportar dataset de entrenamiento en ShareGPT o Atropos:**
   ```text
   Exporta mi Memoria Episódica con episodic_memory_export en formato sharegpt (.jsonl) y luego en formato atropos (.jsonl) para fine-tuning de nuestro asistente interno.
   ```
   *Resultado esperado:* Archivos `.jsonl` válidos línea por línea, listos para pipelines de entrenamiento o respaldo.

---

### 11.2 RAG Local & RBAC RAG (`rag_memory`)

- **Qué hace:** Indexa tus documentos, bots, PDFs y `SKILL.md` en una memoria semántica local (**RAG**) para responder **con citas exactas de tus propios archivos**. En entornos de equipo o agencia, **RBAC RAG** añade **aislamiento estricto por rol y tenant** (un cliente o departamento jamás ve documentos de otro).
- **Dónde encontrarlo:** Pestaña **RAG & Router** (o herramienta `rag_memory`).

**Ejemplos reales:**
1. **Indexar y consultar manuales propios:**
   ```text
   Usa rag_memory para indexar el resumen de nuestras políticas de garantía y luego respóndeme: "¿Cuántos días tiene el cliente para solicitar devolución?".
   ```
   *Resultado esperado:* Respuesta basada exactamente en el documento indexado con cita de origen.
2. **Aislamiento RBAC por cliente (Agencia):**
   ```text
   Indexa un documento confidencial bajo el rol/tenant "cliente-clinica-nova" y verifica que una consulta desde "cliente-academia-ia" no tenga acceso a ese contenido.
   ```
   *Resultado esperado:* Cero fuga de información entre clientes.

---

### 11.3 Smart Router (`smart_router`)

- **Qué hace:** Clasifica automáticamente cada prompt por **complejidad, tipo de tarea y costo** para recomendar o enrutar al modelo más económico y preciso (por ejemplo, router gratuito `$0` para tareas simples y modelo razonador o potente para arquitectura compleja).
- **Dónde encontrarlo:** Pestaña **RAG & Router** (o herramienta `smart_router`).

**Ejemplos reales:**
1. **Clasificar tarea simple (ahorro máximo):**
   ```text
   Usa smart_router para clasificar: "Convierte esta lista de 5 correos a tabla Markdown".
   ```
   *Resultado esperado:* Ruta recomendada de bajo/cero costo y baja latencia.
2. **Clasificar tarea compleja de ingeniería:**
   ```text
   Usa smart_router para clasificar: "Diseña una arquitectura distribuida de cola de trabajos con lease atómico y recuperación ante fallos".
   ```
   *Resultado esperado:* Clasificación de alta complejidad recomendando modelo de razonamiento/arquitectura.

---

### 11.4 Andromeda Vault AES-256 (`vault_secrets`)

- **Qué hace:** Bóveda local cifrada con **AES-256** para guardar contraseñas, API keys, tokens de bots y credenciales sensibles **sin dejarlas nunca en texto plano** dentro de prompts ni archivos `.env` sueltos.
- **Dónde encontrarlo:** Pestaña **Enterprise & Plan** → sub-pestaña **🔐 Vault AES-256** (o herramienta `vault_secrets`).

**Ejemplos reales:**
1. **Guardar una credencial de integración:**
   ```text
   Guarda en vault_secrets el secreto "telegram_bot_token" con etiqueta "Canal Alertas" y valor "<TOKEN_DEL_BOT>".
   ```
   *Resultado esperado:* Confirmación cifrada en AES-256; al listar, solo se muestran metadatos seguros sin exponer el valor en claro.
2. **Listar y eliminar credenciales vencidas:**
   ```text
   Lista mis entradas en vault_secrets y elimina el secreto de pruebas antiguo cuando ya haya rotado la clave.
   ```
   *Resultado esperado:* Inventario actualizado y borrado seguro por ID numérico válido.

---

### 11.5 Finanzas ROI & P&L (`finance_entry` y `finance_summary`)

- **Qué hace:** Tu **Mission Control Financiero** en tiempo real para registrar ingresos, costos de APIs/cloud/ads y medir **margen neto, ROI y P&L** de tu operación o agencia.
- **Dónde encontrarlo:** Pestaña **Enterprise & Plan** → sub-pestaña **📊 Finanzas ROI & P&L** (o herramientas `finance_entry` y `finance_summary`).

**Ejemplos reales:**
1. **Registrar un ingreso y un gasto:**
   ```text
   Usa finance_entry para registrar un ingreso de $499 concepto "Mensualidad Cliente Clinica Nova" y un costo de $79 concepto "Plan Cloud Hosted 24/7".
   ```
   *Resultado esperado:* Movimientos guardados con fecha y categoría.
2. **Consultar resumen ROI en vivo:**
   ```text
   Consulta finance_summary para ver ingresos totales, gastos, ganancia neta y porcentaje ROI del periodo.
   ```
   *Resultado esperado:* Tabla P&L instantánea lista para exportar o enviar por `/schedule`.

---

### 11.6 Shared Knowledge Graph (`kg_add` y `kg_query`)

- **Qué hace:** Grafo de conocimiento compartido donde todos tus bots, equipos y departamentos publican **decisiones, lecciones aprendidas, entidades y SOPs** conectados entre sí para que la organización entera "recuerde lo mismo".
- **Dónde encontrarlo:** Pestaña **Enterprise & Plan** → sub-pestaña **🕸️ Knowledge Graph** (o herramientas `kg_add` y `kg_query`).

**Ejemplos reales:**
1. **Publicar una decisión estratégica:**
   ```text
   Usa kg_add para publicar la decisión: "Todos los clientes nuevos reciben onboarding de 30 min y garantía de 14 días" en la categoría SOP-Ventas.
   ```
   *Resultado esperado:* Nodo y relaciones añadidos al grafo del equipo.
2. **Consultar políticas antes de responder a un cliente:**
   ```text
   Usa kg_query para buscar todo lo relacionado con "onboarding garantía clientes".
   ```
   *Resultado esperado:* Decisiones y lecciones vinculadas recuperadas al instante.

---

### 11.7 Audit Trail (`audit_log`)

- **Qué hace:** Registro cronológico e inmutable de **eventos críticos** (cambios de licencia, ejecuciones de auditoría, publicaciones, acciones de bots y accesos), ideal para agencias, cumplimiento y depuración.
- **Dónde encontrarlo:** Pestaña **Enterprise & Plan** → sub-pestaña **🎥 Audit Trail** (o herramienta `audit_log`).

**Ejemplos reales:**
1. **Registrar un hito de seguridad:**
   ```text
   Usa audit_log para registrar el evento "auditoria_owasp_completada" con detalle "API v2 aprobada sin hallazgos críticos".
   ```
2. **Revisar trazabilidad reciente:**
   ```text
   Consulta audit_log y muéstrame los últimos 15 eventos registrados en orden cronológico.
   ```

---

### 11.8 Agency Multi-Tenant (Hasta 25 Sub-Licencias)

- **Qué hace:** Con el plan **Agency Multi-Tenant (`$199/mes` o `$165/mes` anual)** operas tu propia plataforma SaaS/agencia de IA para tus clientes:
  - Emite **hasta 25 sub-licencias aisladas** con formato `ANDR-CLIENT-...` (**2 dispositivos por cada cliente**).
  - Incluye **3 instancias Cloud 24/7 aisladas** (instancias adicionales por **\$29/mes** c/u).
  - **5 asientos** para tu equipo interno.
  - **White-Label**, **Audit Trail exportable**, **RBAC RAG** y **Shared Knowledge Graph**.
  - **Rev-Share 80/20** al publicar plugins/skills de pago en **Andromeda Hub Marketplace**.
- **Dónde encontrarlo:** **https://andromeda-os.com/portal** (sección **Agency Multi-Tenant**) y pestaña **Enterprise & Plan** → **🔑 Mi Plan / Licencia**.

**Ejemplos reales:**
1. **Dar de alta a un nuevo cliente de tu agencia:**
   - Entra a `/portal` con tu cuenta Agency → sección **Sub-licencias (`0/25`)** → escribe el nombre del cliente (ej. *Clínica Dental Norte*) → genera su clave `ANDR-CLIENT-...` → envíasela para que active su app (con su propio espacio aislado).
2. **Suspender o reactivar por mora sin afectar a otros clientes:**
   - Desde `/portal`, cambia el estado de esa sub-licencia específica a suspendida; los otros 24 clientes siguen operando con normalidad.

---

### 11.9 Configuración Completa en Settings

En la ventana principal de **Settings** (y en la barra superior / **Enterprise & Plan**), estas son las áreas clave para personalizar ANDROMEDA OS a tu medida:

- **General & Idioma:** idioma global (`ES/EN/PT/FR/DE/ZH/JA`), carpeta de workspace, tema y actualizaciones automáticas (`/api/releases/latest`).
- **Agentes & Launch:** agente/modelo por defecto, permisos de ejecución y política HITL.
- **Voz & Móvil:** motor STT local (`faster-whisper`), voz neural TTS gratuita (`edge-tts` — selecciona tu acento favorito como `Salomé`, `Gonzalo`, `Dalia`, `Álvaro`, `Andrew`, `Aria`), y emparejamiento **Móvil QR**.
- **MCP Servers & Plugins:** servidores MCP `stdio`/`HTTP`, permisos declarados de plugins y compartición de skills.
- **Red & Proxy:** proxy global o proxy BYO específico para Blood Browser (`http://` o `socks5://`).
- **Automatizaciones & Worktrees:** política de hooks, limpieza de workspaces antiguos y preferencias de Git worktrees.
- **Enterprise & Plan (`Vault AES-256`, `Finanzas ROI & P&L`, `Knowledge Graph`, `Audit Trail`, `Mi Plan / Licencia`):** activación de licencia `ANDR-...`, asientos y cambio entre **Modo Local** y **Cloud 24/7**.
- **Cuenta y Privacidad:** historial de sesiones, retención local, diagnóstico y enlaces a políticas (`/privacy`, `/terms`, `/refunds`, `/security`).

---

## 12. 5 Flujos Maestros End-to-End, Tabla Índice de las 55 Herramientas y FAQ

### 12.1 Las 5 Recetas Maestras de Principio a Fin

#### Receta 1 — "Lanzar un Negocio Digital desde Cero en 1 Tarde"
1. **`/grill-me`** → Responde 4 preguntas clave sobre tu nicho, precio y cliente ideal.
2. **`council_debate` (`monetizacion`)** → Valida oferta, precios y unit economics con el CFO escéptico.
3. **`setup_plan`** → Obtén el checklist exacto de cuentas (Shopify/Stripe/Meta/Cloudflare/etc.) y guarda tus credenciales en **`vault_secrets`**.
4. **`super_company`** → Construye tu Super Empresa autónoma con investigación multilingüe y skills.
5. **`generate_slides` + `video_youtube_script`** → Genera tu presentación comercial y tu primer video de adquisición.

#### Receta 2 — "Fábrica de Software Sin Conflictos ni Regresiones"
1. **`/plan`** → Diseña el plan editable de funcionalidades y pruébalo antes de editar código.
2. **`/swarm-scale`** (o **`git_worktrees_create`**) → Aísla backend, frontend y QA en worktrees paralelos sin trabajo duplicado.
3. **`security_audit`** → Audita OWASP Top 10 (SQLi, XSS, secretos, IDOR).
4. **`karpathy_loop`** → Optimiza tests/rendimiento con regla estricta *KEEP / ROLLBACK*.
5. **`/learn` + `/compact`** → Guarda las lecciones en `SKILL.md` y compacta la sesión a Memoria Episódica FTS5.

#### Receta 3 — "Departamento Global de Ciencia e I+D Automatizado"
1. **`research_lab_start`** → Lanza tu tema en `materials-energy`, `planetary-astro`, `oncology-medicine` o `custom-any-topic` consultando arXiv/PubMed/OpenAlex/Europe PMC/ClinicalTrials.
2. **`research_lab_evolve`** → Evoluciona a v2 y v3 para cerrar brechas de evidencia.
3. **`research_lab_deploy`** → Despliega los bots científicos en tu workspace.
4. **`rag_memory` + `kg_add`** → Indexa el dossier con citas y conecta conclusiones al Knowledge Graph.
5. **`/schedule` + `gateway_send`** → Activa vigilancia periódica y recibe resúmenes en Telegram o Slack.

#### Receta 4 — "Blindaje Defensivo de tu Empresa y Repositorios"
1. **`cyber_search_repos`** → Encuentra checklists públicos OWASP / Docker / SAST.
2. **`cyber_ingest_repo`** → Convierte el repo elegido en `SKILL.md` con Ollama local uncensored y borrado automático del clon.
3. **`cyber_team_start` + `cyber_team_deploy`** → Crea tu equipo Blue/AppSec autorizado (marcando alcance autorizado).
4. **`security_audit`** → Ejecuta SAST sobre tus fragmentos/proyectos propios.
5. **`audit_log` + `vault_secrets`** → Rota credenciales encontradas, guárdalas en AES-256 y deja traza inmutable.

#### Receta 5 — "Agencia Autónoma 24/7 con Clientes Multi-Tenant"
1. **Activar plan Agency (`$199/mes`)** → Conecta tu escritorio a **Cloud 24/7** y vincula la **App Móvil PWA** por QR.
2. **Crear sub-licencias en `/portal`** → Emite claves `ANDR-CLIENT-...` (hasta 25 clientes aislados).
3. **`hub_plugins_skills`** → Publica tus skills propias (comandos `/` y `@`) para reutilizarlas en todos los clientes (o monetizar 80/20 en el Hub).
4. **`rag_memory` (RBAC)** → Indexa los manuales de cada cliente con aislamiento estricto por rol/tenant.
5. **`finance_entry` + `finance_summary` + `/schedule`** → Controla ingresos, costos LLM y margen ROI en vivo con reporte diario por WhatsApp/Telegram.

---

### 12.2 Tabla Índice Completa de las 55 Herramientas

| # | Herramienta | Categoría | Qué hace en 1 línea |
| :---: | :--- | :--- | :--- |
| 1 | `blood_browser` | Navegación & Ciencia | Navegador headless (~29 MB RAM): markdown, html, links, tables, extract, eval, screenshot, pdf, daemon CDP. |
| 2 | `web_research` | Navegación & Ciencia | Investigación multilingüe (`ES/EN/ZH-Baidu/FR/DE/JA/PT`) con Blood Browser, Wikipedia, YouTube y PDFs + auto-limpieza. |
| 3 | `research_lab_start` | Navegación & Ciencia | Crea un Laboratorio Científico global multi-país (PubMed, ClinicalTrials, OpenAlex, Europe PMC, arXiv, Crossref). |
| 4 | `research_lab_evolve` | Navegación & Ciencia | Evoluciona un Research Lab existente a la siguiente iteración (v2, v3…). |
| 5 | `research_lab_deploy` | Navegación & Ciencia | Despliega los bots especialistas de un Research Lab en el workspace. |
| 6 | `cyber_search_repos` | Ciberseguridad & AppSec | Busca repositorios públicos de ciberseguridad en GitHub. |
| 7 | `cyber_ingest_repo` | Ciberseguridad & AppSec | Clona temporalmente un repo GitHub, genera `SKILL.md` con Ollama local uncensored y borra el clon. |
| 8 | `cyber_team_start` | Ciberseguridad & AppSec | Crea un equipo defensivo / AppSec / Red-Blue bajo alcance autorizado. |
| 9 | `cyber_team_deploy` | Ciberseguridad & AppSec | Despliega los bots del equipo de ciberseguridad en el workspace. |
| 10 | `security_audit` | Ciberseguridad & AppSec | Auditoría defensiva AppSec/SAST (OWASP Top 10, secretos, SQLi, XSS, IDOR). |
| 11 | `super_company` | Empresas & Bots | Construye una Super Empresa autónoma completa con investigación multilingüe, skills y auto-mejora. |
| 12 | `architect_company` | Empresas & Bots | Diseña organigrama de bots especialistas y sus prompts. |
| 13 | `bot_deploy` | Empresas & Bots | Escribe y despliega bots directamente en el workspace local. |
| 14 | `learn_skills` | Empresas & Bots | Convierte texto, lección o URL en una `SKILL.md` reutilizable. |
| 15 | `hub_plugins_skills` | Empresas & Bots | Lista, instala, publica o resuelve comandos `/` y `@` del Hub de Plugins & Skills. |
| 16 | `openmodel_manage` | Modelos & MCP | Estado, selección, prewarm, test o descarga de Ollama y `FreeLLMAPI Auto-Free` (`0 MB`). |
| 17 | `mcp_connectors` | Modelos & MCP | Lista, registra, prueba o invoca conectores MCP/REST API y gestiona API Keys del Gateway. |
| 18 | `smart_router` | Modelos & MCP | Clasifica un prompt para optimizar costo y selección de modelo. |
| 19 | `token_saver_status` | Modelos & MCP | Estado y ahorro real de tokens del motor Rust `lean-ctx`. |
| 20 | `setup_plan` | Automatización | Genera checklist técnico dinámico de cuentas, APIs y pagos. |
| 21 | `setup_start_hitl` | Automatización | Inicia, consulta, reanuda o detiene una sesión Setup Auto HITL. |
| 22 | `freefall_automate` | Automatización | Estado Freefall y coordinador HITL (`status`, `hitl_status`, `hitl_resume`). |
| 23 | `browser_use_run` | Automatización | Navegación autónoma con fallback instantáneo a Blood Browser. |
| 24 | `cron_schedule` | Automatización | Programa, lista, ejecuta ahora o elimina tareas recurrentes 24/7. |
| 25 | `macro_record` | Automatización | Inicia, detiene o consulta grabación de macros de flujo. |
| 26 | `org_create` | Automatización | Crea un grupo especialista en Org & Swarm. |
| 27 | `org_run_project` | Automatización | Ejecuta proyecto multi-agente paralelo con cola persistente SQLite. |
| 28 | `karpathy_loop` | Automatización | Ejecuta loop de auto-mejora iterativo (`KEEP` / `ROLLBACK`). |
| 29 | `playbooks_sandbox` | Automatización | Lista/ejecuta playbooks y controla el sandbox local aislado. |
| 30 | `council_debate` | Estrategia & Contenido | Debate entre 3 expertos (6 presets: `monetizacion`, `programacion`, `investigacion`, `growth`, `automatizacion`, `redteam`). |
| 31 | `creator_plugin` | Estrategia & Contenido | Crea e instala un micro-plugin/widget interactivo HTML/CSS/JS en el Canvas. |
| 32 | `generate_slides` | Estrategia & Contenido | Genera presentación ejecutiva navegable (Andromeda Slides). |
| 33 | `video_youtube_script` | Estrategia & Contenido | Genera paquete viral de YouTube (títulos, guion, miniatura). |
| 34 | `video_render_mp4` | Estrategia & Contenido | Renderiza video MP4 real con voz neural gratuita y FFmpeg. |
| 35 | `gateway_send` | Estrategia & Contenido | Envía o prueba mensajes omnicanal (WhatsApp, Telegram, Discord, Slack). |
| 36 | `rag_memory` | Enterprise & Memoria | Indexa o consulta la memoria semántica RAG local (y RBAC por tenant/rol). |
| 37 | `vault_secrets` | Enterprise & Memoria | Guarda, lista o elimina secretos cifrados AES-256 en Andromeda Vault. |
| 38 | `finance_entry` | Enterprise & Memoria | Registra ingresos o costos en Mission Control Financiero. |
| 39 | `finance_summary` | Enterprise & Memoria | Resumen financiero ROI y P&L en tiempo real. |
| 40 | `kg_add` | Enterprise & Memoria | Publica una decisión, lección o SOP en el Shared Knowledge Graph. |
| 41 | `kg_query` | Enterprise & Memoria | Consulta el Shared Knowledge Graph del equipo. |
| 42 | `audit_log` | Enterprise & Memoria | Registra o consulta eventos del Audit Trail. |
| 43 | `voice_mobile` | Enterprise & Memoria | Detecta URLs móviles PWA (LAN/Tailscale) y estado de voz STT/TTS. |
| 44 | `set_language` | Enterprise & Memoria | Cambia el idioma global del sistema (`es`, `en`, `pt`, `fr`, `de`, `zh`, `ja`). |
| 45 | `slash_grill_me` | Power Workflows | Hace 4 preguntas clave antes de construir o sintetiza un brief arquitectónico. |
| 46 | `slash_plan` | Power Workflows | Genera un plan editable paso a paso pendiente de aprobación. |
| 47 | `slash_boost` | Power Workflows | Ejecuta ciclo Solve → Verify → Fix con verificación adversarial y score. |
| 48 | `slash_goal` | Power Workflows | Crea y avanza una misión autónoma persistente en SQLite WAL. |
| 49 | `episodic_memory_export` | Enterprise & Memoria | Busca recuerdos episódicos FTS5 o exporta trayectorias RL (`atropos`/`sharegpt`/`openai`). |
| 50 | `git_worktrees_create` | Automatización | Crea o lista Git worktrees paralelos aislados por rol de agente. |
| 51 | `massive_swarm_scale` | Power Workflows | Lanza o consulta el enjambre masivo de 6 etapas (`/swarm-scale`, 5 tablas SQL, cola atómica, work stealing y grader). |

---

### 12.3 FAQ y Solución de Problemas

**1. Windows SmartScreen muestra *"Windows protegió su PC"* al abrir el `.exe`. ¿Es seguro?**  
Sí. Es un aviso habitual de Windows para instaladores recientes descargados directamente. Asegúrate de bajarlo solo desde **https://andromeda-os.com/download**, pulsa **Más información** y luego **Ejecutar de todas formas**.

**2. En macOS dice que no se puede verificar el desarrollador.**  
Haz clic derecho en **ANDROMEDA OS** dentro de **Aplicaciones** → **Abrir** → **Abrir**. Si persiste, usa **Ajustes del Sistema → Privacidad y seguridad → Abrir de todos modos**.

**3. En Linux el `.AppImage` no abre al hacer doble clic.**  
Ejecuta `chmod +x ANDROMEDA-OS-2.1.4.AppImage && ./ANDROMEDA-OS-2.1.4.AppImage`. Si falta FUSE, instala `libfuse2t64` (Ubuntu 24.04) o ejecuta con `--appimage-extract-and-run`.

**4. No me llegó el correo con mi licencia `ANDR-...` o el Magic Link.**  
Revisa carpetas de **Spam**, **Promociones** o **Correo no deseado**. También puedes ir a **https://andromeda-os.com/portal**, ingresar tu correo de compra y pedir un enlace mágico nuevo al instante.

**5. Dice *"Device seat limit reached"* al activar mi licencia.**  
Cada plan tiene un límite de equipos simultáneos (`Community: 1`, `Pro: 2`, `Cloud: 3`, `Agency: 5`, sub-licencia `CLIENT: 2`). Entra a **https://andromeda-os.com/portal**, revoca el dispositivo que ya no uses y vuelve a pulsar **Activar Licencia**.

**6. ¿Qué pasa si mi instancia Cloud 24/7 aparece como `sleeping`?**  
Es el comportamiento normal de ahorro **Sandstorm Auto-Sleep** tras 30 minutos sin tráfico. No perdiste ningún archivo ni memoria: en cuanto abras la app, la PWA móvil o envíes un mensaje a tu bot, **Auto-Wake** la despierta automáticamente. También puedes reiniciarla desde `/portal`.

**7. No tengo GPU dedicada ni mucha RAM. ¿Igual puedo usar ANDROMEDA OS?**  
¡Sí! Selecciona **`freellmapi/auto-free`** (`0 MB` de descarga, `$0`) en **OpenModel & Ollama**, o usa un modelo local ligero como `huihui_ai/qwen2.5-abliterate:3b` (`2.0 GB`, mínimo `4 GB` RAM). Y el navegador **Blood Browser** consume solo ~29 MB RAM.

**8. Cyber Lab rechazó una solicitud con error `HTTP 400`.**  
La compuerta ética bloquea solicitudes ofensivas sin autorización explícita. Reformula tu misión en alcance **defensivo / AppSec / auditoría autorizada** y marca **Confirmo alcance autorizado** al crear equipos.

**9. ¿Cómo revocar el acceso si conecté Cursor, n8n o Python al OpenAI Gateway?**  
Ve a **MCP & APIs**, revoca la API Key correspondiente y cualquier cliente que la intente usar recibirá **`HTTP 401`** de inmediato.

**10. ¿Dónde encuentro políticas legales, changelog, soporte y contacto?**  
Todo está publicado en **https://andromeda-os.com**: `/changelog`, `/contact`, `/security`, `/privacy`, `/terms`, `/refunds`, `/acceptable-use`, `/about` y `/careers`.

---

## 13. Marketplace Certificado (Humanos + Agent-to-Agent · 70/30)

El **ANDROMEDA OS Certified Marketplace** te permite adquirir e instalar en **1 clic** activos revisados y firmados digitalmente, o publicar tus propios desarrollos para cobrar el **70 %** de cada venta (la comisión de Stripe se descuenta del 70 % del developer; ANDROMEDA OS conserva el 30 % íntegro).

- **Tienda pública**: https://andromeda-os.com/marketplace
- **Portal de Developers & Wallet 70/30**: https://andromeda-os.com/creator
- **Perfil oficial certificado**: https://andromeda-os.com/dev/andromeda-labs
- **Discovery A2A (para Agentes IA)**: https://andromeda-os.com/.well-known/andromeda-marketplace.json

### 13.1 Cómo instalar y usar activos desde el harness
1. Abre la pestaña **`Marketplace`** en la barra superior de ANDROMEDA OS.
2. Filtra por categoría (**Skills, Plugins, Super Empresas, Bots, Ciberseguridad, Research Labs, Playbooks**) y por **Gratis** o **Pago Único**.
3. Pulsa **Instalar en 1 clic**: el harness verifica el hash `SHA-256` canónico y la firma digital `HMAC-SHA256` (`andrcert_v1_...`) antes de escribir archivos.
4. Invócalo de inmediato en el **Guía Maestro**, el **Popup Flotante** o la **App Móvil PWA** con su `/comando` o `@trigger`.

### 13.2 Ejemplos reales (copiar y pegar)
- **Skill gratuita (`b2b-sales-closer`)**: `Marketplace → b2b-sales-closer → Instalar en 1 clic → /b2b-closer redacta secuencia de 4 emails en frío para SaaS B2B`
- **Super Empresa llave en mano (`super-clinica-whatsapp`, \$99 pago único)**: compra en web o desde el harness, sincroniza tu email/token e instala organigrama + bots + guías en 1 clic.
- **Publicar y retirar ganancias**: en `/creator` solicita verificación, sube tu activo (escáner SAST + anti-prompt-injection + revisión manual) y retira desde **\$50 USD** (tras 14 días de reserva anti-contracargo) vía **PayPal**, **Transferencia Bancaria**, **`USDC`** o **`USDT`**.

---

## 14. Creación de Apps (`ANDROMEDA App Factory`), Agentes Móviles, Motion Studio y Outcome Engine

El módulo **`Creación de Apps`** cierra el ciclo completo de negocio móvil con **tecnología 100 % nativa de ANDROMEDA OS**:

### 14.1 Los 5 pilares integrados
1. **Radar Global & Arbitraje Legal**: escanea Apple App Store Charts en **EE. UU., Europa, Asia (China/Japón/Corea) y LATAM**, filtra mega-publishers, lista **22 fuentes de inteligencia** (incluyendo TrustMRR, AppMagic, AppTweak, Appfigures, GetAppNiche, Bloxks, Appark, Diandian, Qimai, Chandashi, game-i, Sensor Tower, Apptopia y Similarweb), acepta **importación CSV/JSON** y genera un Blueprint de diferenciación 100 % original (5 brechas 1★ a superar + localización).
2. **Minería de Dolores en Foros**: busca en vivo en **Hacker News**, **GitHub Issues** y **Reddit** (degradación limpia ante límites), puntúa cada dolor por rentabilidad y lo convierte en app con **1 clic**.
3. **Arquitecto Financiero por Meta (`\$/mes` y `\$/año`)**: calcula Unit Economics exactos (precio sugerido, usuarios pagos, churn, trials, LTV, CAC máximo y mes de equilibrio) + 3 conceptos y roadmap de 90 días.
4. **Fábrica Multi-Plataforma + `Andromeda Open APIs Directory` (`34` APIs) + `Andromeda API Synthesizer`**: genera proyectos reales en **`Andromeda iOS Native Builder`** (Swift/SwiftUI), **Expo React Native**, **Flutter** y **PWA Web**; además el sintetizador API oculta automáticamente cookies/tokens/passwords (`[REDACTED_BY_ANDROMEDA]`) y produce clientes tipados TS/Python o tools MCP.
5. **`Andromeda Mobile Agents`, `Andromeda Motion Studio` y `Andromeda Outcome Engine`**: planes QA determinísticos para Android/iOS (`steps.json`), escenas de anuncio 9:16 + render MP4 real con FFmpeg/voz neural, y metas medibles MRR conectadas a **Super Empresas** y **Memoria Episódica FTS5**.

### 14.2 Ejemplos listos para probar desde Guía Maestro o Popup Flotante
- `Escanea las apps ganadoras de EE. UU., China y Japón y adáptame una para LATAM`
- `Busca dolores rentables en foros para clínicas dentales`
- `Quiero ganar 5000 USD al mes con una app móvil, hazme el plan financiero`
- `Genera un anuncio en Andromeda Motion Studio para finflow-latam`
- `Revisa mis metas MRR en Outcome Engine y planifica el siguiente sprint`

### 14.3 Herramientas #52–#55 añadidas al Guía Maestro Omni (`55` herramientas totales)
| # | Herramienta | Categoría | Qué ejecuta |
|---:|---|---|---|
| 52 | `marketplace_store` | Empresas & Bots | Descubre, inspecciona, instala/desinstala activos certificados (Humanos + A2A) |
| 53 | `app_factory` | Empresas & Bots | Radar global, arbitraje, foros, plan financiero, Open APIs, API Synthesizer y scaffold |
| 54 | `mobile_device_agent` | Automatización | Andromeda Mobile Agents (QA móvil) y Andromeda Motion Studio (anuncios MP4) |
| 55 | `outcome_engine` | Enterprise & Memoria | Metas MRR, registro de experimentos `worked`/`failed` y planificación de sprint |

---

*ANDROMEDA OS v2.1.6 · Guía Práctica para Clientes · Actualizaciones verificadas en https://andromeda-os.com/download.*


---

## 15. Grabar y Enseñar Tarea (1 Clic) — Automatizaciones 24/7 desde Popup y Móvil

**Teach-a-Task** permite mostrarle una tarea visual a ANDROMEDA OS **una sola vez** desde el **Popup Flotante** (esquina inferior derecha/izquierda) o desde la **PWA Móvil (`/mobile`)**, y convertirla automáticamente en:
- `workflow.json` determinístico y parametrizado (`downloads/andromeda_teach_tasks/<slug>/workflow.json`).
- `SKILL.md` reutilizable permanentemente (`~/.andromeda/skills/teach-<slug>/SKILL.md`).
- **Auto-redacción de secretos** (`[REDACTED_BY_ANDROMEDA]`) en cualquier contraseña, cookie, token o header `Authorization`.
- **Compuerta anti-SSRF** que bloquea IPs privadas/internas y `localhost`.
- **Pausas HITL 2FA** reales (`paused_hitl`) con reanudación en 1 clic (`POST /teach-task/resume`).
- **Daemon 24/7** (`TEACH_TASK_DAEMON`) que re-ejecuta la tarea según la frecuencia elegida (`1h`, `6h`, `24h`, `168h`).

### Ejemplo Difícil 1 — Monitor 24/7 de Apps Ganadoras y Foros
1. Pulsa **Grabar y Enseñar Tarea (1 clic)** en el Popup Flotante o en `/mobile`.
2. Nombre: `Monitor Apps US & HN` · URL inicial: `https://itunes.apple.com/us/rss/topfreeapplications/limit=5/json`.
3. Añade pasos: `extract` (`json:feed.entry`), `assert` (`min_length: 1`), `navigate` (`https://hn.algolia.com/api/v1/search?query=SaaS`), `extract` (`json:hits`), `assert` (`contains: SaaS`).
4. Frecuencia: **Cada 6h** → **Guardar 24/7 + SKILL.md** → **Ejecutar**. Resultado: **6/6 PASS** con datos reales y sin consumir tokens en nube.

### Ejemplo Difícil 2 — Flujo CRM B2B con Secretos Ocultos y Checkpoint HITL 2FA
1. Graba los pasos: `navigate` al portal, `type` en campo `password` (el motor guarda `[REDACTED_BY_ANDROMEDA]`, nunca la clave real), `hitl_pause` (`Aprobar 2FA CRM`), `extract` y `assert`.
2. Al pulsar **Ejecutar**, la tarea avanza hasta el paso 4 y se pausa con estado **`paused_hitl`**.
3. Tras aprobar tu 2FA, pulsa **Aprobar HITL y Continuar** para terminar los pasos restantes (**6/6 PASS**).

---

## 16. Comparativa Benchmark — ANDROMEDA OS vs Grok Bot vs Meta Muse vs OpenClaw vs Orca vs Hermes

| Capacidad | **ANDROMEDA OS** | Grok Bot (xAI) | Meta Muse | OpenClaw | Orca | Hermes |
|---|---|---|---|---|---|---|
| Arquitectura y Despliegue | **✓ App 3 SO + Cloud 24/7 1-clic + PWA** | ◐ Cloud VM (sin app local) | ◐ VM en nube (Sentinel) | ✕ CLI / Docker / SSH | ◐ Desktop código | ✕ CLI / servidor |
| Enseñar Tarea Visual (1 clic → 24/7) | **✓ Popup + Móvil PWA → SKILL.md + HITL ($0 local)** | ✓ Teach a Task (pool pago) | ◐ Flujos guiados nube | ✕ Scripts manuales | ✕ No incluido | ✕ Scripts CLI |
| Super Empresas + Enjambre 6 Etapas | **✓ 1,000 agentes + auto-mejora 24/7** | ◐ Bots paralelos nube | ✕ Asistente individual | ✕ Agente individual | ◐ Worktrees código | ✕ Agente CLI |
| App Factory, QA Móvil, Ads MP4 & Outcomes | **✓ 22 fuentes + iOS/Expo/Flutter + MP4 + MRR** | ✕ No incluido | ✕ No incluido | ✕ No incluido | ✕ Solo código | ✕ No incluido |
| Research Lab + Cyber Lab Autorizado | **✓ PubMed/arXiv/OpenAlex/Baidu + ético** | ✕ No incluido | ✕ No incluido | ✕ No incluido | ✕ No incluido | ✕ No incluido |
| Modelos $0 Ollama + Uncensored + Consejo 3-LLM | **✓ Sin ataduras (local + BYOK)** | ✕ Solo modelos xAI | ✕ Solo modelos Meta | ◐ BYOK/CLI manual | ✕ Suscripciones pagas | ◐ BYOK/CLI manual |
| Compresión Rust lean-ctx (60–95% tokens) | **✓ Binario nativo incluido** | ✕ No incluido | ✕ No incluido | ✕ No incluido | ✕ No incluido | ✕ No incluido |
| Navegador Ligero & Estación Visual | **✓ Blood Browser (~29 MB) + noVNC + HITL** | ✓ Navegador nube visual | ✓ Navegador VM segura | ◐ Playwright pesado | ✕ Solo IDE/terminal | ◐ Navegador CLI |
| Control Móvil PWA HTTPS con Voz | **✓ Voz ES/EN + Grabar Tarea + 55 tools** | ◐ Chat/app X | ◐ WhatsApp / llamadas | ◐ Telegram texto | ◐ Aprobación PRs | ◐ Telegram texto |
| Memoria Episódica FTS5 + Export RL | **✓ Atropos / ShareGPT / OpenAI** | ◐ Memoria nube cerrada | ◐ Memoria nube cerrada | ◐ Básica | ✕ No incluido | ✓ Atropos nativo |
| Git Worktrees Paralelos Multi-Agente | **✓ Merge seguro + Diff UI** | ◐ Origin básico | ✕ No incluido | ✕ No nativo | ✓ Nativo excelente | ✕ No nativo |
| Marketplace Certificado 70/30 (Humano + A2A) | **✓ 14 activos + SAST 100/100** | ✕ No incluido | ✕ No incluido | ◐ Plugins comunidad | ◐ Extensiones | ✕ No incluido |
| Bóveda AES-256 & Propiedad de Datos | **✓ 100% local/VPS + redacción** | ◐ Nube xAI | ✓ Sentinel + nube Meta | ✓ Local (sin vault UI) | ✓ Local código | ✓ Local (sin vault UI) |
| Precio Entrada con Automatización 24/7 | **✓ $0 local / $29 Pro / $79 Cloud** | ✕ $30–$200/mes (pool) | ◐ $20–$100/mes (cuota) | ✓ $0 OSS (sin UI/Cloud) | ◐ Gratis + subs código | ✓ $0 OSS (sin UI/Cloud) |

> *Nota: Comparativa basada en documentación pública, precios oficiales y repositorios GitHub verificados a enero de 2027.*

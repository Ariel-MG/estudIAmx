# Investigación: Hosting en AWS (2025–2026) y conexión segura a LLM local (`silver-moose`)

> **Propósito**: Evaluar contra fuentes oficiales primarias las opciones vigentes de AWS (incluyendo el nuevo AWS Free Tier 2025–2026 y planes *flat-rate*) para desplegar el MVP de `estudIAmx` (**React + TypeScript Vite PWA** + **FastAPI Python** + **Supabase** + **LLM local en `silver-moose` / fallback Gemini**), analizar cómo conectar de forma segura el backend en la nube con `silver-moose` (RTX A4000 16 GB, Linux/CachyOS, Tailscale) y comparar frente a **Cloudflare Pages + Fly.io / Railway** para un equipo de **1 desarrollador**.

---

## 1. AWS Free Tier y hosting Full-Stack (2025–2026)

### 1.1 El nuevo AWS Free Tier (renovado el 15 de julio de 2025)

El 15 de julio de 2025 AWS reemplazó el modelo clásico de 12 meses para cuentas nuevas por un esquema basado en **créditos + plan gratuito protegido**, manteniendo intacta la capa **Always Free**:

- **Free Account Plan (hasta $200 USD en créditos)**:
  - **$100 USD** otorgados automáticamente al crear la cuenta.
  - Hasta **$100 USD adicionales** al completar actividades guiadas en la consola (EC2, RDS, Bedrock, Lambda, AWS Budgets).
  - **Vigencia**: **6 meses** desde el registro o hasta agotar los créditos, lo que ocurra primero.
  - **Sin cobros sorpresa**: mientras la cuenta permanezca en el *Free account plan*, AWS bloquea cargos fuera de crédito hasta que el usuario cambie manualmente al *Paid plan*.
- **Always Free (>30 servicios)**: cuotas mensuales permanentes que **no expiran** al terminar los 6 meses ni los créditos (ej. AWS Lambda, Amazon CloudFront, Amazon DynamoDB).

*Fuentes primarias*:
- [AWS News Blog — AWS Free Tier update (July 15, 2025)](https://aws.amazon.com/blogs/aws/aws-free-tier-update-new-customers-can-get-started-and-explore-aws-with-up-to-200-in-credits/)
- [AWS Free Tier (página oficial)](https://aws.amazon.com/free/)

---

### 1.2 Oferta de AWS posicionada frente a Vercel y Cloudflare

AWS no lanzó un único PaaS monolítico para Python + Vite, pero sí renovó dos piezas clave que compiten directamente con Vercel y Cloudflare en precio predecible y experiencia de despliegue:

1. **Amazon CloudFront Flat-Rate Pricing Plans** *(competidor directo de Cloudflare)*:
   - Modelo de tarifa plana mensual **sin cargos por excedente** que agrupa CDN CloudFront, AWS WAF, protección DDoS, Route 53 DNS, logs y créditos de almacenamiento S3.
   - **Plan Free ($0/mes)**: incluye hasta **1 millón de solicitudes** y **100 GB de transferencia/mes**.
   - Escalones pagos: **Pro ($15/mes)**, **Business ($200/mes)**, **Premium (desde $1,000/mes)**.
   - Ideal para alojar un **Vite PWA estático** en **S3 + CloudFront** con costo $0/mes incluso después de que venzan los créditos.
   - *Fuente*: [Amazon CloudFront Pricing](https://aws.amazon.com/cloudfront/pricing/)

2. **AWS Amplify Hosting** *(competidor directo de Vercel para frontend)*:
   - Conecta con GitHub/GitLab para CI/CD automático en cada `git push`, previews por PR, SSL automático y reglas de rewrite para SPAs/PWAs.
   - **Plan Basic ($0/mes)** / cuota gratuita mensual: **1,000 minutos de build/mes**, **15 GB de transferencia/mes** y **5 GB de almacenamiento/mes** (diseñado para pausar recursos en el plan gratuito en lugar de generar sobrecargos inesperados).
   - Tarifas *pay-as-you-go* al superar cuota: ~$0.01/min de build, ~$0.15/GB servido, ~$0.023/GB-mes almacenado.
   - **Limitación clave para `estudIAmx`**: Amplify Hosting sobresale para el **frontend Vite PWA**, pero Amplify Gen 2 está centrado en backends TypeScript/Node (AppSync/Lambda); **no** despliega de forma nativa un contenedor o servidor **FastAPI (Python)**. El backend Python debe ir en otro servicio (Lambda, App Runner o Lightsail).
   - *Fuente*: [AWS Amplify Pricing](https://aws.amazon.com/amplify/pricing/)

---

### 1.3 Opciones de AWS para el backend FastAPI (Python)

| Servicio AWS | Cómo corre FastAPI | Always Free | Timeout HTTP / Streaming | Costo mensual post-créditos (1–50 usuarios) | Costo mensual escalando (~500–2,000 usuarios) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **AWS Lambda + Function URL** *(con AWS Lambda Web Adapter)* | Uvicorn envuelto con la capa oficial `AWS Lambda Web Adapter` (`RESPONSE_STREAM`). | **Sí**: 1M req/mes + 400,000 GB-s/mes. | **Hasta 15 min (900 s)** con Response Streaming (primeros 6 MB/req gratis). API Gateway REST con streaming también llega a 15 min; sin streaming queda en **29 s**. | **~$0 USD/mes** (cabe holgadamente en Always Free). | **~$2–$15 USD/mes** (según duración de inferencia LLM esperando I/O). |
| **AWS App Runner** | Contenedor Docker estándar (`uvicorn main:app`), deploy desde ECR o GitHub. | **No** (solo cubierto por créditos iniciales de 6 meses). | **120 s duros totales** (no configurable; corta incluso SSE a los 2 min con `504`). | **~$5–$10 USD/mes** (instancia idle: `$0.007/GB-h` ≈ $5.11/mes en 1 GB RAM + `$0.064/vCPU-h` solo al procesar requests). | **~$15–$45 USD/mes** (1–2 instancias activas en picos). |
| **Amazon Lightsail (VPS)** | VPS Linux con Docker/systemd + Caddy/Nginx + Uvicorn. | **No** (cubierto por créditos iniciales). | **Sin tope de plataforma** (lo configuras en Caddy/Nginx). | **$5–$7 USD/mes** (Linux IPv4: 0.5 GB–1 GB RAM, 2 vCPU, 20–40 GB SSD, 1–2 TB transfer; IPv6-only desde $3.50/mes). | **$12–$24 USD/mes** (2–4 GB RAM, 2 vCPU). |
| **Amazon Lightsail Containers** | Contenedor Docker gestionado (sin administrar OS). | **No**. | Proxy gestionado con tope de carga; menos flexible que VPS. | **$7–$10 USD/mes** (Nano 512 MB / Micro 1 GB, 500 GB transfer). | **$15–$40 USD/mes** (Small/Medium). |

*Notas técnicas y fuentes primarias*:
- **AWS Lambda**: cobra por duración total *wall-clock* (incluyendo el tiempo esperando respuesta de `silver-moose` o Gemini), pero con 256–512 MB RAM y 400,000 GB-s gratis al mes equivale a **~800,000–1,600,000 segundos/mes** gratis (~220–440 horas de espera de I/O). Ver [AWS Lambda Pricing](https://aws.amazon.com/lambda/pricing/), [Lambda Response Streaming](https://docs.aws.amazon.com/lambda/latest/dg/configuration-response-streaming.html) y [AWS Lambda Web Adapter (GitHub)](https://github.com/awslabs/aws-lambda-web-adapter).
- **API Gateway**: el límite clásico síncrono es **29 s**; con Response Streaming en REST APIs se extiende hasta **15 min**. Ver [API Gateway Quotas](https://docs.aws.amazon.com/apigateway/latest/developerguide/limits.html).
- **AWS App Runner**: `$0.007/GB-hora` provisioned + `$0.064/vCPU-hora` active (mínimo 1 min por activación), timeout duro de **120 s**. Ver [AWS App Runner Pricing](https://aws.amazon.com/apprunner/pricing/) y [App Runner Quotas](https://docs.aws.amazon.com/apprunner/latest/dg/quotas.html).
- **Amazon Lightsail**: ver [Amazon Lightsail Pricing](https://aws.amazon.com/lightsail/pricing/).

---

## 2. Conectar el backend en AWS con el servidor LLM local (`silver-moose`)

`silver-moose` (NVIDIA RTX A4000 16 GB VRAM, Linux/CachyOS, ya en Tailscale) corre el microservicio de inferencia local (ej. vLLM / Ollama / llama.cpp). Existen **tres patrones** para que FastAPI en la nube le envíe peticiones de forma segura:

### 2.1 Comparativa de patrones de conectividad

| Patrón | Cómo funciona | Seguridad | Latencia / Estabilidad | Compatibilidad con backends AWS |
| :--- | :--- | :--- | :--- | :--- |
| **1. Tailscale privado (nativo o *userspace networking*)** | El backend se une a tu tailnet con una *ephemeral auth key* (`TAILSCALE_AUTHKEY`). En VPS (Lightsail/EC2) usa `/dev/net/tun` nativo; en Lambda/App Runner/Fargate usa `tailscaled --tun=userspace-networking` como proxy local SOCKS5/HTTP (`localhost:1055`). FastAPI (`httpx`) llama a `http://silver-moose:<puerto>`. | **Máxima**: `silver-moose` **nunca** se expone a internet público. Tráfico cifrado punto a punto WireGuard + ACLs de Tailscale restringidas a un único puerto. | Baja latencia (conexión directa P2P cuando NAT traversal funciona, o DERP). En **Lambda** penaliza el *cold start* (+2–5 s levantando `tailscaled`). En **Lightsail / App Runner / Fly.io** el túnel permanece vivo. | **Lightsail / EC2**: nativo (trivial). **App Runner / ECS Fargate**: *userspace* embebido o sidecar. **Lambda**: viable pero incómodo en cold starts. |
| **2. Cloudflare Tunnel (`cloudflared`) + Cloudflare Access** | `cloudflared` corre en `silver-moose` (solo tráfico saliente, sin abrir puertos en el router) y publica el servicio en un subdominio propio (`llm.tudominio.com`). **Cloudflare Access** exige headers `CF-Access-Client-Id` y `CF-Access-Client-Secret` (**Service Token**, hasta 50 gratis en Zero Trust Free). | **Alta**: aunque el hostname es público, Cloudflare bloquea en el edge toda petición sin el Service Token antes de tocar `silver-moose`. Conviene sumar un Bearer token interno en FastAPI/LLM. | Muy estable y cero configuración de red en el backend (es un `POST https://...` normal). **Límite crítico**: timeout fijo de **100 s (Error 524)** en planes Free/Pro/Business. | **Universal**: funciona idéntico desde Lambda, App Runner, Lightsail, Fly.io o Railway sin instalar nada en el contenedor. |
| **3. Tailscale Funnel** | `tailscale funnel` expone `silver-moose` en `https://silver-moose.<tailnet>.ts.net` (solo puertos públicos `443`, `8443` o `10000`) con TLS automático vía relays de Tailscale. | **Media / requiere endurecimiento**: expone el endpoint al **internet público** (sin Cloudflare Access delante). Obliga a poner un reverse proxy con Bearer token fuerte y rate limiting frente a Ollama/vLLM. | Pasa siempre por relays públicos de Funnel (ancho de banda limitado no configurable). Sin timeout fijo de 100 s como Cloudflare, pero más frágil para tráfico sostenido. | **Universal**: `POST https://...` normal desde cualquier backend. |

*Fuentes primarias*:
- [Tailscale Docs — Userspace networking mode (containers & serverless)](https://tailscale.com/kb/1112/userspace-networking)
- [Tailscale Docs — Tailscale on AWS Lambda / App Runner / Serverless](https://tailscale.com/kb/1107/heroku) y [Tailscale Funnel](https://tailscale.com/kb/1223/funnel)
- [Cloudflare Docs — Cloudflare Tunnel](https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/), [Service Tokens](https://developers.cloudflare.com/cloudflare-one/identity/service-tokens/) y [Error 524 / 100s timeout](https://developers.cloudflare.com/support/troubleshooting/http-status-codes/cloudflare-5xx-errors/error-524/)

---

### 2.2 Impacto de timeouts en inferencia LLM y consultas sobre PDFs

Para `estudIAmx` habrá dos flujos pesados: **(a) chat / explicación streaming con MaIA** y **(b) procesamiento / extracción / RAG sobre PDFs de guías oficiales**.

| Capa / Servicio | Timeout relevante | Implicación práctica para LLM y PDFs |
| :--- | :--- | :--- |
| **API Gateway (sin streaming)** | **29 s** | Insuficiente si `silver-moose` tarda >29 s en cargar modelo o procesar un prompt largo. **Evitar** para endpoints LLM sin streaming. |
| **Lambda Function URL / API Gateway (con streaming)** | **15 min (900 s)** | Sobra para streaming de tokens y consultas RAG largas. Requiere `AWS Lambda Web Adapter` para FastAPI. |
| **AWS App Runner** | **120 s totales (duro)** | Suficiente para respuestas LLM normales (10–45 s), pero **corta** sesiones SSE o procesos de PDF que pasen de 2 min. |
| **Cloudflare Tunnel (Free/Pro/Business)** | **100 s (Error 524)** | Si `silver-moose` tarda >100 s en emitir respuesta HTTP (ej. ingesta/OCR de un PDF grande de forma síncrona), Cloudflare corta la conexión. Solución: usar **streaming** para chat (TTFT <5 s) y **jobs asíncronos** (`202 Accepted` + polling/Supabase Realtime) para ingesta de PDFs. |
| **Fly.io Proxy** | **60 s de inactividad (idle)** | Se reinicia con cada chunk enviado. Basta enviar un heartbeat SSE (`: ping\n\n`) cada 15–25 s mientras `silver-moose` piensa. |
| **Railway Proxy** | **5 min idle / 15 min tope SSE** | Muy holgado para inferencia LLM y streaming. |
| **AWS Lightsail VPS (Caddy/Nginx)** | **Configurable** | Control total; ideal si prefieres cero límites arbitrarios de proxy. |

*Fuentes primarias*:
- [Fly.io Docs — Fly Proxy / HTTP limits](https://fly.io/docs/reference/fly-proxy/)
- [Railway Docs — Public Networking & SSE limits](https://docs.railway.com/guides/public-networking)

---

## 3. Comparativa y recomendación para 1 desarrollador

Stack objetivo de `estudIAmx`: **Vite PWA (React + TS)** + **FastAPI (Python)** + **Supabase** + **`silver-moose` (LLM local) / fallback Gemini**.

### 3.1 AWS vs. Cloudflare Pages + Fly.io / Railway

| Criterio | AWS: Amplify / CloudFront + Lambda Web Adapter | AWS: Amplify / CloudFront + Lightsail VPS ($5–$7) | Cloudflare Pages + Fly.io | Cloudflare Pages + Railway |
| :--- | :--- | :--- | :--- | :--- |
| **Frontend (Vite PWA)** | Amplify Basic ($0, 15 GB/mes) o CloudFront Free ($0, 100 GB/mes). | Igual. | **Cloudflare Pages ($0)**: **ancho de banda ilimitado**, 500 builds/mes, deploys instantáneos. | Igual (o sitio estático gratis en Railway). |
| **Backend FastAPI** | Lambda Always Free ($0/mes). Requiere empaquetar `Lambda Web Adapter` + IAM + SAM/Terraform. | VPS Linux ($5–$7/mes). Docker + Caddy + Uvicorn. | Fly Machines: **$5/mes incluidos gratis** (con tarjeta), auto-stop a cero (`~$2.19–$6.70/mes` si está 24/7). | **Free ($0, $5 créditos con sleep)** o **Hobby ($5/mes con $5 créditos)**, deploy directo desde GitHub. |
| **Conexión a `silver-moose`** | Cloudflare Tunnel + Service Token (lo más limpio en Lambda; evita Tailscale en cold start). | **Tailscale nativo** en el VPS (cero exposición pública, 2 min de setup). | **Tailscale userspace** en el contenedor Fly (siempre vivo mientras la máquina corre) o Cloudflare Tunnel. | **Tailscale userspace** o Cloudflare Tunnel + Service Token. |
| **Costo MVP (1–50 usuarios)** | **$0/mes** (permanente en Always Free). | **$0/mes** primeros 6 meses (con créditos AWS); luego **$5–$7/mes**. | **$0/mes** (dentro de los $5 de cuota Free con auto-stop). | **$0/mes** (con sleep) o **$5/mes** (Hobby sin sleep). |
| **Costo escala (~500–2,000 usuarios)** | **~$2–$15/mes** (backend) + $0–$15/mes (frontend). | **$12–$24/mes** (backend) + $0–$15/mes (frontend). | **~$7–$15/mes** (backend) + **$0/mes** (CF Pages). | **~$10–$25/mes** (backend) + **$0/mes** (CF Pages). |
| **Carga operativa (1 dev)** | **Alta** (IAM, SAM/CDK, capas Lambda, depuración serverless). | **Media** (administrar un VPS Linux simple + actualizaciones). | **Baja** (`fly deploy`, Dockerfile estándar, logs claros). | **Muy baja** (git push y listo, sin administrar infra). |

*Fuentes primarias*:
- [Cloudflare Pages Limits & Pricing](https://developers.cloudflare.com/pages/platform/limits/)
- [Fly.io Pricing](https://fly.io/docs/about/pricing/)
- [Railway Pricing](https://railway.com/pricing)

---

### 3.2 Recomendación concreta para `estudIAmx` (1 desarrollador)

1. **Opción recomendada por velocidad y simplicidad (MVP → primeros cientos de usuarios): Cloudflare Pages + Railway (o Fly.io)**
   - **Frontend**: **Cloudflare Pages ($0/mes)** — ancho de banda ilimitado, cero riesgo de factura por tráfico viral de estudiantes, soporte impecable para Vite PWA.
   - **Backend FastAPI**:
     - **Railway** si priorizas cero fricción (git push, $0 en Free con sleep o $5/mes en Hobby sin sleep, timeout SSE de 5–15 min).
     - **Fly.io** si prefieres **auto-stop/auto-start** con $5/mes gratuitos (costo real ~$0/mes en MVP) y control fino con `Dockerfile`.
   - **Conexión a `silver-moose`**:
     - Si ya tienes dominio en Cloudflare: **Cloudflare Tunnel + Cloudflare Access (Service Token)** — cero configuración de VPN en el contenedor, funciona igual si mañana migras el backend a AWS, y maneja el fallback automático a Gemini si `silver-moose` está apagado o responde con timeout.
     - Si prefieres mantener `silver-moose` 100% fuera de internet público: **Tailscale en modo userspace** dentro del contenedor de Fly.io/Railway (con *ephemeral auth key* y ACL estricta al puerto del LLM).

2. **Mejor opción si decides irte 100% a AWS** (por ejemplo, para aprovechar los **$200 USD de créditos de 6 meses**):
   - **Frontend**: **AWS Amplify Hosting** (plan Basic $0/mes) o **S3 + CloudFront Flat-Rate Free ($0/mes)**.
   - **Backend FastAPI**: **Amazon Lightsail VPS ($5–$7/mes, cubierto por créditos los primeros 6 meses)** mejor que App Runner o Lambda:
     - Permite instalar **Tailscale nativo** en 2 minutos para hablar directo con `silver-moose` sin exponer nada a internet.
     - Evita el **timeout duro de 120 s de App Runner** y la complejidad de **Lambda Web Adapter + cold starts**.
   - *(Solo elegir **Lambda + Web Adapter** si el objetivo estricto es mantener **$0/mes permanentes** después de los 6 meses y aceptas mayor complejidad de empaquetado + Cloudflare Tunnel).*

3. **Regla de arquitectura obligatoria para `silver-moose` (en cualquier nube)**:
   - Usar **streaming SSE** para respuestas de MaIA (evita timeouts de 60–100 s en proxies) y **procesamiento asíncrono** para ingesta/extracción de PDFs grandes.
   - Implementar un **circuit breaker / timeout corto de conexión** (ej. 3–5 s de connect timeout) en FastAPI hacia `silver-moose`: si el servidor local está apagado, reiniciando o saturado, hacer **fallback automático a Gemini API** de forma transparente para el estudiante.

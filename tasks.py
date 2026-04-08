"""
Task definitions and scenarios for AI Incident Commander.

3 difficulty levels × 3 scenarios each = 9 total scenarios.
Each scenario includes logs, system status, investigation data, and grading parameters.
"""

# ──────────────────────────────────────────────────────────────────────────────
#  TASK METADATA
# ──────────────────────────────────────────────────────────────────────────────

TASKS = {
    "easy": {
        "name": "service_identification",
        "description": "Identify which service crashed from production logs",
        "max_steps": 3,
    },
    "medium": {
        "name": "root_cause_analysis",
        "description": "Find the root cause of a cascading failure",
        "max_steps": 5,
    },
    "hard": {
        "name": "full_incident_response",
        "description": "Complete incident response: root cause, affected services, mitigation, status update",
        "max_steps": 7,
    },
}

# ──────────────────────────────────────────────────────────────────────────────
#  EASY SCENARIOS — Identify which service crashed
# ──────────────────────────────────────────────────────────────────────────────

EASY_SCENARIOS = [
    {
        "id": "easy_1",
        "logs": (
            "[2024-03-15 03:42:09] INFO  api-gateway     : Incoming request GET /api/v1/users/profile\n"
            "[2024-03-15 03:42:09] INFO  api-gateway     : Routing to user-service at port 8001\n"
            "[2024-03-15 03:42:10] INFO  user-service    : Processing request, fetching from DB\n"
            "[2024-03-15 03:42:11] ERROR user-service    : psycopg2.OperationalError - FATAL: remaining connection slots reserved\n"
            "[2024-03-15 03:42:11] ERROR user-service    : Database connection pool exhausted (max=100, active=100)\n"
            "[2024-03-15 03:42:12] FATAL user-service    : Unhandled exception — service terminated (exit code 1)\n"
            "[2024-03-15 03:42:12] ERROR api-gateway     : 503 Service Unavailable — upstream user-service not responding\n"
            "[2024-03-15 03:42:13] INFO  alert-manager   : PagerDuty P1 alert triggered for on-call engineer\n"
            "[2024-03-15 03:42:13] INFO  payment-service : Operating normally\n"
            "[2024-03-15 03:42:13] INFO  auth-service    : Operating normally\n"
        ),
        "system_status": {
            "api-gateway": "degraded",
            "user-service": "DOWN",
            "payment-service": "healthy",
            "auth-service": "healthy",
            "database": "healthy",
            "cache": "healthy",
        },
        "question": (
            "🚨 Production Alert!\n\n"
            "A service has crashed. Based on the logs above, which service has gone DOWN?\n"
            "Provide your diagnosis identifying the crashed service and why it crashed."
        ),
        "root_cause_service": "user-service",
        "investigation_data": {
            "api-gateway": "Request logs show 503 responses starting at 03:42:12. Upstream health check for user-service failing. All other upstreams (auth-service, payment-service) responding normally. No configuration changes in last 24h.",
            "user-service": "Process crashed at 03:42:12 with exit code 1. Last 5 errors all psycopg2.OperationalError: connection pool exhausted (100/100 slots). Thread dump: 100 threads blocked on pool.getconn(). Connection leak suspected — connections not returned to pool. Last deploy: 2h ago (v3.2.1 added retry logic to /profile endpoint without releasing connections on retry).",
            "payment-service": "All green. 0 errors in last hour. P99 latency: 45ms. Processing 120 tx/min.",
            "auth-service": "Healthy. 0 errors. JWT validation running normally.",
            "database": "PostgreSQL running normally. CPU: 23%, Memory: 4.2GB/16GB. Active connections: 240/500. Slow query log: empty.",
            "cache": "Redis healthy. Memory: 1.2GB/8GB. Hit rate: 94%. No evictions.",
        },
    },
    {
        "id": "easy_2",
        "logs": (
            "[2024-03-15 03:42:09] INFO  api-gateway     : Incoming request POST /api/v1/auth/login\n"
            "[2024-03-15 03:42:09] INFO  api-gateway     : Routing to auth-service at port 8002\n"
            "[2024-03-15 03:42:10] ERROR auth-service    : Failed to write audit log: OSError — No space left on device\n"
            "[2024-03-15 03:42:10] ERROR auth-service    : Disk usage: /var/log 100% (50GB/50GB)\n"
            "[2024-03-15 03:42:11] FATAL auth-service    : Cannot operate without audit logging (compliance requirement) — shutting down\n"
            "[2024-03-15 03:42:12] ERROR api-gateway     : 503 Service Unavailable — upstream auth-service not responding\n"
            "[2024-03-15 03:42:13] INFO  user-service    : Operating normally\n"
            "[2024-03-15 03:42:13] INFO  payment-service : Operating normally\n"
        ),
        "system_status": {
            "api-gateway": "degraded",
            "auth-service": "DOWN",
            "user-service": "healthy",
            "payment-service": "healthy",
            "database": "healthy",
            "cache": "healthy",
        },
        "question": (
            "🚨 Production Alert!\n\n"
            "A service has crashed. Based on the logs above, which service has gone DOWN?\n"
            "Provide your diagnosis identifying the crashed service and why it crashed."
        ),
        "root_cause_service": "auth-service",
        "investigation_data": {
            "api-gateway": "503 responses for /auth/* endpoints since 03:42:12. Other upstreams healthy.",
            "auth-service": "Process shutdown at 03:42:11. OSError [Errno 28] No space left on device at /var/log/audit.log. Disk: /var/log at 100% (50GB/50GB). Log rotation cron failed 3 days ago (crontab entry deleted during maintenance). Audit log file: 48GB. Compliance policy requires audit logging — service self-terminates without it.",
            "user-service": "Healthy. 0 errors. Latency normal at 32ms P99.",
            "payment-service": "Healthy. Processing payments normally. 0 errors.",
            "database": "PostgreSQL running normally. CPU: 15%, Memory: 3.1GB/16GB.",
            "cache": "Redis healthy. Memory: 800MB/8GB. Hit rate: 96%.",
        },
    },
    {
        "id": "easy_3",
        "logs": (
            "[2024-03-15 03:42:09] INFO  api-gateway     : Incoming request POST /api/v1/payments/charge\n"
            "[2024-03-15 03:42:09] INFO  api-gateway     : Routing to payment-service at port 8003\n"
            "[2024-03-15 03:42:10] ERROR payment-service : SSL/TLS handshake failed: certificate expired (valid until 2024-03-14 23:59:59 UTC)\n"
            "[2024-03-15 03:42:10] ERROR payment-service : Cannot connect to payment gateway (Stripe API) — TLS required\n"
            "[2024-03-15 03:42:11] FATAL payment-service : Payment processing unavailable — service terminated (exit code 1)\n"
            "[2024-03-15 03:42:12] ERROR api-gateway     : 503 Service Unavailable — upstream payment-service not responding\n"
            "[2024-03-15 03:42:13] INFO  user-service    : Operating normally\n"
            "[2024-03-15 03:42:13] INFO  auth-service    : Operating normally\n"
        ),
        "system_status": {
            "api-gateway": "degraded",
            "payment-service": "DOWN",
            "user-service": "healthy",
            "auth-service": "healthy",
            "database": "healthy",
            "cache": "healthy",
        },
        "question": (
            "🚨 Production Alert!\n\n"
            "A service has crashed. Based on the logs above, which service has gone DOWN?\n"
            "Provide your diagnosis identifying the crashed service and why it crashed."
        ),
        "root_cause_service": "payment-service",
        "investigation_data": {
            "api-gateway": "503 responses for /payment/* since 03:42:12. Other upstreams healthy.",
            "payment-service": "Process terminated at 03:42:11. SSL error: certificate for *.stripe.com expired 2024-03-14 23:59:59 UTC. Auto-renewal via Let's Encrypt failed 7 days ago (DNS challenge error). No manual renewal attempted. Certificate file: /etc/ssl/certs/stripe-api.pem.",
            "user-service": "Healthy. No errors.",
            "auth-service": "Healthy. Operating normally.",
            "database": "PostgreSQL healthy. Normal load.",
            "cache": "Redis healthy. No issues.",
        },
    },
]

# ──────────────────────────────────────────────────────────────────────────────
#  MEDIUM SCENARIOS — Root cause of cascading failure
# ──────────────────────────────────────────────────────────────────────────────

MEDIUM_SCENARIOS = [
    {
        "id": "medium_1",
        "logs": (
            "[2024-03-15 03:40:00] INFO  database        : Normal operations — 240 connections active\n"
            "[2024-03-15 03:41:22] WARN  database        : Memory usage climbing: 81% → 87% → 93%\n"
            "[2024-03-15 03:41:55] ERROR database        : OOM Killer activated — killing background workers\n"
            "[2024-03-15 03:42:01] FATAL database        : Crash — insufficient memory to continue (used: 15.8GB / 16GB)\n"
            "[2024-03-15 03:42:02] ERROR user-service    : Database connection refused — retrying (1/3)\n"
            "[2024-03-15 03:42:03] ERROR user-service    : Database connection refused — retrying (2/3)\n"
            "[2024-03-15 03:42:04] FATAL user-service    : All retries exhausted — service shutting down\n"
            "[2024-03-15 03:42:04] ERROR payment-service : Database unreachable — transactions cannot be processed\n"
            "[2024-03-15 03:42:05] FATAL payment-service : Circuit breaker OPEN — service terminated\n"
            "[2024-03-15 03:42:05] ERROR order-service   : payment-service unavailable — order creation blocked\n"
            "[2024-03-15 03:42:06] ERROR api-gateway     : Multiple upstream failures — returning 503 to all clients\n"
        ),
        "system_status": {
            "api-gateway": "DOWN",
            "user-service": "DOWN",
            "payment-service": "DOWN",
            "order-service": "degraded",
            "database": "DOWN",
            "cache": "healthy",
        },
        "question": (
            "🚨 Cascading Failure Detected!\n\n"
            "Multiple services are down. One service's failure caused the others to fall.\n\n"
            "Identify the ROOT CAUSE: which service failed FIRST, and WHY did it fail?\n"
            "Be specific about the service name and the technical reason."
        ),
        "root_cause_service": "database",
        "root_cause_keywords": ["memory", "oom", "out of memory", "ram", "insufficient memory"],
        "investigation_data": {
            "database": "Process killed by OOM at 03:42:01. Memory: 15.8GB/16GB. Top consumer: pg_stat_statements at 6.2GB (misconfigured). A bulk import job at 03:00 loaded 2M rows with large sort ops. work_mem=256MB × 60 concurrent queries = 15.3GB peak.",
            "user-service": "DB connection refused at 03:42:02. 3 retries failed. Auto-shutdown after retry exhaustion. This is a downstream effect — user-service itself was healthy until DB died.",
            "payment-service": "Circuit breaker opened after 5 failed DB connections. Service terminated to prevent partial writes. Downstream effect of DB failure.",
            "order-service": "Payment-service dependency down since 03:42:05. 342 orders queued. Not crashed but degraded.",
            "api-gateway": "Returning 503 for all routes. 0% success rate. Downstream effect.",
            "cache": "Redis healthy. Hit rate dropped to 40% because cache-warming queries to DB are failing.",
        },
    },
    {
        "id": "medium_2",
        "logs": (
            "[2024-03-15 03:40:00] INFO  dns-resolver    : Normal operations — 1,200 queries/sec\n"
            "[2024-03-15 03:41:30] ERROR dns-resolver    : Cache corruption detected — purging all records\n"
            "[2024-03-15 03:41:31] FATAL dns-resolver    : Segmentation fault — process terminated (signal 11)\n"
            "[2024-03-15 03:41:32] ERROR user-service    : DNS lookup failed for 'database.internal' — Name resolution failed\n"
            "[2024-03-15 03:41:32] ERROR payment-service : DNS lookup failed for 'database.internal' — Name resolution failed\n"
            "[2024-03-15 03:41:33] ERROR user-service    : Cannot connect to database — retrying (1/3)\n"
            "[2024-03-15 03:41:34] ERROR payment-service : Cannot connect to database — retrying (1/3)\n"
            "[2024-03-15 03:41:36] FATAL user-service    : All retries exhausted — service shutting down\n"
            "[2024-03-15 03:41:36] FATAL payment-service : All retries exhausted — service shutting down\n"
            "[2024-03-15 03:41:37] ERROR api-gateway     : Multiple upstream failures — returning 503\n"
        ),
        "system_status": {
            "dns-resolver": "DOWN",
            "user-service": "DOWN",
            "payment-service": "DOWN",
            "api-gateway": "DOWN",
            "database": "healthy",
            "cache": "healthy",
        },
        "question": (
            "🚨 Cascading Failure Detected!\n\n"
            "Multiple services are down. One service's failure caused the others to fall.\n\n"
            "Identify the ROOT CAUSE: which service failed FIRST, and WHY did it fail?\n"
            "Be specific about the service name and the technical reason."
        ),
        "root_cause_service": "dns-resolver",
        "root_cause_keywords": ["segfault", "segmentation", "crash", "corruption", "cache corruption", "signal", "dns"],
        "investigation_data": {
            "dns-resolver": "Terminated with SIGSEGV at 03:41:31. Last op: cache purge from TTL corruption. Core dump: buffer overflow in eviction function. Version CoreDNS 1.8.3 (known bug). No failover DNS configured.",
            "user-service": "DNS resolution failed at 03:41:32. getaddrinfo() returned NXDOMAIN for database.internal. Uses hardcoded DNS resolver IP, no fallback to system DNS. Downstream effect.",
            "payment-service": "Same DNS failure. Cannot resolve .internal hostnames. Downstream effect of DNS failure.",
            "api-gateway": "Cannot route — DNS lookups for all backends failing. Downstream effect.",
            "database": "PostgreSQL actually healthy. Active connections dropped from 240 to 0 at 03:41:32 — clients can't reconnect because they can't resolve the hostname. DB itself is fine.",
            "cache": "Redis healthy. Connected via IP address, unaffected by DNS outage.",
        },
    },
    {
        "id": "medium_3",
        "logs": (
            "[2024-03-15 03:39:00] INFO  config-service  : Deployment v2.4.1 started — pushing new configuration\n"
            "[2024-03-15 03:39:05] INFO  config-service  : Configuration pushed to all subscribers\n"
            "[2024-03-15 03:39:10] ERROR user-service    : Config validation failed — invalid database connection string\n"
            "[2024-03-15 03:39:10] ERROR payment-service : Config validation failed — invalid database connection string\n"
            "[2024-03-15 03:39:11] FATAL user-service    : Cannot parse database URL — service terminated\n"
            "[2024-03-15 03:39:11] FATAL payment-service : Cannot parse database URL — service terminated\n"
            "[2024-03-15 03:39:12] ERROR order-service   : Dependency payment-service unavailable — order processing halted\n"
            "[2024-03-15 03:39:13] ERROR api-gateway     : 3/4 upstream services down — returning 503\n"
        ),
        "system_status": {
            "config-service": "healthy",
            "user-service": "DOWN",
            "payment-service": "DOWN",
            "order-service": "degraded",
            "api-gateway": "DOWN",
            "database": "healthy",
        },
        "question": (
            "🚨 Cascading Failure Detected!\n\n"
            "Multiple services are down. One service's action caused the others to fall.\n\n"
            "Identify the ROOT CAUSE: which service caused this, and WHAT did it do?\n"
            "Be specific about the service name and the technical reason."
        ),
        "root_cause_service": "config-service",
        "root_cause_keywords": ["config", "configuration", "deployment", "bad config", "invalid", "pushed", "connection string"],
        "investigation_data": {
            "config-service": "Deployment v2.4.1 pushed at 03:39:05. Changed database URL format from postgres:// to postgresql://. Bug: regex also corrupted connection strings with custom params (truncated after timeout=). Rollback to v2.4.0 available.",
            "user-service": "Config reload at 03:39:10. New DB URL: 'postgresql://db:5432/users?sslmode=require&timeout=' (truncated). SQLAlchemy InvalidURLError. Downstream effect.",
            "payment-service": "Same config corruption. DB URL invalid. Crashed at 03:39:11. Downstream effect.",
            "order-service": "Payment dependency down. Has local config cache (hasn't reloaded yet). Degraded but alive.",
            "api-gateway": "Routing failures to crashed services. Downstream effect.",
            "database": "PostgreSQL running fine. The DB itself was never the problem — client configs are broken.",
        },
    },
]

# ──────────────────────────────────────────────────────────────────────────────
#  HARD SCENARIOS — Full incident response
# ──────────────────────────────────────────────────────────────────────────────

HARD_SCENARIOS = [
    {
        "id": "hard_1",
        "logs": (
            "[2024-03-15 03:38:00] INFO  cache           : Healthy — hit rate 96%, connections 820/1000\n"
            "[2024-03-15 03:39:45] WARN  cache           : Connection limit approaching (961/1000)\n"
            "[2024-03-15 03:40:02] ERROR cache           : Max connections reached (1000/1000) — rejecting new connections\n"
            "[2024-03-15 03:40:03] WARN  cache           : Eviction rate spiking — LRU evictions: 12,000/min\n"
            "[2024-03-15 03:40:10] FATAL cache           : Memory limit hit (8GB) — cache process killed by kernel\n"
            "[2024-03-15 03:40:11] ERROR user-service    : Cache MISS rate spike: 12% → 89% — falling back to database\n"
            "[2024-03-15 03:40:11] ERROR payment-service : Cache unavailable — DB fallback active — latency +340ms\n"
            "[2024-03-15 03:40:15] ERROR database        : Query load: 10x normal spike (42,000 QPS vs typical 4,200)\n"
            "[2024-03-15 03:40:20] ERROR database        : CPU pinned at 100% — queries timing out after 30s\n"
            "[2024-03-15 03:40:25] FATAL payment-service : DB timeouts — financial transactions FAILING (loss of revenue)\n"
            "[2024-03-15 03:40:25] ERROR order-service   : payment-service down — order creation blocked\n"
            "[2024-03-15 03:40:26] FATAL user-service    : DB overload + cache down — service crashed\n"
            "[2024-03-15 03:40:27] ERROR api-gateway     : /payment, /orders, /users all returning 503\n"
            "[2024-03-15 03:40:28] INFO  alert-manager   : P0 CRITICAL — revenue impact confirmed — 3 services down\n"
            "[2024-03-15 03:40:28] INFO  monitoring      : Error rate: 94% | Latency P99: 31,200ms | Apdex: 0.03\n"
        ),
        "system_status": {
            "api-gateway": "degraded",
            "user-service": "DOWN",
            "payment-service": "DOWN",
            "order-service": "degraded",
            "database": "degraded",
            "cache": "DOWN",
        },
        "question": (
            "🚨 P0 CRITICAL INCIDENT — Revenue Impact Confirmed!\n\n"
            "You are the Incident Commander. Provide a COMPLETE incident response:\n\n"
            "1. ROOT CAUSE — Which service failed first and exactly why?\n"
            "2. AFFECTED SERVICES — List every service that is impacted\n"
            "3. MITIGATION STEPS — Concrete actions to restore service (at least 3)\n"
            "4. CUSTOMER STATUS UPDATE — Brief public-facing message for the status page"
        ),
        "root_cause_service": "cache",
        "affected_services": ["user-service", "payment-service", "order-service", "database"],
        "mitigation_keywords": [
            "restart", "scale", "flush", "clear", "increase", "limit",
            "rollback", "failover", "redirect", "throttle", "reduce",
            "reboot", "fix", "restore", "recover", "migrate", "memory",
        ],
        "status_keywords": [
            "users", "customers", "experiencing", "investigating", "working",
            "apologize", "status", "update", "degraded", "aware", "issue",
            "services", "impact", "restore", "resolved",
        ],
        "investigation_data": {
            "cache": "Redis killed by kernel OOM at 03:40:10. Memory grew 4GB→8GB in 25min. Cause: marketing campaign at 03:15 generated 50K new session keys with 24h TTL. Eviction couldn't keep up. Connections maxed 1000/1000.",
            "user-service": "Cache miss rate 12%→89% at 03:40:11. All reads falling to DB. Latency: 45ms→1,200ms. Crashed under load at 03:40:26. Downstream effect.",
            "payment-service": "Cache fallback to DB. +340ms per payment. DB timeouts at 03:40:25 — transactions failing. Revenue impact: ~$12K/min. Downstream effect.",
            "order-service": "Payment dependency down. 1,247 orders queued. Downstream effect.",
            "database": "Query load 10x normal (42K QPS vs 4.2K). CPU 100%. Not root cause — overloaded by cache-miss thundering herd.",
            "api-gateway": "Error rate 94%. P99: 31,200ms. Only /health responding.",
        },
    },
    {
        "id": "hard_2",
        "logs": (
            "[2024-03-15 03:38:00] INFO  message-queue   : Healthy — disk usage 72%, throughput 12K msg/sec\n"
            "[2024-03-15 03:39:30] WARN  message-queue   : Disk usage critical: 95% (475GB/500GB)\n"
            "[2024-03-15 03:39:50] ERROR message-queue   : Disk full — cannot write to partition log\n"
            "[2024-03-15 03:39:51] FATAL message-queue   : Broker shutting down — no writable disk space\n"
            "[2024-03-15 03:39:52] ERROR notification-svc: Cannot consume from message-queue — broker unavailable\n"
            "[2024-03-15 03:39:53] ERROR inventory-svc   : Cannot publish stock updates — message-queue down\n"
            "[2024-03-15 03:39:54] ERROR order-service   : Inventory check failed — cannot verify stock levels\n"
            "[2024-03-15 03:39:55] FATAL order-service   : Order processing halted — dependency chain broken\n"
            "[2024-03-15 03:39:56] ERROR api-gateway     : /orders returning 503 — order-service unavailable\n"
            "[2024-03-15 03:39:57] INFO  alert-manager   : P0 CRITICAL — order pipeline fully blocked\n"
            "[2024-03-15 03:39:57] INFO  monitoring      : Error rate: 67% | Orders blocked: 2,100 pending\n"
        ),
        "system_status": {
            "api-gateway": "degraded",
            "message-queue": "DOWN",
            "notification-svc": "DOWN",
            "inventory-svc": "degraded",
            "order-service": "DOWN",
            "database": "healthy",
        },
        "question": (
            "🚨 P0 CRITICAL INCIDENT — Order Pipeline Blocked!\n\n"
            "You are the Incident Commander. Provide a COMPLETE incident response:\n\n"
            "1. ROOT CAUSE — Which service failed first and exactly why?\n"
            "2. AFFECTED SERVICES — List every service that is impacted\n"
            "3. MITIGATION STEPS — Concrete actions to restore service (at least 3)\n"
            "4. CUSTOMER STATUS UPDATE — Brief public-facing message for the status page"
        ),
        "root_cause_service": "message-queue",
        "affected_services": ["notification-svc", "inventory-svc", "order-service"],
        "mitigation_keywords": [
            "delete", "clean", "purge", "retention", "disk", "space", "free",
            "restart", "scale", "expand", "storage", "archive", "compress",
            "reduce", "clear", "restore", "recover",
        ],
        "status_keywords": [
            "users", "customers", "experiencing", "investigating", "working",
            "apologize", "orders", "delay", "processing", "aware", "issue",
            "services", "impact", "restore", "resolved",
        ],
        "investigation_data": {
            "message-queue": "Kafka broker disk: 500GB/500GB. Retention set to 30 days, never cleaned. Topic 'user-events': 280GB (oldest message: 45 days). Topic 'order-events': 150GB. Auto-cleanup disabled by ops 2 months ago to debug a data loss issue and never re-enabled.",
            "notification-svc": "Consumer disconnected at 03:39:52. Cannot read from any Kafka topic. 15K undelivered notifications. Downstream effect.",
            "inventory-svc": "Cannot publish stock updates since 03:39:53. Local stock cache is stale (last update: 03:39:30). Downstream effect.",
            "order-service": "Inventory check API returns stale data. Order validation failing. 2,100 orders pending. Downstream effect.",
            "api-gateway": "Orders endpoint returning 503. Other endpoints operational.",
            "database": "PostgreSQL healthy. All connections normal. Not affected by message queue outage.",
        },
    },
    {
        "id": "hard_3",
        "logs": (
            "[2024-03-15 03:38:00] INFO  auth-service    : Scheduled JWT signing key rotation initiated\n"
            "[2024-03-15 03:38:01] INFO  auth-service    : New signing key generated (kid: key-2024-0315)\n"
            "[2024-03-15 03:38:02] INFO  auth-service    : Old key (kid: key-2024-0214) marked as expired\n"
            "[2024-03-15 03:38:02] WARN  auth-service    : JWKS endpoint updated — old keys removed immediately\n"
            "[2024-03-15 03:38:05] ERROR user-service    : JWT validation failed — signing key 'key-2024-0214' not found in JWKS\n"
            "[2024-03-15 03:38:05] ERROR payment-service : JWT validation failed — 401 Unauthorized for all requests\n"
            "[2024-03-15 03:38:06] ERROR order-service   : Auth middleware rejecting all tokens — 0% success rate\n"
            "[2024-03-15 03:38:07] ERROR api-gateway     : 401 responses from all upstream services — user sessions invalidated\n"
            "[2024-03-15 03:38:08] INFO  monitoring      : Error rate: 98% | Active sessions dropped: 45,000 → 0\n"
            "[2024-03-15 03:38:09] INFO  alert-manager   : P0 CRITICAL — complete authentication failure — all users locked out\n"
        ),
        "system_status": {
            "api-gateway": "degraded",
            "auth-service": "healthy",
            "user-service": "DOWN",
            "payment-service": "DOWN",
            "order-service": "DOWN",
            "database": "healthy",
        },
        "question": (
            "🚨 P0 CRITICAL INCIDENT — All Users Locked Out!\n\n"
            "You are the Incident Commander. Provide a COMPLETE incident response:\n\n"
            "1. ROOT CAUSE — Which service caused this and exactly what happened?\n"
            "2. AFFECTED SERVICES — List every service that is impacted\n"
            "3. MITIGATION STEPS — Concrete actions to restore service (at least 3)\n"
            "4. CUSTOMER STATUS UPDATE — Brief public-facing message for the status page"
        ),
        "root_cause_service": "auth-service",
        "affected_services": ["user-service", "payment-service", "order-service", "api-gateway"],
        "mitigation_keywords": [
            "restore", "rollback", "re-add", "old key", "previous key", "jwks",
            "rotate", "restart", "redeploy", "cache", "invalidate", "refresh",
            "fix", "update", "recover", "grace period", "both keys",
        ],
        "status_keywords": [
            "users", "customers", "experiencing", "investigating", "working",
            "apologize", "login", "authentication", "sessions", "aware", "issue",
            "access", "impact", "restore", "resolved",
        ],
        "investigation_data": {
            "auth-service": "JWT key rotation ran at 03:38:00 (scheduled cron). New key kid=key-2024-0315 generated. Bug: old key removed from JWKS immediately instead of graceful 24h overlap. All existing tokens signed with old key are now unverifiable. Auth-service itself is healthy — it's issuing new tokens fine, but no one can use their existing tokens.",
            "user-service": "JWT middleware rejecting 100% of requests since 03:38:05. Error: 'kid key-2024-0214 not found'. Users cannot access profiles. Downstream effect.",
            "payment-service": "Same JWT error. All payment requests returning 401. Revenue impact: 100% of transactions blocked. Downstream effect.",
            "order-service": "Auth middleware rejecting all tokens. Order API inaccessible. Downstream effect.",
            "api-gateway": "Forwarding 401 errors from all backends. No requests succeeding. Downstream effect.",
            "database": "PostgreSQL healthy. No issues — auth failure is at the application layer.",
        },
    },
]

# ──────────────────────────────────────────────────────────────────────────────
#  SCENARIO REGISTRY
# ──────────────────────────────────────────────────────────────────────────────

SCENARIOS = {
    "easy": EASY_SCENARIOS,
    "medium": MEDIUM_SCENARIOS,
    "hard": HARD_SCENARIOS,
}

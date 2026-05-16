API_ROADMAP = [
    {
        "phase": "v1.0.0 — Public Release",
        "version": "1.0.0",
        "label": "v1.0.0",
        "goal": "Merged stable release containing all registry, workflow, trust, verification, and integration capabilities.",
        "status": "current",
    },
    {
        "phase": "v1.1.0 — Enhanced Auth & Observability",
        "version": "1.1.0",
        "label": "v1.1.0",
        "goal": "JWT-based authentication, enhanced audit trails, rate limiting per role, and improved webhook delivery.",
        "status": "planned",
    },
    {
        "phase": "v2.0.0 — Breaking changes",
        "version": "2.0.0",
        "label": "v2.0.0",
        "goal": "Unified resource model, WebSocket events for real-time updates, GraphQL query support, and simplified endpoint structure.",
        "status": "planned",
    },
]

CURRENT_API_VERSION = API_ROADMAP[0]

ROADMAP_MARKDOWN = """
| Phase | Version | Status | Goal |
| --- | --- | --- | --- |
| Public Release | 1.0.0 | current | Merged stable release containing all registry, workflow, trust, verification, and integration capabilities. |
| Enhanced Auth & Observability | 1.1.0 | planned | JWT-based authentication, enhanced audit trails, rate limiting per role, and improved webhook delivery. |
| Breaking changes | 2.0.0 | planned | Unified resource model, WebSocket events for real-time updates, GraphQL query support, and simplified endpoint structure. |
""".strip()

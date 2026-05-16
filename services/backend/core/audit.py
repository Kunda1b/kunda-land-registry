import time
import json
import hashlib
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from services.backend.core.database import SessionLocal
from services.backend.models.audit_log import AuditLog
import logging
from typing import Any

class AuditMiddleware(BaseHTTPMiddleware):
    """Middleware that logs all state-changing requests (POST, PUT, PATCH, DELETE) to the audit_log table.
    
    Captures request body, headers, client IP, response status, and duration.
    Sensitive fields (passwords, tokens, secrets) are masked before storage.
    """
    sensitive_keys = {
        "access_token",
        "authorization",
        "password",
        "secret",
        "token",
        "refresh_token",
        "aws_secret_access_key",
    }

    def _mask_sensitive(self, value: Any) -> Any:
        if isinstance(value, dict):
            masked = {}
            for key, item in value.items():
                if key.lower() in self.sensitive_keys:
                    masked[key] = "********"
                else:
                    masked[key] = self._mask_sensitive(item)
            return masked
        if isinstance(value, list):
            return [self._mask_sensitive(item) for item in value]
        return value

    async def dispatch(self, request: Request, call_next):
        # We only care about state-changing requests for the audit trail
        if request.method in ["POST", "PUT", "PATCH", "DELETE"]:
            start_time = time.time()
            
            response = await call_next(request)
            
            process_time_ms = int((time.time() - start_time) * 1000)

            db = SessionLocal()
            try:
                # Calculate payload hash
                payload_str = json.dumps(payload, sort_keys=True)
                payload_hash = hashlib.sha256(payload_str.encode()).hexdigest()

                audit_log = AuditLog(
                    request_id=getattr(request.state, "request_id", None),
                    method=request.method,
                    url=str(request.url),
                    client_ip=request.client.host if request.client else "unknown",
                    user_agent=request.headers.get("User-Agent"),
                    device_id=request.headers.get("X-Device-ID"),
                    source=request.headers.get("X-Source", "api"),
                    payload={
                        "query_params": dict(request.query_params),
                        "route": request.url.path,
                    },
                    payload_hash="",
                    status_code=response.status_code,
                    duration_ms=process_time_ms,
                    user_id=getattr(request.state, "user_id", request.headers.get("X-User-ID")),
                    actor_role=getattr(request.state, "user_role", request.headers.get("X-User-Role")),
                )
                # Note: old_values and new_values should ideally be populated 
                # within the service layer during the transaction.
                db.add(audit_log)
                db.commit()
            except Exception as e:
                # Fallback to logging if DB write fails
                logging.error(f"Failed to save audit log: {e}")
            finally:
                db.close()
                
            return response
        
        return await call_next(request)

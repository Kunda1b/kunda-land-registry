import hashlib
import json
from datetime import datetime, timedelta
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from services.backend.core.database import SessionLocal
from services.backend.models.idempotency import IdempotencyRecord

class IdempotencyMiddleware(BaseHTTPMiddleware):
    """Middleware that provides idempotency guarantees for POST and PATCH requests.
    
    Uses the Idempotency-Key header to detect duplicate requests and return
    cached responses. Keys expire after 24 hours. Reusing a key with a different
    request body returns a 400 error.
    """
    async def dispatch(self, request: Request, call_next):
        if request.method not in ["POST", "PATCH"]:
            return await call_next(request)

        idempotency_key = request.headers.get("Idempotency-Key")
        if not idempotency_key:
            return await call_next(request)

        # Scoping key to user if authenticated
        user_id = getattr(
            request.state,
            "user_id",
            request.headers.get("X-User-ID", request.scope.get("user", {}).get("sub", "anonymous")),
        )
        
        # Get request body to hash it
        body = await request.body()
        request_hash = hashlib.sha256(body).hexdigest()

        db = SessionLocal()
        try:
            # Check if key exists
            record = db.query(IdempotencyRecord).filter(
                IdempotencyRecord.idempotency_key == idempotency_key,
                IdempotencyRecord.user_id == user_id
            ).first()

            if record:
                # Verify request hash matches
                if record.request_hash != request_hash:
                    return Response(
                        content=json.dumps({"error": "Idempotency-Key reused with different payload"}),
                        status_code=400,
                        media_type="application/json"
                    )
                
                # Return cached response
                return Response(
                    content=json.dumps(record.response_body),
                    status_code=record.response_code,
                    media_type="application/json",
                    headers={"X-Cache": "Idempotency-Hit"}
                )

            # Process request
            # We need to wrap the response to capture it
            # Note: call_next(request) might consume the body, but FastAPI handles this usually.
            # However, since we already called await request.body(), we need to mock the stream if it's consumed.
            # FastAPI's Request object allows re-reading if handled carefully.
            
            response = await call_next(request)
            
            # Only cache successful or client-error responses, maybe?
            # For now, cache everything that isn't a 5xx.
            if response.status_code < 500:
                response_body = b""
                async for chunk in response.body_iterator:
                    response_body += chunk
                
                try:
                    parsed_body = json.loads(response_body)
                except json.JSONDecodeError:
                    parsed_body = {"raw": response_body.decode(errors="ignore")}

                new_record = IdempotencyRecord(
                    idempotency_key=idempotency_key,
                    user_id=user_id,
                    request_hash=request_hash,
                    response_code=response.status_code,
                    response_body=parsed_body,
                    expires_at=datetime.utcnow() + timedelta(hours=24)
                )
                db.add(new_record)
                db.commit()
                
                # Reconstruct response since we consumed the body iterator
                return Response(
                    content=response_body,
                    status_code=response.status_code,
                    headers=dict(response.headers),
                    media_type=response.media_type
                )
            
            return response

        except Exception as e:
            logging.error(f"Idempotency error: {e}")
            return await call_next(request)
        finally:
            db.close()

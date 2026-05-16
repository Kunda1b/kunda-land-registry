import hashlib
import json
from typing import Any, Dict

def calculate_record_hash(data: Dict[str, Any]) -> str:
    """Calculates a SHA-256 hash of a dictionary for record integrity verification.
    
    Keys are sorted deterministically. Metadata fields like record_hash and
    updated_at are excluded from the hash. Non-serializable types (datetime,
    bytes, UUID) are converted to strings.
    """
    """
    Calculates a SHA-256 hash of a dictionary, ensuring keys are sorted for determinism.
    """
    # Remove metadata that shouldn't be part of the hash (like the hash itself)
    data_to_hash = {k: v for k, v in data.items() if k not in ["record_hash", "updated_at"]}
    
    # Convert types that aren't JSON serializable
    for k, v in data_to_hash.items():
        if hasattr(v, "isoformat"):
            data_to_hash[k] = v.isoformat()
        elif isinstance(v, bytes):
            data_to_hash[k] = v.hex()
        elif hasattr(v, "__str__"):
            data_to_hash[k] = str(v)

    encoded_data = json.dumps(data_to_hash, sort_keys=True).encode()
    return hashlib.sha256(encoded_data).hexdigest()

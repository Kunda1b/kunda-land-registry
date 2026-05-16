from typing import Any, Dict, List, Optional, Union

from pydantic import BaseModel


class ErrorDetail(BaseModel):
    field: Optional[str] = None
    msg: str
    code: str


class ErrorResponse(BaseModel):
    error_code: str
    message: str
    request_id: Optional[str] = None
    details: Optional[Union[List[ErrorDetail], Dict[str, Any]]] = None

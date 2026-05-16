from services.backend.services.auth_service import authenticate, create_access_token

authenticate_user = authenticate
get_current_user = authenticate
refresh_token = create_access_token

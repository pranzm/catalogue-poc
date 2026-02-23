# app/app/routers/auth.py
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                   AUTH ROUTER (Login, Token, Password)                        ║
╠══════════════════════════════════════════════════════════════════════════════╣
║ Provides REST endpoints for user authentication using JWT tokens.            ║
║                                                                               ║
║ ENDPOINTS:                                                                    ║
║   POST /api/auth/login          - Exchange username+password for JWT token   ║
║   GET  /api/auth/verify         - Check if current JWT is valid              ║
║   POST /api/auth/change-password - Update the admin password                 ║
║                                                                               ║
║ AUTH FLOW:                                                                    ║
║   1. Frontend sends POST /api/auth/login with { username, password }         ║
║   2. If credentials match, server returns a signed JWT token (8h expiry)     ║
║   3. Frontend stores token in localStorage and sends it on every request     ║
║      via the Authorization: Bearer <token> header                            ║
║   4. Backend middleware (in main.py) validates the token on each request     ║
║                                                                               ║
║ DEPENDENCY:                                                                   ║
║   require_auth: FastAPI dependency that extracts and validates the JWT        ║
║   from the Authorization header. Used to protect all other routers.          ║
║                                                                               ║
║ OWNER: pranz.m(pranjalMedhi)                                                  ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""

from fastapi import APIRouter, HTTPException, Depends, Request
from pydantic import BaseModel

# Auth service functions for password hashing and JWT token management
from ..services.auth import (
    verify_credentials,   # Check username/password against bcrypt hash in DB
    create_token,         # Generate a signed JWT token for a user
    decode_token,         # Decode and validate a JWT, returns username or None
    update_password,      # Update a user's password hash in the database
)

# All routes in this file are prefixed with /api/auth
router = APIRouter(prefix="/api/auth", tags=["auth"])


# ── Pydantic models for request/response serialization ──────────────────────

class LoginRequest(BaseModel):
    """Request body for the login endpoint."""
    username: str
    password: str


class ChangePasswordRequest(BaseModel):
    """Request body for the change-password endpoint."""
    currentPassword: str   # Must match existing password (verification)
    newPassword: str       # The new password to set


# ── FastAPI Dependency: Auth Guard ───────────────────────────────────────────

async def require_auth(request: Request) -> str:
    """
    FastAPI dependency that enforces authentication on protected routes.

    How it works:
      1. Reads the "Authorization: Bearer <token>" header from the request
      2. Strips the "Bearer " prefix to get the raw JWT string
      3. Calls decode_token() which verifies signature + expiration
      4. If valid, returns the username (from the JWT "sub" claim)
      5. If invalid/expired/missing, raises HTTP 401 Unauthorized

    Usage in other routers:
      @router.get("/protected", dependencies=[Depends(require_auth)])
      OR
      @router.get("/protected")
      async def handler(user: str = Depends(require_auth)):
    """
    # Extract the Authorization header (e.g., "Bearer eyJhbG...")
    auth = request.headers.get("authorization") or request.headers.get("Authorization")
    if not auth:
        raise HTTPException(status_code=401, detail="Not authenticated")

    # Strip the "Bearer " prefix to get the raw JWT token
    token = auth.replace("Bearer ", "").replace("bearer ", "").strip()
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")

    # Validate the JWT: check signature, verify it hasn't expired
    username = decode_token(token)
    if not username:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    return username  # Return the authenticated username


# ── Endpoints ────────────────────────────────────────────────────────────────

@router.post("/login")
async def login(req: LoginRequest):
    """
    Authenticate a user and return a JWT token.

    Flow:
      1. Check username + password against the SQLite users table
         (password is compared using bcrypt)
      2. If credentials are wrong, return 401
      3. If credentials are correct, generate a JWT token (8h expiry)
         and return it to the frontend
    """
    # Step 1: Verify credentials against bcrypt-hashed password in DB
    if not verify_credentials(req.username, req.password):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    # Step 2: Generate JWT token with username as the "sub" (subject) claim
    token = create_token(req.username)

    # Step 3: Return token + username — frontend stores both in localStorage
    return {"token": token, "username": req.username}


@router.get("/verify")
async def verify(user: str = Depends(require_auth)):
    """
    Check if the current JWT token is still valid.

    Called by the frontend on page load to check if the saved token
    is still valid (hasn't expired). If it is, the user skips the
    login page. If not, they're redirected to login.

    The require_auth dependency does all the work. If we reach here,
    the token is valid.
    """
    return {"ok": True, "username": user}


@router.post("/change-password")
async def change_password(req: ChangePasswordRequest, user: str = Depends(require_auth)):
    """
    Update the authenticated user's password.

    Flow:
      1. Verify the current password is correct (security check)
      2. Hash the new password with bcrypt
      3. Update the password hash in the SQLite users table
    """
    # Step 1: Verify current password — prevents unauthorized password changes
    # even if someone has a valid token
    if not verify_credentials(user, req.currentPassword):
        raise HTTPException(status_code=403, detail="Current password is incorrect")

    # Step 2 & 3: Hash new password and update in database
    ok = update_password(user, req.newPassword)
    if not ok:
        raise HTTPException(status_code=500, detail="Password update failed")

    return {"ok": True}

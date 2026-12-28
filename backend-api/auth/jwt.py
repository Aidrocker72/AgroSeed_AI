from datetime import datetime, timedelta, timezone
from typing import Optional
from fastapi import HTTPException, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError, jwt
from sqlalchemy.ext.asyncio import AsyncSession
from config.settings import settings
from database.connection import get_db_session
from database.models import User
from repositories.user import UserRepository


security = HTTPBearer()


class JWTAuth:
    def __init__(self):
        self.user_repository = UserRepository()

    def create_access_token(self, data: dict, expires_delta: Optional[timedelta] = None):
        to_encode = data.copy()
        if expires_delta:
            expire = datetime.now(timezone.utc) + expires_delta
        else:
            expire = datetime.now(timezone.utc) + timedelta(minutes=settings.access_token_expire_minutes)
        to_encode.update({"exp": expire})
        encoded_jwt = jwt.encode(to_encode, settings.secret_key, algorithm=settings.algorithm)
        return encoded_jwt

    async def get_current_user(
        self, 
        credentials: HTTPAuthorizationCredentials = Depends(security),
        db: AsyncSession = Depends(get_db_session)
    ) -> User:
        credentials_exception = HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
        try:
            payload = jwt.decode(
                credentials.credentials, 
                settings.secret_key, 
                algorithms=[settings.algorithm]
            )
            user_id_str: str = payload.get("sub")
            if user_id_str is None:
                raise credentials_exception
            user_id = int(user_id_str)
        except (JWTError, ValueError, TypeError):
            raise credentials_exception
        
        user = await self.user_repository.get(db, user_id)
        if user is None:
            raise credentials_exception
        # A privileged session must have been issued at a successful admin login.
        if user.is_admin and (not user.admin_session or payload.get("sid") != user.admin_session):
            raise credentials_exception
        return user

    def create_token_response(self, user: User):
        access_token_expires = timedelta(minutes=settings.access_token_expire_minutes)
        claims = {"sub": str(user.id)}
        if user.is_admin:
            claims["sid"] = user.admin_session
        access_token = self.create_access_token(data=claims, expires_delta=access_token_expires)
        return {"access_token": access_token, "token_type": "bearer", "is_admin": user.is_admin}

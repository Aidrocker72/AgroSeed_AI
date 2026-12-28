from fastapi import Depends, HTTPException
from auth.jwt import JWTAuth
from database.models import User


def active_user(user: User = Depends(JWTAuth().get_current_user)) -> User:
    if not user.company.active:
        raise HTTPException(403, "Срок доступа истёк. Для продления свяжитесь с администратором.")
    return user

from fastapi import Depends, HTTPException
from auth.jwt import JWTAuth
from database.models import User


def admin_user(user: User = Depends(JWTAuth().get_current_user)) -> User:
    if not user.is_admin:
        raise HTTPException(403, "Требуются права администратора")
    return user


def writable_user(user: User = Depends(JWTAuth().get_current_user)) -> User:
    if user.company.suspended:
        raise HTTPException(403, "Компания переведена в режим просмотра. Обратитесь к администратору.")
    return user


def active_user(user: User = Depends(writable_user)) -> User:
    if not user.company.active:
        raise HTTPException(403, "Срок доступа истёк. Для продления свяжитесь с администратором.")
    return user

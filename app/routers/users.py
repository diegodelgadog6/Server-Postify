

import uuid
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sqlmodel import select

from app.db.session import get_session
from app.models import Comment, Like, Post
from app.models.user import User
from app.schemas.image import ImageRead
from app.schemas.post import PostRead
from app.schemas.user import UserCreate, UserRead, UserUpdate

router = APIRouter(prefix="/users", tags=["users"])

@router.get("/", response_model=List[UserRead])
async def get_users(session: AsyncSession = Depends(get_session)):
    result = await session.execute(select(User))
    return result.scalars().all()

@router.post("/", response_model=UserRead, status_code=201)
async def create_user(data: UserCreate, session: AsyncSession = Depends(get_session)):
    user = User(**data.model_dump())
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user

@router.patch("/{user_id}", response_model=UserRead)
async def update_user(user_id: uuid.UUID, data: UserUpdate, session: AsyncSession = Depends(get_session)):
    user = await session.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.sqlmodel_update(data.model_dump(exclude_unset=True))
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user

@router.delete("/{user_id}", status_code=204)
async def delete_user(user_id: uuid.UUID, session: AsyncSession = Depends(get_session)):
    user = await session.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    await session.delete(user)
    await session.commit()

@router.get("/{user_id}/posts", response_model=List[PostRead])
async def get_posts_by_user(user_id: uuid.UUID, session: AsyncSession = Depends(get_session)):
    likes_subq = (
        select(Like.post_id, func.count().label("cnt"))
        .group_by(Like.post_id)
        .subquery()
    )
    comments_subq = (
        select(Comment.post_id, func.count().label("cnt"))
        .group_by(Comment.post_id)
        .subquery()
    )

    stmt = (
        select(
            Post,
            func.coalesce(likes_subq.c.cnt, 0).label("likes_count"),
            func.coalesce(comments_subq.c.cnt, 0).label("comments_count"),
        )
        .outerjoin(likes_subq, likes_subq.c.post_id == Post.id)
        .outerjoin(comments_subq, comments_subq.c.post_id == Post.id)
        .where(Post.user_id == user_id)
        .options(selectinload(Post.images))
    )

    result = await session.execute(stmt)
    rows = result.all()

    return [
        PostRead(
            id=post.id,
            user_id=post.user_id,
            description=post.description,
            created_at=post.created_at,
            images=[ImageRead(**img.model_dump()) for img in post.images],
            likes_count=likes_count,
            comments_count=comments_count,
        )
        for post, likes_count, comments_count in rows
    ]
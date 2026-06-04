
import uuid
from typing import List

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sqlmodel import select

from app.db.session import get_session
from app.models import Comment, Like
from app.models.image import Image
from app.models.post import Post
from app.schemas.comment import CommentRead, CommentCreate
from app.schemas.image import ImageRead
from app.schemas.like import LikeRead, LikeCreate
from app.schemas.post import PostRead, PostCreate, PostReadDetails, PostUpdate
from app.services.cloudinary_service import cloudinary_service

router = APIRouter(prefix="/posts", tags=["posts"])

@router.get("/", response_model=List[PostRead])
async def get_posts(session: AsyncSession = Depends(get_session)):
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

@router.post("/", response_model=PostRead, status_code=201)
async def create_post(
    user_id: str = Form(...), 
    description: str = Form(...),
    files: List[UploadFile] = File(default=[]), 
    session: AsyncSession = Depends(get_session)):

    post = Post(user_id=user_id, description=description)
    session.add(post)
    await session.commit()
    await session.refresh(post)

    images = []
    if files and files[0].filename:
        for file in files:
            cloud_res = await cloudinary_service.upload_image(
                file,
                folder=f"postify/posts/{post.id}"
            )

            image = Image(
                url=cloud_res["url"],
                public_id=cloud_res["public_id"],
                post_id=post.id
            )

            session.add(image)
            images.append(image)

    await session.commit()

    return PostRead(
        id=post.id,
        user_id=post.user_id,
        description=post.description,
        created_at=post.created_at,
        images=[ImageRead(**img.model_dump()) for img in images],
        likes_count=0,
        comments_count=0
    )

@router.patch("/{post_id}", response_model=PostRead)
async def update_post(post_id: uuid.UUID, data: PostUpdate, session: AsyncSession = Depends(get_session)):
    post = await session.get(Post, post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    post.sqlmodel_update(data.model_dump(exclude_unset=True))
    session.add(post)
    await session.commit()
    await session.refresh(post)
    return post

@router.delete("/{post_id}", status_code=204)
async def delete_post(post_id: uuid.UUID, session: AsyncSession = Depends(get_session)):
    stmt = (
        select(Post)
        .where(Post.id == post_id)
        .options(
            selectinload(Post.images),
            selectinload(Post.likes),
            selectinload(Post.comments),
        )
    )
    result = await session.execute(stmt)
    post = result.scalar_one_or_none()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    await session.delete(post)
    await session.commit()

@router.get("/{post_id}", response_model=PostReadDetails)
async def get_post_by_id(post_id: uuid.UUID, session: AsyncSession = Depends(get_session)):
    stmt = (
        select(Post)
        .where(Post.id == post_id)
        .options(selectinload(Post.images))
    )
    result = await session.execute(stmt)
    post = result.scalar_one_or_none()

    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    like_result = await session.execute(select(Like).where(Like.post_id == post_id))
    likes = like_result.scalars().all()

    comments_result = await session.execute(select(Comment).where(Comment.post_id == post_id))
    comments = comments_result.scalars().all()

    return PostReadDetails(
        id=post.id,
        user_id=post.user_id,
        description=post.description,
        created_at=post.created_at,
        images=[ImageRead(**img.model_dump()) for img in post.images],
        likes=[LikeRead(**like.model_dump()) for like in likes],
        comments=[CommentRead(**comment.model_dump()) for comment in comments]
    )

@router.post("/{post_id}/likes", response_model=LikeRead, status_code=201)
async def add_like(post_id: uuid.UUID, data: LikeCreate, session: AsyncSession = Depends(get_session)):
    result = await session.execute(select(Post).where(Post.id == post_id))
    post = result.scalar_one_or_none()

    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    existing_like = await session.execute(
        select(Like).where((Like.post_id == post_id) & (Like.user_id == data.user_id))
    )

    if existing_like.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Like already exists")

    like = Like(post_id=post_id, user_id=data.user_id)
    session.add(like)
    await session.commit()
    await session.refresh(like)

    return LikeRead(**like.model_dump())

@router.post("/{post_id}/comments", response_model=CommentRead, status_code=201)
async def add_comment(post_id: str, data: CommentCreate, session: AsyncSession = Depends(get_session)):
    result = await session.execute(select(Post).where(Post.id == post_id))
    post = result.scalar_one_or_none()

    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    comment = Comment(**data.model_dump())
    session.add(comment)
    await session.commit()
    await session.refresh(comment)

    return CommentRead(**comment.model_dump())
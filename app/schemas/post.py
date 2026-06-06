from datetime import datetime
import uuid
from typing import TYPE_CHECKING, List
from sqlmodel import SQLModel

if TYPE_CHECKING:
    from app.schemas.like import LikeRead
    from app.schemas.comment import CommentRead
    from app.schemas.image import ImageRead

class PostCreate(SQLModel):
    description: str
    user_id: uuid.UUID

class PostRead(SQLModel):
    id: uuid.UUID
    user_id: uuid.UUID
    description: str
    created_at: datetime
    images: list[ImageRead] = []
    likes_count: int = 0
    comments_count: int = 0

class PostReadDetails(SQLModel):
    id: uuid.UUID
    user_id: uuid.UUID
    description: str
    created_at: datetime
    images: list[ImageRead] = []
    likes: List['LikeRead'] = []
    comments: List[CommentRead] = []

class PostUpdate(SQLModel):
    description: str | None = None

from app.schemas.like import LikeRead
from app.schemas.comment import CommentRead
from app.schemas.image import ImageRead


PostReadDetails.model_rebuild()
PostRead.model_rebuild()
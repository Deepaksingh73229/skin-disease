from datetime import datetime, timezone
from enum import Enum
from typing import Annotated, Any, Optional

from bson import ObjectId
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator
from pydantic_core import core_schema


# ---------------------------------------------------------------------------
# ObjectId helper — Pydantic v2 compatible
# ---------------------------------------------------------------------------

class PyObjectId(str):
    """
    Pydantic v2-compatible MongoDB ObjectId type.
    Accepts ObjectId instances or valid 24-char hex strings.
    Always serialises to a plain string in JSON responses.
    """

    @classmethod
    def __get_pydantic_core_schema__(
        cls, source_type: Any, handler: Any
    ) -> core_schema.CoreSchema:
        return core_schema.no_info_plain_validator_function(
            cls._validate,
            serialization=core_schema.to_string_ser_schema(),
        )

    @classmethod
    def _validate(cls, value: Any) -> ObjectId:
        if isinstance(value, ObjectId):
            return value
        if isinstance(value, str) and ObjectId.is_valid(value):
            return ObjectId(value)
        raise ValueError(f"Invalid ObjectId: {value!r}")

    @classmethod
    def __get_pydantic_json_schema__(cls, schema: Any, handler: Any) -> dict:
        return {"type": "string", "example": "507f1f77bcf86cd799439011"}


# Reusable annotated type
MongoId = Annotated[ObjectId, PyObjectId]


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class UserRole(str, Enum):
    PATIENT = "Patient"
    DOCTOR  = "Doctor"
    ADMIN   = "Admin"


class AuthProvider(str, Enum):
    EMAIL    = "email"
    GOOGLE   = "google"
    FACEBOOK = "facebook"
    APPLE    = "apple"


# ---------------------------------------------------------------------------
# Shared model config
# ---------------------------------------------------------------------------

MONGO_MODEL_CONFIG = ConfigDict(
    populate_by_name=True,        # accept both alias and Python field name
    arbitrary_types_allowed=True,
    json_encoders={ObjectId: str},
    str_strip_whitespace=True,
    use_enum_values=True,         # store the enum's value, not the enum object
)


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def _utcnow() -> datetime:
    """Timezone-naive UTC datetime — MongoDB stores naive datetimes."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


# ---------------------------------------------------------------------------
# Base schema
# ---------------------------------------------------------------------------

class UserBase(BaseModel):
    model_config = MONGO_MODEL_CONFIG

    first_name:    str            = Field(...,        alias="firstName",   min_length=1, max_length=64)
    last_name:     Optional[str]  = Field(default=None, alias="lastName",  max_length=64)
    email:         EmailStr
    image:         Optional[str]  = None
    role:          UserRole       = UserRole.PATIENT
    is_active:     bool           = Field(default=True, alias="isActive")
    last_login_at: Optional[datetime] = Field(default=None, alias="lastLoginAt")

    @field_validator("first_name", "last_name", mode="before")
    @classmethod
    def strip_name(cls, v: Optional[str]) -> Optional[str]:
        return v.strip() if isinstance(v, str) else v


# ---------------------------------------------------------------------------
# Request schemas  (API layer)
# ---------------------------------------------------------------------------

class UserCreate(UserBase):
    """Payload for registering a new user."""
    auth_provider: AuthProvider = AuthProvider.EMAIL


class UserUpdate(BaseModel):
    """Partial update payload — every field is optional."""
    model_config = MONGO_MODEL_CONFIG

    first_name:    Optional[str]      = Field(default=None, alias="firstName", max_length=64)
    last_name:     Optional[str]      = Field(default=None, alias="lastName",  max_length=64)
    email:         Optional[EmailStr] = None
    image:         Optional[str]      = None
    role:          Optional[UserRole] = None
    is_active:     Optional[bool]     = Field(default=None, alias="isActive")
    last_login_at: Optional[datetime] = Field(default=None, alias="lastLoginAt")

    @field_validator("first_name", "last_name", mode="before")
    @classmethod
    def strip_name(cls, v: Optional[str]) -> Optional[str]:
        return v.strip() if isinstance(v, str) else v


# ---------------------------------------------------------------------------
# Database schema
# ---------------------------------------------------------------------------

class UserInDB(UserBase):
    """
    Full document as persisted in MongoDB.
    Use to_mongo() before inserting and from_mongo() after fetching.
    """
    id:            MongoId     = Field(default_factory=ObjectId, alias="_id")
    auth_provider: AuthProvider = AuthProvider.EMAIL
    created_at:    datetime    = Field(default_factory=_utcnow, alias="createdAt")
    updated_at:    datetime    = Field(default_factory=_utcnow, alias="updatedAt")

    def to_mongo(self) -> dict:
        """Return a dict ready for a MongoDB insert / replace operation."""
        data = self.model_dump(by_alias=True)
        if isinstance(data.get("_id"), str):
            data["_id"] = ObjectId(data["_id"])
        return data

    @classmethod
    def from_mongo(cls, data: dict) -> "UserInDB":
        """Construct from a raw MongoDB document dict."""
        if not data:
            raise ValueError("Cannot construct UserInDB from empty data.")
        return cls(**data)


# ---------------------------------------------------------------------------
# Public / API response schema
# ---------------------------------------------------------------------------

class UserResponse(BaseModel):
    """
    Outward-facing representation returned by the API.
    ObjectIds are serialised to strings. No sensitive fields exposed.
    """
    model_config = MONGO_MODEL_CONFIG

    id:            str            = Field(..., alias="_id")
    first_name:    str            = Field(..., alias="firstName")
    last_name:     Optional[str]  = Field(default=None, alias="lastName")
    email:         EmailStr
    image:         Optional[str]  = None
    role:          UserRole
    is_active:     bool           = Field(..., alias="isActive")
    auth_provider: AuthProvider
    last_login_at: Optional[datetime] = Field(default=None, alias="lastLoginAt")
    created_at:    datetime       = Field(..., alias="createdAt")
    updated_at:    datetime       = Field(..., alias="updatedAt")

    @classmethod
    def from_mongo(cls, data: dict) -> "UserResponse":
        """Build response from a raw MongoDB document, coercing _id to str."""
        if not data:
            raise ValueError("Cannot construct UserResponse from empty data.")
        doc = dict(data)
        if "_id" in doc:
            doc["_id"] = str(doc["_id"])
        return cls(**doc)


# ---------------------------------------------------------------------------
# MongoDB collection helpers
# ---------------------------------------------------------------------------

USERS_COLLECTION = "users"

# Index definitions — apply once at startup via ensure_indexes()
USERS_INDEXES = [
    {
        "keys": [("email", 1)],
        "options": {"unique": True, "name": "email_unique"},
    },
    {
        "keys": [("role", 1)],
        "options": {"name": "role_idx"},
    },
    {
        "keys": [("createdAt", -1)],
        "options": {"name": "created_at_desc"},
    },
]


async def ensure_user_indexes(db) -> None:
    """
    Create indexes on the users collection.
    Call this once during app startup (lifespan).

    Usage:
        from database import connect_db
        client = await connect_db()
        db = client["your_db_name"]
        await ensure_user_indexes(db)
    """
    collection = db[USERS_COLLECTION]
    for index in USERS_INDEXES:
        await collection.create_index(index["keys"], **index["options"])
    print(f"✅ Indexes ensured on '{USERS_COLLECTION}' collection.")
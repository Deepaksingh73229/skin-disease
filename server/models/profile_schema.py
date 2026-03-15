from datetime import datetime, timezone
from enum import Enum
from typing import Annotated, Any, Optional

from bson import ObjectId
from pydantic import BaseModel, ConfigDict, Field, field_validator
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

class Gender(str, Enum):
    MALE              = "male"
    FEMALE            = "female"
    NON_BINARY        = "non_binary"
    OTHER             = "other"
    PREFER_NOT_TO_SAY = "prefer_not_to_say"


# ---------------------------------------------------------------------------
# Shared model config
# ---------------------------------------------------------------------------

MONGO_MODEL_CONFIG = ConfigDict(
    populate_by_name=True,
    arbitrary_types_allowed=True,
    json_encoders={ObjectId: str},
    str_strip_whitespace=True,
    use_enum_values=True,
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

class ProfileBase(BaseModel):
    model_config = MONGO_MODEL_CONFIG

    phone:   Optional[str]      = None
    gender:  Optional[Gender]   = None
    dob:     Optional[datetime] = None

    @field_validator("phone", mode="before")
    @classmethod
    def validate_phone(cls, v: Optional[str]) -> Optional[str]:
        if v is None or v == "":
            return None
        digits = v.strip()
        if not digits.isdigit():
            raise ValueError("Phone number must contain digits only.")
        if not (10 <= len(digits) <= 15):
            raise ValueError("Phone number must be between 10 and 15 digits.")
        return digits

    @field_validator("dob", mode="before")
    @classmethod
    def validate_dob(cls, v: Optional[Any]) -> Optional[datetime]:
        if v is None:
            return None
        if isinstance(v, datetime) and v > _utcnow():
            raise ValueError("Date of birth cannot be in the future.")
        return v


# ---------------------------------------------------------------------------
# Request schemas  (API layer)
# ---------------------------------------------------------------------------

class ProfileCreate(ProfileBase):
    """Payload accepted when creating a new profile."""
    user_id: MongoId = Field(..., alias="userId")


class ProfileUpdate(BaseModel):
    """Partial update payload — every field is fully optional."""
    model_config = MONGO_MODEL_CONFIG

    phone:  Optional[str]      = None
    gender: Optional[Gender]   = None
    dob:    Optional[datetime] = None

    @field_validator("phone", mode="before")
    @classmethod
    def validate_phone(cls, v: Optional[str]) -> Optional[str]:
        if v is None or v == "":
            return None
        digits = v.strip()
        if not digits.isdigit():
            raise ValueError("Phone number must contain digits only.")
        if not (10 <= len(digits) <= 15):
            raise ValueError("Phone number must be between 10 and 15 digits.")
        return digits

    @field_validator("dob", mode="before")
    @classmethod
    def validate_dob(cls, v: Optional[Any]) -> Optional[datetime]:
        if v is None:
            return None
        if isinstance(v, datetime) and v > _utcnow():
            raise ValueError("Date of birth cannot be in the future.")
        return v


# ---------------------------------------------------------------------------
# Database schema
# ---------------------------------------------------------------------------

class ProfileInDB(ProfileBase):
    """
    Full document as persisted in MongoDB.
    Use to_mongo() before inserting and from_mongo() after fetching.
    """
    id:         MongoId  = Field(default_factory=ObjectId, alias="_id")
    user_id:    MongoId  = Field(..., alias="userId")
    created_at: datetime = Field(default_factory=_utcnow, alias="createdAt")
    updated_at: datetime = Field(default_factory=_utcnow, alias="updatedAt")

    def to_mongo(self) -> dict:
        """Return a dict ready for a MongoDB insert / replace operation."""
        data = self.model_dump(by_alias=True)
        for key in ("_id", "userId"):
            if isinstance(data.get(key), str):
                data[key] = ObjectId(data[key])
        return data

    @classmethod
    def from_mongo(cls, data: dict) -> "ProfileInDB":
        """Construct from a raw MongoDB document dict."""
        if not data:
            raise ValueError("Cannot construct ProfileInDB from empty data.")
        return cls(**data)


# ---------------------------------------------------------------------------
# Public / API response schema
# ---------------------------------------------------------------------------

class ProfileResponse(BaseModel):
    """
    Outward-facing representation returned by the API.
    ObjectIds are serialised to strings.
    """
    model_config = MONGO_MODEL_CONFIG

    id:         str            = Field(..., alias="_id")
    user_id:    str            = Field(..., alias="userId")
    phone:      Optional[str]  = None
    gender:     Optional[Gender] = None
    dob:        Optional[datetime] = None
    created_at: datetime       = Field(..., alias="createdAt")
    updated_at: datetime       = Field(..., alias="updatedAt")

    @classmethod
    def from_mongo(cls, data: dict) -> "ProfileResponse":
        """Build response from a raw MongoDB document, coercing ObjectIds to str."""
        if not data:
            raise ValueError("Cannot construct ProfileResponse from empty data.")
        doc = dict(data)
        for key in ("_id", "userId"):
            if key in doc:
                doc[key] = str(doc[key])
        return cls(**doc)


# ---------------------------------------------------------------------------
# MongoDB collection helpers
# ---------------------------------------------------------------------------

PROFILES_COLLECTION = "profiles"

# Index definitions — apply once at startup via ensure_indexes()
PROFILES_INDEXES = [
    {
        "keys": [("userId", 1)],
        "options": {"unique": True, "name": "userId_unique"},
    },
    {
        "keys": [("gender", 1)],
        "options": {"name": "gender_idx", "sparse": True},
    },
    {
        "keys": [("createdAt", -1)],
        "options": {"name": "created_at_desc"},
    },
]


async def ensure_profile_indexes(db) -> None:
    """
    Create indexes on the profiles collection.
    Call this once during app startup (lifespan).

    Usage:
        from database import connect_db
        client = await connect_db()
        db = client["your_db_name"]
        await ensure_profile_indexes(db)
    """
    collection = db[PROFILES_COLLECTION]
    for index in PROFILES_INDEXES:
        await collection.create_index(index["keys"], **index["options"])
    print(f"✅ Indexes ensured on '{PROFILES_COLLECTION}' collection.")
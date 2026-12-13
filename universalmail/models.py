from pydantic import BaseModel, ConfigDict, EmailStr, Field


class Attachment(BaseModel):
    filename: str = Field(min_length=1, max_length=255)
    content_type: str | None = None
    content_base64: str
    content_id: str | None = Field(None, pattern=r"^[A-Za-z0-9._@+-]{1,160}$")


class OutboundMessage(BaseModel):
    model_config = ConfigDict(extra="forbid")
    to: list[EmailStr] = Field(min_length=1, max_length=100)
    cc: list[EmailStr] = Field(default_factory=list, max_length=100)
    bcc: list[EmailStr] = Field(default_factory=list, max_length=100)
    subject: str = Field(max_length=998)
    text: str = ""
    html: str | None = None
    attachments: list[Attachment] = Field(default_factory=list, max_length=25)
    in_reply_to: str | None = None
    references: str | None = None

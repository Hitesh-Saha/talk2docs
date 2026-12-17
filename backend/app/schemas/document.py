from typing import Literal, Optional

from pydantic import BaseModel


class GitHubIngest(BaseModel):
    repo_url: str
    branch: Optional[str] = None
    include_docs: bool = True
    visibility: Literal["public", "private"] = "public"
    access_token: Optional[str] = None


class WebsiteIngest(BaseModel):
    website_url: str

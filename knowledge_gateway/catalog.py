"""Paginated original-text discovery, independent of index availability."""
import base64
import json
from datetime import datetime, timezone
from pydantic import BaseModel, ConfigDict, Field
from .policy import AccessDenied


class CatalogQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")
    query: str = Field(default="", max_length=2000)
    cursor: str | None = Field(default=None, max_length=2000)
    limit: int = Field(default=50, ge=1, le=100)


def catalog(gateway, token, resource_id, value):
    before = None
    if value.cursor:
        try:
            row = json.loads(base64.urlsafe_b64decode(value.cursor + "=" * (-len(value.cursor) % 4)))
            if set(row) != {"at", "id"} or not isinstance(row["id"], str) or len(row["id"]) > 600 or not isinstance(row["at"], str):
                raise ValueError()
            datetime.fromisoformat(row["at"].replace("Z", "+00:00"))
            before = (row["at"], row["id"])
        except (ValueError, TypeError, KeyError):
            raise AccessDenied(400, "Invalid document cursor") from None
    rows = []
    for doc in gateway.documents(token, resource_id):
        at = datetime.fromisoformat(doc["createdAt"].replace("Z", "+00:00")).astimezone(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
        if before and (at, doc["id"]) >= before:
            continue
        content = doc["content"]
        hit = content.lower().find(value.query.lower())
        if value.query and hit < 0 and value.query.lower() not in doc["title"].lower():
            continue
        rows.append({"id":doc["id"], "title":doc["title"], "createdAt":at, "version":doc["version"], "status":doc["status"], "excerpt":content[max(0,hit-60):max(0,hit-60)+360]})
    rows.sort(key=lambda r:(r["createdAt"],r["id"]),reverse=True)
    items = rows[:value.limit]
    cursor = None
    if len(rows)>value.limit:
        cursor = base64.urlsafe_b64encode(json.dumps({"at":items[-1]["createdAt"],"id":items[-1]["id"]}).encode()).decode().rstrip("=")
    return {"items":items,"next_cursor":cursor}

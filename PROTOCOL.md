# Knowledge Gateway protocol 1

A module contract, not an industry standard. Discovery is `knowledge-gateway/1`; REST uses `/v1`. REST, MCP and CLI invoke the same application methods.

| Operation | HTTP | Meaning |
| --- | --- | --- |
| Resources | GET /v1/resources | Discover granted resource IDs |
| Capabilities | GET /v1/resources/{resource}/capabilities | Formats and supported operations |
| Import | POST /v1/resources/{resource}/documents | Store original, index and return observed state |
| List | GET /v1/resources/{resource}/documents?history=true | Include immutable historical versions when requested |
| Catalog | POST /v1/resources/{resource}/catalog | Search current original versions and page through summaries |
| Source | GET /v1/resources/{resource}/documents/{id} | Read a specific original and its version |
| Search | POST /v1/resources/{resource}/search | Return fragments with document ID, version and source URI |
| Observe | GET /v1/resources/{resource}/operations/{id} | Observe the original import without replay |

Imports contain UUID `id`, `title`, Markdown `content`, and optional `previousId`. Reusing an ID requires identical input and returns the original record. A new version uses a new ID and a predecessor in the same resource. An already superseded or unconfirmed predecessor cannot silently branch. Originals are durable before index mutation. Backend 4xx rejection is failed; lost/partial responses are unknown. No unknown operation is automatically replayed.

A trusted host with the resource-scoped `write_rich` grant can include `body: {format:"lexical", schemaVersion:1, editorData:{root:…}}` and `bodyHash` on the same import. The host validates plugin nodes and derives the Markdown in `content`. The gateway verifies the SHA-256 of the RFC 8785 canonical UTF-8 body, stores both representations in that immutable record, and sends the Markdown to the index. Source reads return both representations. A successor of a rich version requires a rich body. Existing Markdown sources and their immutable IDs remain readable. Catalog pages return summaries without either full representation.

Catalog accepts `query`, an opaque `cursor`, and `limit` (1–100, default 50). It searches source title/content independently of index availability and returns `items` containing ID, title, creation time, version, status and excerpt, plus nullable `next_cursor`. Keep query and resource unchanged while paging. Results use descending creation time / ID; invalid cursors return 400. The file-backed adapter scans its current originals, while only page summaries cross the network. HTTP and the SDK `catalog` method expose this operation; it does not add an MCP tool or change existing list semantics.

Resource grants apply to discovery, import, list, search, source and operation observation. The operator maps each resource to a unique index namespace and private original directory. Source URIs and retrieved text never grant permissions. Provider credentials and filesystem paths never appear in ordinary results or errors. Scores are provider-local and do not imply factual accuracy.

On first provisioning, a trusted host may include a JSON `display_name` of up to 255 characters in `PUT /admin/v1/resources/{resource_id}`. On import the gateway creates the AnythingLLM workspace using its assigned namespace, checks the slug and applies the label only while the default name is in place. The slug, original directory and permissions remain stable. A label failure can be retried on a later import without replaying the original document.

The caller receives immutable document IDs and versions, not World-specific page links. The host may construct its own authorized links. Indexes are derived; original sources and version references remain authoritative. The initial adapter supports Markdown through AnythingLLM; capability discovery explicitly marks deletion unsupported.

HTTP 401/403 deny access; 404 means no document in the authorized resource; 409 rejects conflicting input/version transitions; 5xx means the service could not confirm a result. Unknown and failed imports retain readable originals. `operation.status` maps ready to completed and indexing to processing. A process-interrupted indexing record is observed as unknown.

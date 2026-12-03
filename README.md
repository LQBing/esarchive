# elasticsearch archive tool

A tool to archive es data to oss based on elasticdump

[elasticsearch archive to oss](README.oss.md)

[elasticsearch archive to blob](README.blob.md)

## Required Elasticsearch / OpenSearch permissions

The tool only reads data, so the archive account should be **read-only** (no
write/delete). The same role works for both the OSS and Blob targets:

```json
{
  "cluster_permissions": [
    "cluster_monitor",
    "indices:data/read/scroll",
    "indices:data/read/scroll/clear"
  ],
  "index_permissions": [
    {
      "index_patterns": ["*"],
      "allowed_actions": [
        "indices:data/read/*",
        "indices:monitor/*",
        "indices:admin/mappings/get*",
        "indices:admin/resolve/index"
      ]
    }
  ]
}
```

Why each part is needed:

- `indices:monitor/*` grants `indices:monitor/settings/get`, which `GET _cat/indices` requires (used to list indices).
- `indices:data/read/*` grants the search/scroll/get actions `elasticdump` uses to pull data.
- `indices:data/read/scroll` and `indices:data/read/scroll/clear` **must be in `cluster_permissions`**. The scroll continuation (`POST /_search/scroll`) carries no index in its URI, so OpenSearch authorizes it at the cluster level; putting these actions only under `index_permissions` still returns `403 no permissions for [indices:data/read/scroll]`.
- No write or delete permissions are required.

Create the role and an internal user (OpenSearch security API), then flush the
security cache so all nodes pick up the role:

```shell
curl -k -u admin:<admin-password> -X PUT \
  'https://<es-host>:9200/_plugins/_security/api/roles/esarchive_role' \
  -H 'Content-Type: application/json' -d @role.json

curl -k -u admin:<admin-password> -X PUT \
  'https://<es-host>:9200/_plugins/_security/api/internalusers/esarchive' \
  -H 'Content-Type: application/json' \
  -d '{"password":"<password>","opendistro_security_roles":["esarchive_role"]}'

curl -k -u admin:<admin-password> -X DELETE \
  'https://<es-host>:9200/_plugins/_security/api/cache'
```

